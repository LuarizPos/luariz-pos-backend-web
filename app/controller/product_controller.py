from app.models.product_models import ProductModels, ProductSchema
from app.models.category_models import CategoryModels, CategorySchema
from flask_restful import Resource
from flask import request
from app.helpers.helpers import Helpers, raise_db_error
from app.helpers.response import ResponseApi
from app.manage import db
from cloudinary.uploader import upload
import cloudinary.api
from PIL import Image
import io
import os


UPLOAD_FOLDER = 'assets/images/'
_USE_CLOUDINARY = (os.getenv('USE_CLOUDINARY') or '').lower() == 'true'
_CLOUD_NAME = os.getenv('CLOUD_NAME') or ''


def _upload_image(image, old_public_id=''):
    """Simpan gambar dan kembalikan (nama_file, public_id_cloudinary).

    File lokal selalu ditulis supaya URL lokal tetap jalan bila
    Cloudinary mati. Bila decode gagal, fungsi mengembalikan None
    supaya operasi insert/update berakhir 400.
    """
    image_blob = image.get('image_blob') or ''
    image_name = image.get('name') or ''
    image_type = image.get('type') or ''
    if not image_blob or not image_name or not image_type:
        return ('', '')
    image_decode = Helpers().decode_image(image_blob)
    if not image_decode:
        return None
    filename = image_name + '.' + image_type
    image_path = UPLOAD_FOLDER + filename
    with Image.open(io.BytesIO(image_decode)) as im:
        im.convert('RGB').save(image_path)
    if _USE_CLOUDINARY:
        # public_id tanpa ekstensi; Cloudinary menambah ekstensi saat kirim.
        result = upload(image_path, folder='assets/images/', public_id=image_name)
        new_public_id = result['public_id']
        # Hapus gambar lama hanya sesudah unggahan baru berhasil,
        # dan hanya bila public_id berbeda (nama file sama = tertimpa).
        if old_public_id and old_public_id != new_public_id:
            _delete_cloudinary(old_public_id)
        return (filename, new_public_id)
    return (filename, '')


def _cloudinary_url(public_id, filename=''):
    if _USE_CLOUDINARY and public_id:
        ext = filename.rsplit('.', 1)[-1] if '.' in (filename or '') else ''
        path = public_id + ('.' + ext if ext else '')
        return 'https://res.cloudinary.com/{}/image/upload/{}'.format(_CLOUD_NAME, path)
    return ''


def _image_url(data_product):
    """URL lengkap untuk balasan API. Basis data selalu menyimpan nama file."""
    filename = data_product.get('image') or ''
    url = _cloudinary_url(data_product.get('id_cloudinary') or '', filename)
    if url:
        return url
    if not filename:
        return ''
    return request.url_root + UPLOAD_FOLDER + filename


def _delete_cloudinary(public_id):
    if not _USE_CLOUDINARY or not public_id:
        return None
    result = cloudinary.api.delete_resources([public_id], invalidate=True)
    deleted = (result or {}).get('deleted') or {}
    status = deleted.get(public_id)
    if status not in ('deleted', 'not_found'):
        raise RuntimeError(f'Cloudinary delete failed for {public_id}: {result}')
    return result


_product_schema = None
_products_schema = None
_CATEGORY_SCHEMA = None


def _get_product_schema():
    global _product_schema, _products_schema
    if _product_schema is None:
        _product_schema = ProductSchema()
        _products_schema = ProductSchema(many=True)
    return _product_schema


def _get_products_schema():
    _get_product_schema()
    return _products_schema


def _get_category_schema():
    global _CATEGORY_SCHEMA
    if _CATEGORY_SCHEMA is None:
        _CATEGORY_SCHEMA = CategorySchema()
    return _CATEGORY_SCHEMA


def _product_view(product):
    """Satu baris balasan produk, dengan URL gambar lengkap."""
    category = CategoryModels.query.filter_by(id=product['id_category']).first()
    category_name = _get_category_schema().dump(category).get('name')
    return {
        'id': product['id'],
        'price': product['price'],
        'stock': product['stock'],
        'description': product['description'],
        'id_category': product['id_category'],
        'category_name': category_name,
        'image': _image_url(product),
        'name': product['name'],
    }


def _bad_image_response(start_time, endpoint):
    result = {'code': 400, 'SpeedTime': ResponseApi().speed_response(start_time),
              'endpoint': endpoint, 'message': 'image_blob is wrong', 'result': {}}
    return ResponseApi().response_api(result)


class ProductController(Resource):
    def get_product(self, param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        if form_req['show_all']:
                            products = ProductModels.query.order_by(ProductModels.id.asc()).all()
                            resultData = [_product_view(_get_product_schema().dump(p)) for p in products]
                        else:
                            product = ProductModels.query.filter_by(id=form_req['id_product']).first()
                            if product is not None:
                                resultData.append(_product_view(_get_product_schema().dump(product)))
                        result = ResponseApi().error_response(200, 'Get Product', 'Products retrieved successfully.', start_time, resultData)
                    except Exception as e:
                        raise_db_error(e)
                        result = ResponseApi().error_response(400, 'Get Product', str(e), start_time)
                else:
                    result = ResponseApi().error_response(400, 'Get Product', 'Form Request Is Empty', start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], 'Get Product', cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, 'Get Product', 'Authentication signature calculation is wrong', start_time)
        return ResponseApi().response_api(result)

    def insert_product(self, param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            image = ''
                            id_cloudinary = ''
                            if form_value.get('image'):
                                uploaded = _upload_image(form_value['image'])
                                if uploaded is None:
                                    return _bad_image_response(start_time, 'Insert Product')
                                image, id_cloudinary = uploaded
                            id_company = cek_session['data']['id_company']
                            # validasi stok/price T-02
                            try:
                                stock = int(form_value.get('stock', 0))
                                price = float(form_value.get('price', 0))
                            except Exception:
                                result = ResponseApi().error_response(400, 'Insert Product', 'stock/price is invalid', start_time)
                                return ResponseApi().response_api(result)
                            if stock < 0 or price < 0:
                                result = ResponseApi().error_response(400, 'Insert Product', 'stock/price must be >= 0', start_time)
                                return ResponseApi().response_api(result)
                            # id_imagekit selalu '' — kolom lama di basis data.
                            new_product = ProductModels(form_value['id_category'], id_company,
                                                        form_value['name'], form_value['description'],
                                                        image, id_cloudinary, '', stock, price)
                            db.session.add(new_product)
                            db.session.commit()
                            data_product = _get_product_schema().dump(new_product)
                            view = _product_view(data_product)
                            view['id_company'] = data_product['id_company']
                            resultData.append(view)
                        result = ResponseApi().error_response(200, 'Insert Product', 'Product created successfully.', start_time, resultData)
                    except Exception as e:
                        db.session.rollback()
                        raise_db_error(e)
                        result = ResponseApi().error_response(400, 'Insert Product', str(e), start_time)
                else:
                    result = ResponseApi().error_response(400, 'Insert Product', 'Form Request Is Empty', start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], 'Insert Product', cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, 'Insert Product', 'Authentication signature calculation is wrong', start_time)
        return ResponseApi().response_api(result)

    def update_product(self, param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            id_product = form_value['id_product']
                            product = ProductModels.query.filter_by(id=id_product).first()
                            if product is None:
                                result = ResponseApi().error_response(400, 'Update Product', f'Product {id_product} not found', start_time)
                                return ResponseApi().response_api(result)
                            data_product = _get_product_schema().dump(product)
                            image = data_product['image']
                            id_cloudinary = data_product['id_cloudinary'] or ''
                            if form_value.get('image'):
                                uploaded = _upload_image(form_value['image'], old_public_id=data_product.get('id_cloudinary') or '')
                                if uploaded is None:
                                    return _bad_image_response(start_time, 'Update Product')
                                uploaded_name, uploaded_cloud = uploaded
                                if uploaded_name:
                                    image = uploaded_name
                                    id_cloudinary = uploaded_cloud
                            datas = {
                                'id': id_product,
                                'name': form_value['name'],
                                'id_category': form_value['id_category'],
                                'id_company': cek_session['data']['id_company'],
                                'description': form_value['description'],
                                'image': image,
                                'id_cloudinary': id_cloudinary,
                                'id_imagekit': '',
                                'stock': form_value['stock'],
                                'price': form_value['price'],
                            }
                            ProductModels.query.filter_by(id=id_product).update(datas)
                            db.session.commit()
                            updated = ProductModels.query.filter_by(id=id_product).first()
                            view = _product_view(_get_product_schema().dump(updated))
                            view['id_company'] = datas['id_company']
                            resultData.append(view)
                        result = ResponseApi().error_response(200, 'Update Product', 'Product updated successfully.', start_time, resultData)
                    except Exception as e:
                        db.session.rollback()
                        raise_db_error(e)
                        result = ResponseApi().error_response(400, 'Update Product', str(e), start_time)
                else:
                    result = ResponseApi().error_response(400, 'Update Product', 'Form Request Is Empty', start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], 'Update Product', cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, 'Update Product', 'Authentication signature calculation is wrong', start_time)
        return ResponseApi().response_api(result)

    def delete_product(self, param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            if form_value['delete_all']:
                                products = ProductModels.query.order_by(ProductModels.id.asc()).all()
                                for product in products:
                                    data = _get_product_schema().dump(product)
                                    _delete_cloudinary(data.get('id_cloudinary') or '')
                                    resultData.append({'id_product': data['id'], 'name': data['name']})
                                db.session.query(ProductModels).delete()
                                db.session.commit()
                            else:
                                id_product = form_value['id_product']
                                product = ProductModels.query.filter_by(id=id_product).first()
                                if product is None:
                                    raise ValueError(f'Product {id_product} not found')
                                data = _get_product_schema().dump(product)
                                _delete_cloudinary(data.get('id_cloudinary') or '')
                                db.session.delete(product)
                                db.session.commit()
                                resultData.append({'id_product': data['id'], 'name': data['name']})
                        result = ResponseApi().error_response(200, 'Delete Product', 'Product deleted successfully.', start_time, resultData)
                    except Exception as e:
                        db.session.rollback()
                        raise_db_error(e)
                        result = ResponseApi().error_response(400, 'Delete Product', str(e), start_time)
                else:
                    result = ResponseApi().error_response(400, 'Delete Product', 'Form Request Is Empty', start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], 'Delete Product', cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, 'Delete Product', 'Authentication signature calculation is wrong', start_time)
        return ResponseApi().response_api(result)
