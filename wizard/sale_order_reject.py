from odoo import models, fields, api
from odoo.exceptions import ValidationError


class SaleOrderRejectWizard(models.TransientModel):
    _name = 'sale.order.reject.wizard'
    _description = 'Reject Sale Order Wizard'

    order_id = fields.Many2one('sale.order', required=True)
    reason = fields.Text(string="Rejection Reason", required=True)

    def action_confirm_reject(self):
        self.ensure_one()

        order = self.order_id

        line = order._get_current_approval_line()

        if self.env.user not in line.user_ids:
            raise ValidationError("You cannot reject this level.")

        line.write({
            'state': 'rejected',
            'reason': self.reason,
            'approved_by': self.env.user.id,
            'approved_date': fields.Datetime.now()
        })
        order.rejection_reason = self.reason
        order.state = 'draft'