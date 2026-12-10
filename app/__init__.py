from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError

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


def create_app():
    app.register_blueprint(urls_blueprint)
    app.register_blueprint(web_blueprint)
    app.register_error_handler(SQLAlchemyError, _database_error_response)

    return app