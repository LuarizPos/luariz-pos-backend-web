from app.models.category_models import CategoryModels
from app.models.product_models import ProductModels
from app.models.transaction_models import TransactionModels
from app.models.cart_models import CartModels
from flask_restful import Resource
from app.helpers.helpers import Helpers, raise_db_error
from app.helpers.response import ResponseApi
from app.manage import db
from datetime import datetime, timedelta, timezone
from sqlalchemy import func


class DashboardController(Resource):
    def _period_start(self, period):
        now = datetime.now(timezone.utc)
        if period == 'today':
            return now.replace(hour=0, minute=0, second=0, microsecond=0)
        days = {
            '7d': 7,
            '30d': 30,
            '90d': 90,
            '180d': 180,
            '365d': 365,
        }.get(period)
        if days:
            return now - timedelta(days=days)
        return None

    def get_dashboard(self, param):
        start_time = ResponseApi().microtime(True)
        if Helpers().cek_auth(param):
            cek_session = Helpers().cek_session(param)
            if cek_session['code'] == 200:
                try:
                    total_category = CategoryModels.query.count()
                    total_product = ProductModels.query.count()

                    form = param.get('form') or {}
                    period = (form.get('period') if isinstance(form, dict) else None) or 'all'
                    start = self._period_start(period)

                    tx_query = TransactionModels.query
                    if start is not None:
                        tx_query = tx_query.filter(TransactionModels.date_time >= start)

                    total_transactions = tx_query.count()
                    total_revenue = tx_query.with_entities(func.coalesce(func.sum(TransactionModels.amount_of_charge), 0)).scalar() or 0

                    # total customers: distinct buyer_name (fallback to id_user_buyer)
                    customer_query = tx_query.with_entities(TransactionModels.buyer_name)
                    buyers = set()
                    for (name,) in customer_query.all():
                        key = (name or '').strip().lower()
                        if key:
                            buyers.add(key)
                    total_customers = len(buyers)

                    # items sold: sum cart qty for transactions in period
                    cart_q = db.session.query(func.coalesce(func.sum(CartModels.qty), 0)).join(
                        TransactionModels, CartModels.id_transaction == TransactionModels.id
                    )
                    if start is not None:
                        cart_q = cart_q.filter(TransactionModels.date_time >= start)
                    items_sold = cart_q.scalar() or 0

                    data = {
                        'Product': {'total_product': total_product},
                        'Category': {'total_category': total_category},
                        'period': period,
                        'total_transactions': int(total_transactions),
                        'total_revenue': float(total_revenue),
                        'items_sold': int(items_sold),
                        'total_customers': int(total_customers),
                    }

                    result = ResponseApi().error_response(200, "Get Dashboard", "Dashboard loaded successfully.", start_time, data)
                except Exception as e:
                    raise_db_error(e)
                    error = str(e)
                    result = ResponseApi().error_response(400, "Get Dashboard", error, start_time)
            else:
                result = ResponseApi().error_response(cek_session['code'], "Get Dashboard", cek_session['message'], start_time)
        else:
            result = ResponseApi().error_response(400, "Get Dashboard", "Authentication failed.", start_time)
        response = ResponseApi().response_api(result)
        return response
