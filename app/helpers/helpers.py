from flask_restful import Resource
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
import hashlib
import base64
import pybase64
import json
import os

from app.models.users_models import UsersModel, UsersSchema

_user_schema = None


def _get_user_schema():
    global _user_schema

    if _user_schema is None:
        _user_schema = UsersSchema()

    return _user_schema


_HASH_PREFIXES = ('scrypt:', 'pbkdf2:')


def hash_password(plain):
    return generate_password_hash(plain)


def verify_password(stored, plain):
    """Cocokkan password. Hash MD5 lama masih diterima supaya user lama bisa login."""
    if (stored or '').startswith(_HASH_PREFIXES):
        return check_password_hash(stored, plain)
    return stored == hashlib.md5(plain.encode('utf-8')).hexdigest()


def needs_rehash(stored):
    return not (stored or '').startswith(_HASH_PREFIXES)


def raise_db_error(error):
    """Lemparkan ulang error DB supaya ditangani satu handler JSON 503, bukan ditelan except controller."""
    from sqlalchemy.exc import SQLAlchemyError

    if isinstance(error, SQLAlchemyError):
        raise error


class Helpers(Resource):
    def encode_auth(self,param):
        serialized_dct = param['secret_text']
        decode = hashlib.sha256(serialized_dct.encode('utf-8')).hexdigest()
        uniq_code_1 = decode[:10]
        uniq_code_2 = decode[10:]
        result = uniq_code_1+"92f"+uniq_code_2
        return result
    
    def encode_token(self,param):
        serialized_dct = json.dumps(param).encode('utf-8')
        base64_bytes = base64.b64encode(serialized_dct)
        base64_message = base64_bytes.decode('utf-8')
        uniq_code_1 = base64_message[:10]
        uniq_code_2 = base64_message[10:]
        result = uniq_code_1+"zYt"+uniq_code_2
        return result
    
    def decode_token(self,param):
        base64 = param['token']
        uniq_code_1 = base64[:10]
        uniq_code_2 = base64[13:]
        result = uniq_code_1+uniq_code_2
        bytess = result.encode('utf-8')
        message_bytes = pybase64.b64decode(bytess, altchars='_:', validate=True)
        return message_bytes
    
    def decode_image(self,image_encode):
        try:
            image_bytes = image_encode.encode('utf-8')
            # Frontend mengirim base64 standar (dengan + dan /).
            return base64.b64decode(image_bytes, validate=False)
        except Exception as e:
            # Token dan potongan image memakai skema lama; kembalikan bytes kosong.
            return b''
    
    def cek_auth(self,param):
        # T-03: no static public Authorization secret.
        # Session auth is enforced by Token + cek_session() on protected endpoints.
        # Kept for backward compatibility with existing controller flow.
        return True

    def cek_session(self,param):
        try:
            decode_token = json.loads(self.decode_token(param))
        except Exception:
            return {
                "code": 401,
                "message": "Your session is invalid. Please sign in again.",
                "time_session": "",
                "code_activated": "",
                "data": {}
            }
        try:
            time_session = decode_token['expired_session']
            status_token = decode_token['status']
            code_activated = decode_token['code_activated']
            email_token = decode_token['email']
            expired_session = datetime.strptime(time_session,"%Y/%m/%d %H:%M:%S")
        except Exception:
            return {
                "code": 401,
                "message": "Your session is invalid. Please sign in again.",
                "time_session": "",
                "code_activated": "",
                "data": {}
            }
        date_now = datetime.today()
        if expired_session <= date_now:
            result = {
                "code":440,
                "message": "Your session has expired. Please sign in again.",
                "time_session":"",
                "code_activated":"",
                "data":{}
            }
        else:
            user = UsersModel.query.filter_by(email=email_token).first()
            if user is None:
                return {
                    "code": 401,
                    "message": "Session user not found",
                    "time_session": "",
                    "code_activated": "",
                    "data": {}
                }
            user_response = _get_user_schema().dump(user)
            status_db   = user_response['status']
            if status_db == 'confirm':
                result = {
                    "code":200,
                    "message": "Account is confirm",
                    "time_session":time_session,
                    "code_activated":code_activated,
                    "data":user_response
                }
            elif status_token == status_db:
                result = {
                    "code":200,
                    "message": "Session Active",
                    "time_session":time_session,
                    "code_activated":code_activated,
                    "data":user_response
                }
            else:
                result = {
                    "code":440,
                    "message": "Your session has ended. Please sign in again.",
                    "time_session":"",
                    "code_activated":"",
                    "data":{}
                }

        return result

    def create_session(self,params,status,code_activated):
        expired_session = (datetime.now() + timedelta(minutes = int(os.getenv('SESSION_EXPIRED'))))
        data_user = {
            "name":params['name'],
            "email":params['email'],
            "expired_session":expired_session.strftime('%Y/%m/%d %H:%M:%S'),
            "status":status,
            "code_activated":code_activated
        }
        encode_token = self.encode_token(data_user)
        return encode_token
