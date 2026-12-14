from flask import Blueprint, jsonify
from app.controller.user_controller import UsersController
from app.controller.product_controller import ProductController
from app.controller.category_controller import CategoryController
from app.controller.company_controller import ComponyController
from app.controller.transaction_controller import TransactionController
from app.controller.authority_controller import AuthorityController
from app.controller.dashboard_controller import DashboardController
from flask import request
from app.helpers.response import ResponseApi

urls_blueprint = Blueprint('urls', __name__, url_prefix='/v1')


def _json_response(payload):
    """Kembalikan (body, HTTP status) sesuai Message.Code (kontrak T-05)."""
    if isinstance(payload, tuple):
        # sudah (response, status)
        return payload
    try:
        code = int(payload['API_LuarizPos']['Message']['Code'])
    except Exception:
        code = 200
    # 500/503 tetap sebagai status; lainnya = code
    if code in (500, 503):
        return jsonify(payload), code
    return jsonify(payload), code

# Endpoint yang tidak membaca header sama sekali / ditutup.
# generate_token/decode_token ditutup (T-03 W4): tidak diekspos publik.
_PUBLIC_ENDPOINTS = {'urls.get_email', 'urls.generate_token', 'urls.decode_token'}
# Endpoint publik yang tidak butuh session token (belum login). Token endpoints ditutup terpisah.
_NO_SESSION_ENDPOINTS = {'urls.get_email', 'urls.register_user', 'urls.login_user', 'urls.logout_user'}


@urls_blueprint.before_request
def require_auth_headers():
    """T-03: no static public Authorization gate.
    Protected endpoints require a session Token header; public/auth endpoints do not.
    Preflight CORS must pass."""
    if request.method == 'OPTIONS' or request.endpoint in _PUBLIC_ENDPOINTS:
        return None
    if request.endpoint in _NO_SESSION_ENDPOINTS:
        return None
    # Protected endpoints: require session token.
    if not request.headers.get('Token'):
        result = ResponseApi().error_response(
            401, 'Authentication', 'Header is missing: Token', ResponseApi().microtime(True)
        )
        return jsonify(ResponseApi().response_api(result)), 401
    return None

@urls_blueprint.after_request
def mark_auth_failure(response):
    """Kontrak T-05: HTTP status = Message.Code (kecuali infra 500/503 tetap).
    401/440 (sesi invalid/kedaluwarsa) tetap 401 agar frontend redirect ke /login.
    Gagal login TIDAK boleh 401 (controller mengembalikan 400/403)."""
    if response.is_json:
        body = response.get_json() or {}
        code = body.get('API_LuarizPos', {}).get('Message', {}).get('Code')
        if isinstance(code, int):
            if code in (401, 440):
                response.status_code = 401
            elif code in (500, 503):
                response.status_code = code
            else:
                response.status_code = code
    return response


# ======================router dashboard ============================
@urls_blueprint.route('/dashboard', methods=['GET', 'POST'])
def get_dashboard():
    form = {}
    if request.method == 'POST':
        body = request.get_json(silent=True) or {}
        form = body.get('Dashboard') or body.get('dashboard') or {}
    param = {
        'form': form,
        'auth':request.headers.get('Authorization'),
        'token':request.headers.get('Token')
    }
    return DashboardController().get_dashboard(param)

# ======================router user ============================
@urls_blueprint.route('/get_user', methods=['POST'])
def get_user():
    param = {
        'form':request.json['GetUser'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    return UsersController().get_user(param)

@urls_blueprint.route('/register_user', methods=['POST'])
def register_user():
    param = {
        'form':request.json['Register'],
        'auth':request.headers.get('Authorization')
        
    }
    return UsersController().register_user(param)

@urls_blueprint.route('/update_user', methods=['POST'])
def update_user():
    param = {
        'form':request.json['UpdateUser'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
        
    }
    return UsersController().update_user(param)

@urls_blueprint.route('/login_user', methods=['POST'])
def login_user():
    param = {
        'form':request.json['Login'],
        'auth':request.headers.get('Authorization')
    }
    return UsersController().login_user(param)

@urls_blueprint.route('/logout_user', methods=['POST'])
def logout_user():
    param = {
        'form':request.json['Logout'],
        'auth':request.headers.get('Authorization')
    }
    return UsersController().logout_user(param)

@urls_blueprint.route('/generate_token', methods=['POST'])
def generate_token():
    # T-03 W4: endpoint token ditutup untuk publik.
    from flask import jsonify
    from app.helpers.response import ResponseApi
    start_time = ResponseApi().microtime(True)
    result = ResponseApi().error_response(403, "Generate Token", "Not available", start_time)
    return jsonify(ResponseApi().response_api(result)), 403

@urls_blueprint.route('/decode_token', methods=['POST'])
def decode_token():
    # T-03 W4: endpoint token ditutup untuk publik.
    from flask import jsonify
    from app.helpers.response import ResponseApi
    start_time = ResponseApi().microtime(True)
    result = ResponseApi().error_response(403, "Decode Token", "Not available", start_time)
    return jsonify(ResponseApi().response_api(result)), 403

# ======================end router user ============================

# ======================router Producr ============================
@urls_blueprint.route('/insert_product', methods=['POST'])
def insert_product():
    param = {
        'form':request.json['Product'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ProductController().insert_product(param)

@urls_blueprint.route('/update_product', methods=['POST'])
def update_product():
    param = {
        'form':request.json['Product'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ProductController().update_product(param)

@urls_blueprint.route('/get_product', methods=['POST'])
def get_product():
    param = {
        'form':request.json['Product'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ProductController().get_product(param)

@urls_blueprint.route('/delete_product', methods=['POST'])
def delete_product():
    param = {
        'form':request.json['Product'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ProductController().delete_product(param)


# ======================End router Producr ============================

# ======================router Category ============================
@urls_blueprint.route('/insert_category', methods=['POST'])
def insert_category():
    param = {
        'form':request.json['Category'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return CategoryController().insert_category(param)

@urls_blueprint.route('/update_category', methods=['POST'])
def update_category():
    param = {
        'form':request.json['Category'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return CategoryController().update_category(param)

@urls_blueprint.route('/get_category', methods=['POST'])
def get_category():
    param = {
        'form':request.json['Category'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return CategoryController().get_category(param)

@urls_blueprint.route('/delete_category', methods=['POST'])
def delete_category():
    param = {
        'form':request.json['Category'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return CategoryController().delete_category(param)


# ======================end router Category ============================


# ======================router Company ============================
@urls_blueprint.route('/get_company', methods=['POST'])
def get_company():
    param = {
        'form':request.json['Company'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ComponyController().get_company(param)

@urls_blueprint.route('/insert_company', methods=['POST'])
def insert_company():
    param = {
        'form':request.json['Company'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ComponyController().insert_company(param)

@urls_blueprint.route('/update_company', methods=['POST'])
def update_company():
    param = {
        'form':request.json['Company'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ComponyController().update_company(param)

@urls_blueprint.route('/delete_company', methods=['POST'])
def delete_company():
    param = {
        'form':request.json['Company'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return ComponyController().delete_company(param)
# ======================end router Company ============================

# ======================router Transaction ============================
@urls_blueprint.route('/get_transaction', methods=['POST'])
def get_transaction():
    param = {
        'form':request.json['Transaction'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return TransactionController().get_transaction(param)

@urls_blueprint.route('/insert_transaction', methods=['POST'])
def insert_transaction():
    param = {
        'form':request.json['Transaction'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return TransactionController().insert_transaction(param)

@urls_blueprint.route('/update_transaction', methods=['POST'])
def update_transaction():
    param = {
        'form':request.json['Transaction'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return TransactionController().update_transaction(param)

@urls_blueprint.route('/delete_transaction', methods=['POST'])
def delete_transaction():
    param = {
        'form':request.json['Transaction'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return TransactionController().delete_transaction(param)
# ======================end router Transaction ============================

# ======================router Authority ============================
@urls_blueprint.route('/get_authority', methods=['POST'])
def get_authority():
    param = {
        'form':request.json['Authority'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return AuthorityController().get_authority(param)

@urls_blueprint.route('/insert_authority', methods=['POST'])
def insert_authority():
    param = {
        'form':request.json['Authority'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return AuthorityController().insert_authority(param)

@urls_blueprint.route('/update_authority', methods=['POST'])
def update_authority():
    param = {
        'form':request.json['Authority'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return AuthorityController().update_authority(param)

@urls_blueprint.route('/delete_authority', methods=['POST'])
def delete_authority():
    param = {
        'form':request.json['Authority'],
        'auth':request.headers.get('Authorization'),
        'token':request.headers['Token']
    }
    
    return AuthorityController().delete_authority(param)
# ====================== end router Authority ============================

# ======================  router verify_account ============================
@urls_blueprint.route('/verify_account/<base_code>', methods=['GET'])
def get_email(base_code):
    param = {
        'token':base_code
    }
    return UsersController().verify_account(param)

# ====================== end router verify_account ============================

