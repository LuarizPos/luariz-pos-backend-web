from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError
from flask_cors import CORS
import os

from router.router import urls_blueprint
from router.web import web_blueprint
from app.helpers.response import ResponseApi
from app.manage import app

_DB_ERROR_MESSAGE = (
    'Database is not available. Check the DB configuration and make sure the database server is running.'
)


def _database_error_response(error):
    """Balas JSON 503 untuk error koneksi atau query DB, bukan halaman HTML 500."""
    detail = str(getattr(error, 'orig', error))
    result = ResponseApi().error_response(
        503, 'Database', _DB_ERROR_MESSAGE, ResponseApi().microtime(True), {'detail': detail}
    )
    return jsonify(ResponseApi().response_api(result)), 503


def _cors_origins():
    # Comma-separated allowlist. Default to localhost dev origins only (safe).
    raw = os.getenv('CORS_ALLOWED_ORIGINS', 'http://localhost:5173,http://127.0.0.1:5173')
    origins = [o.strip() for o in raw.split(',') if o.strip()]
    return origins


def create_app():
    origins = _cors_origins()
    CORS(
        app,
        resources={r"/v1/*": {"origins": origins}},
        allow_headers=["Content-Type", "Token"],
        methods=["GET", "POST", "OPTIONS"],
        supports_credentials=False,
    )
    app.register_blueprint(urls_blueprint)
    app.register_blueprint(web_blueprint)
    app.register_error_handler(SQLAlchemyError, _database_error_response)

    return app
