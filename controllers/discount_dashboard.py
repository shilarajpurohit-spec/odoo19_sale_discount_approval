from odoo import http
from odoo.http import request
from datetime import datetime, timedelta, time
from odoo.fields import Date
from collections import Counter


class DiscountDashboard(http.Controller):

    def _get_date_range(self, period, date_from, date_to):
        today = datetime.today()

        if date_from and date_to:
            return (
                datetime.combine(Date.to_date(date_from), time.min),
                datetime.combine(Date.to_date(date_to), time.max),
            )

        period_map = {
            "daily": today.replace(hour=0, minute=0, second=0, microsecond=0),
            "weekly": (today - timedelta(days=today.weekday())).replace(
                hour=0, minute=0, second=0, microsecond=0
            ),
            "monthly": today.replace(day=1, hour=0, minute=0, second=0, microsecond=0),
        }

        return period_map.get(period, today.replace(hour=0, minute=0, second=0, microsecond=0)), today

    def _get_orders(self, date_from, date_to):

        orders = request.env["sale.order"].sudo().search([
            ("date_order", ">=", date_from),
            ("date_order", "<=", date_to),
        ])

        return orders

    def _get_chart_data(self, orders):

        discount_by_salesperson = Counter()
        discount_by_customer = Counter()

        for order in orders:

            discount = order.discount_amount

            if discount <= 0:
                continue

            salesperson = order.user_id.name or "Unknown"
            customer = order.partner_id.name or "Unknown"

            discount_by_salesperson[salesperson] += discount
            discount_by_customer[customer] += discount

        top_customers = dict(
            sorted(discount_by_customer.items(), key=lambda x: x[1], reverse=True)[:10]
        )

        return dict(discount_by_salesperson), top_customers

    @http.route("/discount_dashboard/data", type="jsonrpc", auth="user")
    def get_dashboard_data(self, period="daily", date_from=None, date_to=None):

        date_from, date_to = self._get_date_range(period, date_from, date_to)

        orders = self._get_orders(date_from, date_to)

        # Orders that have discount
        discount_orders = orders.filtered(lambda o: o.discount_amount > 0 and o.state == "sale")
        # Total discount amount provided
        discount_provided = sum(o.discount_amount for o in discount_orders)
        # Number of orders with discount
        discount_provided_orders = len(discount_orders)

        # Orders currently under approval
        approval_orders = orders.filtered(lambda o: o.state == "to_approve")
        # Number of orders in approval process
        approval_in_process_orders = len(approval_orders)
        # Discount amount under approval
        approval_in_process_discount = sum(o.discount_amount for o in approval_orders)

        discount_by_salesperson, top_customers = self._get_chart_data(discount_orders)

        return {

            "discount_provided": {
                "count": round(discount_provided, 2),
                "ids": discount_orders.ids,
            },

            "discount_provided_orders": {
                "count": discount_provided_orders,
                "ids": discount_orders.ids,
            },

            "approval_in_process_orders": {
                "count": approval_in_process_orders,
                "ids": approval_orders.ids,
            },

            "approval_in_process_discount": {
                "count": round(approval_in_process_discount, 2),
                "ids": approval_orders.ids,
            },

            "discount_by_salesperson": discount_by_salesperson,
            "top_customers": top_customers,
        }