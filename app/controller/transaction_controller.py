from app.models.transaction_models import TransactionModels, TransactionSchema
from flask_restful import Resource
from app.helpers.helpers import Helpers, raise_db_error
from app.helpers.response import ResponseApi
from app.manage import db
import io

_transaction_schema = None
_transactions_schema = None


def _get_transaction_schema():
    global _transaction_schema, _transactions_schema

    if _transaction_schema is None:
        _transaction_schema = TransactionSchema()
        _transactions_schema = TransactionSchema(many=True)

    return _transaction_schema


def _get_transactions_schema():
    _get_transaction_schema()
    return _transactions_schema


class TransactionController(Resource):
    def get_transaction(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                if form_req:
                    try:
                        show_all = form_req['show_all']
                        id_transaction = form_req['id_transaction']
                        if show_all:
                            Transaction = TransactionModels.query.all()
                            data = _get_transactions_schema().dump(Transaction)
                            
                        else:
                            Transaction = TransactionModels.query.filter_by(id=id_transaction).first()
                            data = _get_transactions_schema().dump(Transaction)
                        
                        result = ResponseApi().error_response(200, "Get Transaction", "Transactions loaded successfully.", start_time, data)
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Get Transaction", error, start_time) 
                else:
                    result = ResponseApi().error_response(400, "Get Transaction", "Request form is empty.", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Get Transaction", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Get Transaction", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response
    
    def insert_transaction(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                if form_req:
                    try:
                        # T-05/T-01: terima object tunggal { ... , items: [...] }
                        if isinstance(form_req, dict):
                            tx = form_req
                            items = tx.get('items') or []
                            if not isinstance(items, list) or len(items) == 0:
                                result = ResponseApi().error_response(400, "Insert Transaction", "Items is required", start_time)
                                response = ResponseApi().response_api(result)
                                return response

                            # validasi field dasar
                            required = ['id_company','id_user_company','buyer_name','date_time','amount_of_charge','payment_method']
                            for f in required:
                                if f not in tx or tx[f] in (None, ''):
                                    result = ResponseApi().error_response(400, "Insert Transaction", f"{f} is required", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response

                            allowed_methods = {'cash','qris','debit','transfer','other'}
                            if str(tx['payment_method']).lower() not in allowed_methods:
                                result = ResponseApi().error_response(400, "Insert Transaction", "Payment method is invalid.", start_time)
                                response = ResponseApi().response_api(result)
                                return response
                            payment_method = str(tx['payment_method']).lower()

                            # validasi items + hitung total
                            normalized_items = []
                            calc_total = 0
                            for it in items:
                                try:
                                    id_product = int(it['id_product'])
                                    qty = int(it['qty'])
                                    price = float(it['price'])
                                except Exception:
                                    result = ResponseApi().error_response(400, "Insert Transaction", "Item format is invalid", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                                if qty <= 0:
                                    result = ResponseApi().error_response(400, "Insert Transaction", "Quantity must be greater than 0.", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                                if price < 0:
                                    result = ResponseApi().error_response(400, "Insert Transaction", "price is invalid", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                                calc_total += qty * price
                                normalized_items.append({'id_product': id_product, 'qty': qty, 'price': price})

                            try:
                                amount_of_charge = float(tx['amount_of_charge'])
                            except Exception:
                                result = ResponseApi().error_response(400, "Insert Transaction", "amount_of_charge is invalid", start_time)
                                response = ResponseApi().response_api(result)
                                return response

                            if abs(calc_total - amount_of_charge) > 0.01:
                                result = ResponseApi().error_response(400, "Insert Transaction", "The total does not match the cart items.", start_time)
                                response = ResponseApi().response_api(result)
                                return response

                            # validasi produk + stok (atomik: lock row)
                            from app.models.product_models import ProductModels
                            from app.models.cart_models import CartModels
                            company_id = tx['id_company']
                            locked_products = {}
                            for it in normalized_items:
                                product = ProductModels.query.filter_by(id=it['id_product']).with_for_update().first()
                                if product is None:
                                    db.session.rollback()
                                    result = ResponseApi().error_response(400, "Insert Transaction", f"Product {it['id_product']} not found", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                                # pastikan produk milik company yang sama (jika ada id_company)
                                if getattr(product, 'id_company', None) is not None and company_id is not None:
                                    if int(product.id_company) != int(company_id):
                                        db.session.rollback()
                                        result = ResponseApi().error_response(400, "Insert Transaction", f"Product {it['id_product']} not found", start_time)
                                        response = ResponseApi().response_api(result)
                                        return response
                                current_stock = int(product.stock or 0)
                                if current_stock < it['qty']:
                                    db.session.rollback()
                                    result = ResponseApi().error_response(400, "Insert Transaction", f"Not enough stock for product {it['id_product']}.", start_time)
                                    response = ResponseApi().response_api(result)
                                    return response
                                locked_products[it['id_product']] = product

                            # simpan transaksi + item + kurangi stok (satu commit)
                            new_transaction = TransactionModels(
                                tx['id_company'], tx['id_user_company'], tx.get('id_user_buyer'),
                                tx['buyer_name'], tx['date_time'], amount_of_charge
                            )
                            # simpan payment_method bila kolom ada
                            if hasattr(new_transaction, 'payment_method'):
                                new_transaction.payment_method = payment_method
                            db.session.add(new_transaction)
                            db.session.flush()  # dapatkan id

                            for it in normalized_items:
                                product = locked_products[it['id_product']]
                                product.stock = int(product.stock or 0) - it['qty']
                                cart_row = CartModels(new_transaction.id, it['id_product'], it['qty'], it['price'])
                                db.session.add(cart_row)

                            db.session.commit()

                            data = {
                                "id_transaction": new_transaction.id,
                                "id_company": tx['id_company'],
                                "id_user_company": tx['id_user_company'],
                                "id_user_buyer": tx.get('id_user_buyer'),
                                "buyer_name": tx['buyer_name'],
                                "date_time": str(tx['date_time']),
                                "payment_method": payment_method,
                                "amount_of_charge": amount_of_charge,
                                "items": normalized_items,
                            }
                            result = ResponseApi().error_response(200, "Insert Transaction", "Transaction saved successfully.", start_time, data)
                        else:
                            # kompatibilitas lama: array transaksi (tanpa item/stok)
                            resultData = []
                            for form_value in form_req:
                                id_company = form_value['id_company']
                                id_user_company = form_value['id_user_company']
                                id_user_buyer = form_value['id_user_buyer']
                                buyer_name = form_value['buyer_name']
                                date_time = form_value['date_time']
                                amount_of_charge = form_value['amount_of_charge']
                                new_transaction = TransactionModels(id_company, id_user_company, id_user_buyer, 
                                        buyer_name, date_time, amount_of_charge)
                                db.session.add(new_transaction)
                                db.session.commit()
                                data = {
                                    "id_company" : id_company,
                                    "id_user_company" : id_user_company,
                                    "id_user_buyer" : id_user_buyer,
                                    "buyer_name" : buyer_name,
                                    "date_time" : date_time,
                                    "amount_of_charge" : amount_of_charge,
                                }
                                resultData.append(data)
                            result = ResponseApi().error_response(200, "Insert Transaction", "Transaction saved successfully.", start_time, resultData)

                    except Exception as e:
                        db.session.rollback()
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Insert Transaction", error, start_time) 
                else:
                    result = ResponseApi().error_response(400, "Insert Transaction", "Request form is empty.", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Insert Transaction", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Insert Transaction", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response
        
    def update_transaction(self,param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                form_req = param['form']
                resultData = []
                if form_req:
                    try:
                        for form_value in form_req:
                            id_transaction = form_value['id_transaction']
                            id_company = form_value['id_company']
                            id_user_company = form_value['id_user_company']
                            id_user_buyer = form_value['id_user_buyer']
                            buyer_name = form_value['buyer_name']
                            date_time = form_value['date_time']
                            amount_of_charge = form_value['amount_of_charge']
                            data = {
                                "id" : id_transaction,
                                "id_company" : id_company,
                                "id_user_company" : id_user_company,
                                "id_user_buyer" : id_user_buyer,
                                "buyer_name" : buyer_name,
                                "date_time" : date_time,
                                "amount_of_charge" : amount_of_charge,
                            }
                            Transaction = TransactionModels.query.filter_by(id=id_transaction)
                            Transaction.update(data)
                            db.session.commit()
                            resultData.append(data)
                        
                        result = ResponseApi().error_response(200, "Update Transaction", "Transaction updated successfully.", start_time, resultData)
                        # print(result)
                        # pdb.run('mymodule.test()')
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Update Transaction", error, start_time) 
                else:
                    result = ResponseApi().error_response(400, "Update Transaction", "Request form is empty.", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Update Transaction", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Update Transaction", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response

    def delete_transaction(self,param):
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
                                Transaction = TransactionModels.query.order_by(TransactionModels.id.asc())
                                data_transaction = _get_transactions_schema().dump(Transaction)
                                for transaction_value in data_transaction:
                                    data = {
                                        'id':transaction_value['id'],
                                        "id_company" : transaction_value['id_company'],
                                        "id_user_company" : transaction_value['id_user_company'],
                                        "id_user_buyer" : transaction_value['id_user_buyer'],
                                        "buyer_name" : transaction_value['buyer_name'],
                                        "date_time" : transaction_value['date_time'],
                                        "amount_of_charge" : transaction_value['amount_of_charge'],
                                    }
                                    resultData.append(data)
                                TransactionModels.query.delete()
                                db.session.commit()
                            else:
                                id_transaction = form_value['id_transaction']
                                Transaction = TransactionModels.query.filter_by(id=id_transaction).first()
                                transaction_value = _get_transaction_schema().dump(Transaction)
                                db.session.delete(Transaction)
                                db.session.commit()
                                data = {
                                    'id':transaction_value['id'],
                                    "id_company" : transaction_value['id_company'],
                                    "id_user_company" : transaction_value['id_user_company'],
                                    "id_user_buyer" : transaction_value['id_user_buyer'],
                                    "buyer_name" : transaction_value['buyer_name'],
                                    "date_time" : transaction_value['date_time'],
                                    "amount_of_charge" : transaction_value['amount_of_charge'],
                                }
                                resultData.append(data)
                        
                        result = ResponseApi().error_response(200, "Delete Transaction", "Transaction deleted successfully.", start_time, resultData)
                    except Exception as e:
                        raise_db_error(e)
                        error  = str(e)
                        result = ResponseApi().error_response(400, "Delete Transaction", error, start_time) 
                else:
                    result = ResponseApi().error_response(400, "Delete Transaction", "Request form is empty.", start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Delete Transaction", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Delete Transaction", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response