from flask import jsonify
from flask_restful import Resource
from app.helpers.helpers import Helpers, hash_password, needs_rehash, raise_db_error, verify_password
from app.helpers.response import ResponseApi
from app.helpers.validation import ValidationInput
from app.helpers.send_email import SendEmail
from app.manage import db
from datetime import datetime, timedelta
import json
import os
import secrets

from app.models.users_models import UsersModel, UsersSchema
from app.models.company_models import CompanyModels, CompanySchema

_user_schema = None
_company_schema = None


def _get_user_schema():
    global _user_schema

    if _user_schema is None:
        _user_schema = UsersSchema()

    return _user_schema


def _get_company_schema():
    global _company_schema

    if _company_schema is None:
        _company_schema = CompanySchema()

    return _company_schema


class UsersController(Resource):
    def get_user(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                 form_req = param['form']
                 validation = ValidationInput().validation_get_users(form_req)
                 if validation['code'] == 200:
                    input_data = validation['result']
                    email = input_data['email']
                    user = UsersModel.query.filter_by(email=email).first()
                    if user:
                        user_response = _get_user_schema().dump(user)
                        data = {
                            "id":user_response['id'],
                            "name":user_response['name'],
                            "email":user_response['email'],
                            "role_id":user_response['user_role_id'],
                            "token":user_response['token'],
                        }
                        result = ResponseApi().error_response(200, "Get User", "Get User successfully.", start_time, data)
                    else:
                        result = ResponseApi().error_response(400, "Get User", "Your account email not found", start_time)
                 else:
                    result = ResponseApi().error_response(validation['code'], "Get User", validation['message'], start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Get User", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Get Users", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response
    
    def generate_token(self,param):
        return Helpers().encode_auth(param)

    def get_token(self,param):
        return Helpers().decode_token(param)

    def register_user(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            form_req = param['form']
            if form_req:
                
                validation = ValidationInput().validation_register(form_req)
                if validation['code'] == 200:
                    input_data = validation['result']
                    code_activated = secrets.token_urlsafe(16)
                    encode_validation = Helpers().create_session(input_data,'not_confirm',code_activated)
                    Email = SendEmail().send_email_confirm_register(params=input_data,encode_validation=encode_validation,cek_connection=True)
                    if Email['code'] == 200:
                        try:
                            Companys = CompanyModels.query.filter_by(name=input_data["company_name"]).first()
                            data_companys = _get_company_schema().dump(Companys)
                            if not data_companys:
                                new_company = CompanyModels(input_data['company_name'], input_data['address'], input_data['no_telp'], 
                                        '', '', input_data['email'], '')
                                db.session.add(new_company)
                                db.session.commit()
                                Company = CompanyModels.query.filter_by(name=input_data["company_name"]).first()
                                data_company = _get_company_schema().dump(Company)
                                if data_company:
                                    new_user = UsersModel(input_data['name'], input_data['email'] , input_data['no_telp'], hash_password(input_data['password']), input_data['role_id'], 'null', data_company["id"], input_data['address'],'not_confirm',code_activated)
                                    db.session.add(new_user)
                                    db.session.commit()
                                    encode_validation = Helpers().create_session(input_data,'not_confirm',code_activated)
                                    Email = SendEmail().send_email_confirm_register(params=input_data,encode_validation=encode_validation,cek_connection=False)
                                    print(Email)
                                    # pdb.run('mymodule.test()')
                                    data = {
                                        "name" : input_data['name'],
                                        "email" : input_data['email']
                                    }
                                    result = ResponseApi().error_response(200, "Register", "Registration successful. Check your email to confirm your account.", start_time, data)
                                else:
                                    result = ResponseApi().error_response(400, "Register", "Company cannot be saved", start_time)
                            else:
                                result = ResponseApi().error_response(400, "Register", "Company Already Exist Please Change Your Name Company", start_time)
                        except Exception as e:
                            raise_db_error(e)
                            error  = str(e)
                            result = ResponseApi().error_response(400, "Register", error, start_time) 
                    else:
                        result = ResponseApi().error_response(Email['code'], "Register", Email['Message'], start_time)
                    
                else:
                    result = ResponseApi().error_response(validation['code'], "Logout", validation['message'], start_time)
                
            else:
                result = ResponseApi().error_response(400, "Register", "Request form is empty.", start_time)
        else:
            result = ResponseApi().error_response(400, "Register", "Authentication failed.", start_time)
        
        response = ResponseApi().response_api(result)
        return jsonify(response)

    def login_user(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            form_req = param['form']    
            if form_req:
                try:
                    validation = ValidationInput().validation_login(form_req)
                    if validation['code'] == 200:
                        input_data = validation['result']
                        email = input_data['email']
                        password = input_data['password']
                        user = UsersModel.query.filter_by(email=email).first()
                        if user:
                            user_response = _get_user_schema().dump(user)
                            if user_response['status'] == 'not_confirm':
                                result = ResponseApi().error_response(403, "Login", "Your email address has not been verified.", start_time)
                            else:
                                if verify_password(user_response['password'], password):
                                    if needs_rehash(user_response['password']):
                                        # User lama masih pakai MD5: simpan ulang sebagai hash baru.
                                        user.password = hash_password(password)
                                        db.session.commit()
                                    encode_token = Helpers().create_session(user_response,'Active', user_response['code_activated'])
                                    update_session = self.update_session_user(user_response['id'],encode_token,"Active")
                                    if update_session: 
                                        Company = CompanyModels.query.filter_by(id=user_response["id_company"]).first()
                                        data_company = _get_company_schema().dump(Company)
                                        # print(data_company['name'])
                                        # pdb.run('mymodule.test()')
                                        data = {
                                            "id": update_session['id'],
                                            "name":update_session['name'],
                                            "email":update_session['email'],
                                            "role_id":update_session['user_role_id'],
                                            "token":update_session['token'],
                                            "company":data_company
                                        }
                                        result = ResponseApi().error_response(200, "Login", "Signed in successfully.", start_time, data)
                                    else:    
                                        result = ResponseApi().error_response(400, "Login", "Failed Session", start_time)
                                else:
                                    result = ResponseApi().error_response(400, "Login", "Incorrect email or password.", start_time)
                        else:
                            
                            result = ResponseApi().error_response(400, "Login", "Incorrect email or password.", start_time)
                    else:
                        result = ResponseApi().error_response(validation['code'], "Logout", validation['message'], start_time)
                except Exception as e:
                    raise_db_error(e)
                    error  = str(e)
                    result = ResponseApi().error_response(400, "Login", error, start_time) 
            else:
                result = ResponseApi().error_response(400, "Login", "Request form is empty.", start_time)
        else:
            result = ResponseApi().error_response(400, "Login", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result) 
        return response

    def logout_user(self,param):
        start_time = ResponseApi().microtime(True)
        result ={}
        if Helpers().cek_auth(param):
            form_req = param['form']    
            if form_req:
                try:
                    validation = ValidationInput().validation_logout(form_req)
                    if validation['code'] == 200:
                        input_data = validation['result']
                        email = input_data['email']
                        user = UsersModel.query.filter_by(email=email).first()
                        if user:
                            user_response = _get_user_schema().dump(user)
                            expired_session = (datetime.now() + timedelta(minutes = int(os.getenv('SESSION_EXPIRED'))))
                            data_user = {
                                "name":user_response['name'],
                                "email":user_response['email'],
                                "role_id":user_response['user_role_id'],
                                "expired_session":expired_session.strftime('%Y/%m/%d %H:%M:%S'),
                                "status":"Logout"
                            }
                            encode_token = Helpers().encode_token(data_user)
                            update_session = self.update_session_user(user_response['id'],encode_token,"Logout")
                            if update_session: 
                                data = {
                                    "name":update_session['name'],
                                    "email":update_session['email'],
                                    "role_id":update_session['user_role_id'],
                                    "token":update_session['token'],
                                }
                                result = ResponseApi().error_response(200, "Logout", "Logout successfully.", start_time, data)
                        else:
                            result = ResponseApi().error_response(400, "Logout", "Incorrect email or password.", start_time)
                    else:
                        result = ResponseApi().error_response(validation['code'], "Logout", validation['message'], start_time)
                except Exception as e:
                    raise_db_error(e)
                    error  = str(e)
                    result = ResponseApi().error_response(400, "Logout", error, start_time) 
            else:
                result = ResponseApi().error_response(400, "Logout", "Request form is empty.", start_time)
        else:
            result = ResponseApi().error_response(400, "Logout", "Authentication failed.", start_time)

        response = ResponseApi().response_api(result)
        return response
    
    def update_user(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                data = {}
                if form_req:
                    try:
                        for form_value in form_req:
                            id_user = form_value['id_user']
                            name = form_value['name']
                            old_password = form_value['old_password']
                            new_password = form_value['new_password']
                            no_telp = form_value['no_telp']
                            role_id = form_value['role_id']
                            address = form_value['address']
                            email = form_value['email']
                            data['name'] = name
                            data['user_role_id'] = role_id
                            data['no_telp'] = no_telp
                            data['address'] = address
                            data['email'] = email
                                
                            user = UsersModel.query.filter_by(id=id_user).first()
                            user_response = _get_user_schema().dump(user)
                            if old_password:
                                if verify_password(user_response['password'], old_password):
                                    data['password'] = hash_password(new_password)
                                else:
                                    result = ResponseApi().error_response(400, "Update User", "Old Password is Wrong", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                            
                            Users = UsersModel.query.filter_by(id=id_user)
                            Users.update(data)
                            db.session.commit()
                            resultData.append(data)
                            result = ResponseApi().error_response(200, "Update Company", "Update Company successfully.", start_time, resultData)
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Update User", error, start_time)
                else:
                    result = ResponseApi().error_response(400, "Update User", "Request form is empty.", start_time)

            else:
                result = ResponseApi().error_response(cek_session['code'], "Update User", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Update User", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response

    def update_session_user(self,id,token,status):
        user = UsersModel.query.get(id)
        user.token = token
        user.status = status
        db.session.commit()
        return _get_user_schema().dump(user)
    
    def verify_account(self,param):
            start_time = ResponseApi().microtime(True)
        # if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                try:
                    email = cek_session['data']['email']
                    user = UsersModel.query.filter_by(email=email).first()
                    data = {}
                    resultData = []
                    if user:
                        user_response = _get_user_schema().dump(user)
                        user_response = _get_user_schema().dump(user)
                        if user_response['code_activated'] == cek_session['code_activated']:
                            data['status'] = 'confirm'
                            data['email'] = user_response['email']
                            Users = UsersModel.query.filter_by(id=user_response['id'])
                            Users.update(data)
                            db.session.commit()
                            resultData.append(data)
                            result = ResponseApi().error_response(200, "Verify Users", "Your account email is verify", start_time, resultData)
                        else:
                            result = ResponseApi().error_response(400, "Verify Users", "Your account email code is wrong", start_time)
                    else:
                        result = ResponseApi().error_response(400, "Verify Users", "Your account email is wrong", start_time)
                except Exception as e:
                    raise_db_error(e)
                    error  = str(e)
                    result = ResponseApi().error_response(400, "Verify Users", error, start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Verify Users", cek_session['message'], start_time)

            # print(decode_token)
            # pdb.run('mymodule.test()')
        # else:
        #     result = ResponseApi().error_response(400, "Verify Users", "Authentication failed.", start_time)
            response = ResponseApi().response_api(result)
            return response

    def get_email(self,params):
        paramss = {
            "sample":"halo",
        }
        get = SendEmail().send_email(paramss)
        return get
        
    
