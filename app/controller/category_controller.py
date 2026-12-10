from app.models.category_models import CategoryModels, CategorySchema
from app.models.product_models import ProductModels, ProductSchema
from flask_restful import Resource
from app.helpers.helpers import Helpers, raise_db_error
from app.helpers.response import ResponseApi
from app.manage import db
import io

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


class CategoryController(Resource):
    def get_category(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        show_all = form_req['show_all']
                        id_category = form_req['id_category']
                        if show_all:
                            Category = CategoryModels.query.all()
                            data_category = _get_categorys_schema().dump(Category)
                            for category_value in data_category:
                                id_category = int(category_value['id'])
                                total_product = ProductModels.query.filter_by(id_category=id_category).count()
                                data = {
                                    "id_category": category_value['id'],
                                    "name": category_value['name'],
                                    'total_product':total_product
                                }
                                resultData.append(data)
                        else:
                            Category = CategoryModels.query.filter_by(id=id_category).first()
                            data_category = _get_category_schema().dump(Category)
                            id_category = int(data_category['id'])
                            total_product = ProductModels.query.filter_by(id_category=id_category).count()
                            data = {
                                "id_category": data_category['id'],
                                "name": data_category['name'],
                                'total_product':total_product
                            }
                            resultData.append(data)
                        
                        result = ResponseApi().error_response(200, "Get Category", "Get Category Succes", start_time, resultData)
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Get Category", error, start_time)
                else:
                    result = ResponseApi().error_response(400, "Get Category", "Form Request Is Empty", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Get Category", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Get Category", "Authentication signature calculation is wrong", start_time)
        response = ResponseApi().response_api(result)
        return response
    
    def insert_category(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            name_category = form_value['name']
                            id_company = cek_session['data']['id_company']
                            new_category = CategoryModels(name_category,id_company)
                            db.session.add(new_category)
                            db.session.commit()
                            Category = CategoryModels.query.filter_by(name=name_category).first()
                            data_category = _get_category_schema().dump(Category)
                            data = {
                                "id_company" : data_category['id_company'],
                                "id_category" : data_category['id'],
                                "name" : name_category,
                            }
                            resultData.append(data)
                            
                        result = ResponseApi().error_response(200, "Insert Category", "Insert Category Succes", start_time, resultData)
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Insert Category", error, start_time)
                else:
                    result = ResponseApi().error_response(400, "Insert Category", "Form Request Is Empty", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Insert Category", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Insert Category", "Authentication signature calculation is wrong", start_time)
        
        response = ResponseApi().response_api(result)
        return response
            
    def update_category(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    # try:
                        for form_value in form_req:
                            id_category = form_value['id_category']
                            id_company = cek_session['data']['id_company']
                            name_category = form_value['name']
                            data = {
                                "id" : id_category,
                                "id_company":id_company,
                                "name" : name_category,
                            }
                            Category = CategoryModels.query.filter_by(id=id_category)
                            Category.update(data)
                            db.session.commit()
                            resultData.append(data)
                        
                        result = ResponseApi().error_response(200, "Update Category", "Update Category Succes", start_time, resultData)
                    # except Exception as e:
                    #     error  = str(e)
                    #     result = ResponseApi().error_response(400, "Update Category", error, start_time)
                else:
                    result = ResponseApi().error_response(400, "Update Category", "Form Request Is Empty", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Update Category", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Update Category", "Authentication signature calculation is wrong", start_time)
        response = ResponseApi().response_api(result)
        return response
    
    def delete_category(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            delete_All = form_value['delete_all']
                            if delete_All:
                                category = CategoryModels.query.order_by(CategoryModels.id.asc())
                                data_category = _get_categorys_schema().dump(category)
                                for category_value in data_category:
                                    data = {
                                        'id_category':category_value['id'],
                                        "name" : category_value['name'],
                                    }
                                    resultData.append(data)
                                CategoryModels.query.delete()
                                db.session.commit()
                            else:
                                id_category = form_value['id_category']
                                category = CategoryModels.query.filter_by(id=id_category).first()
                                category_value = _get_category_schema().dump(category)
                                db.session.delete(category)
                                db.session.commit()
                                data = {
                                    'id_category':category_value['id'],
                                    "name" : category_value['name'],
                                }
                                resultData.append(data)
                        result = ResponseApi().error_response(200, "Delete Category", "Delete Category Succes", start_time, resultData)
                        
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Delete Category", error, start_time)
                else:
                    result = ResponseApi().error_response(400, "Delete Category", "Form Request Is Empty", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Delete Category", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Delete Category", "Authentication signature calculation is wrong", start_time)
        response = ResponseApi().response_api(result)
        return response