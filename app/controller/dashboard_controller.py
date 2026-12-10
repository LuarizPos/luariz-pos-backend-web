from app.models.category_models import CategoryModels, CategorySchema
from app.models.product_models import ProductModels, ProductSchema
from flask_restful import Resource
from app.helpers.helpers import Helpers, raise_db_error
from app.helpers.response import ResponseApi

_category_schema = None
_categorys_schema = None
_product_schema = None
_products_schema = None


def _get_category_schema():
    global _category_schema, _categorys_schema

    if _category_schema is None:
        _category_schema = CategorySchema()
        _categorys_schema = CategorySchema(many=True)

    return _category_schema


def _get_categorys_schema():
    _get_category_schema()
    return _categorys_schema


def _get_product_schema():
    global _product_schema, _products_schema

    if _product_schema is None:
        _product_schema = ProductSchema()
        _products_schema = ProductSchema(many=True)

    return _product_schema


def _get_products_schema():
    _get_product_schema()
    return _products_schema


class DashboardController(Resource):
    def get_dashboard(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                try:
                    total_category = CategoryModels.query.count()
                    total_product = ProductModels.query.count()
                    product_data = {
                        'total_product' :total_product
                    }
                    category_data ={
                        'total_category' :total_category
                    }
                    # print(xample)
                    # pdb.run('mymodule.test()')
                    data = {
                        'Product':product_data,
                        'Category':category_data
                    }
                    
                    result = ResponseApi().error_response(200, "Get Dashboard", "Get Dashboard Succes", start_time, data)
                except Exception as e:
                    raise_db_error(e)
                    error  = str(e)
                    result = ResponseApi().error_response(400, "Get Dashboard", error, start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Get Dashboard", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Get Dashboard", "Authentication signature calculation is wrong", start_time)
        response = ResponseApi().response_api(result)
        return response