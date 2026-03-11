from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    multi_approval_config_id = fields.Many2one(
        'multi.approval.config',
        string="Approval Configuration",
        store=True
    )
    state = fields.Selection(
        selection_add=[
            ('to_approve', 'To Approve'),
        ],
        ondelete={'to_approve': 'set default'}
    )
    approval_line_ids = fields.One2many(
        'sale.order.approval.line',
        'order_id',
        string="Approval Lines"
    )
    is_current_approver = fields.Boolean(
    compute="_compute_is_current_approver"
    )
    rejection_reason = fields.Text(
        string="Rejection Reason",
        readonly=True
    )
    is_approved = fields.Boolean(
        string="Approval Completed",
        default=False,
        readonly=True
    )
    discount_amount = fields.Float(
        string="Discount Amount",
        compute="_compute_discount_amount",
        store=True
    )

    @api.depends('order_line.price_unit','order_line.product_uom_qty','order_line.discount')
    def _compute_discount_amount(self):
        for order in self:
            order.discount_amount = sum(
                line.price_unit * line.product_uom_qty * line.discount / 100
                for line in order.order_line
            )

    def _compute_is_current_approver(self):
        for order in self:
            line = order.approval_line_ids.filtered(lambda l: l.state == 'pending')[:1]
            order.is_current_approver = self.env.user in line.user_ids

    @api.onchange('partner_id')
    def _onchange_partner_id_set_approval(self):
        for order in self:
            config = False
            if order.partner_id.is_discount_approval:
                config = order.partner_id.is_discount_approval
            else:
                config = self.env['multi.approval.config'].search(
                    [('is_default', '=', True)],
                    limit=1
                )

            order.multi_approval_config_id = config

    def _is_discount_exceeding_limit(self):
        """ Returns True if discount exceeds configured limit."""
        self.ensure_one()
        if not self.env.user.has_group('sale.group_discount_per_so_line') \
            or self.env.user.has_group('sales_team.group_sale_manager'):
             return False

        config = self.env['ir.config_parameter'].sudo()
        dtype = config.get_param('sale.discount_type')

        percent_limit = float(config.get_param('sale.discount_limit_percent') or 0)
        amount_limit = float(config.get_param('sale.discount_limit_amount') or 0)
        
        total_before_discount = sum(line.price_unit * line.product_uom_qty
            for line in self.order_line if line.price_unit > 0)

        total_after_discount = self.amount_untaxed
        discount_amount = total_before_discount - total_after_discount

        if dtype == 'amount':
            return discount_amount > amount_limit
        if dtype == 'percent' and total_before_discount:
            discount_percent = (discount_amount / total_before_discount) * 100
            return discount_percent > percent_limit
        return False

    def send_order_to_approve(self):
        self.ensure_one()
        self.state = 'to_approve'
        return True
        
    def action_confirm(self):
        for order in self:
            if order._is_discount_exceeding_limit():
                order.multi_approval_config_id = order._get_approval_config()
                order._create_approval_lines()
                order.send_order_to_approve()
                return True

        return super().action_confirm()

    def action_quotation_send(self):
        for order in self:
            if order._is_discount_exceeding_limit():
                order.send_order_to_approve()
                return True

        return super(SaleOrder, self).action_quotation_send()

    def action_approve_level(self):
        self.ensure_one()
        line = self.approval_line_ids.filtered(lambda l: l.state == 'pending')[:1]
        if not line:
            return True

        if self.env.user not in line.user_ids:
            raise ValidationError("You cannot approve this level.")

        line.write({
            'state': 'approved',
            'approved_by': self.env.user.id,
            'approved_date': fields.Datetime.now()
        })

        next_line = self.approval_line_ids.filtered(lambda l: l.state == 'pending')[:1]

        if not next_line:
            self.is_approved = True
            self.state = 'draft'
            super(SaleOrder, self).action_confirm()
        return True

    def action_reject_level(self):
        self.ensure_one()

        return {
            'type': 'ir.actions.act_window',
            'name': 'Reject Sale Order',
            'res_model': 'sale.order.reject.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_order_id': self.id
            }
        }

    def _get_approval_config(self):
        self.ensure_one()

        config = self.partner_id.is_discount_approval

        if not config:
            config = self.env['multi.approval.config'].search(
                [('is_default', '=', True)],
                limit=1
            )
        if not config:
            raise ValidationError(
                _("No default approval configuration defined. Please configure one.")
            )
        return config

    def _create_approval_lines(self):
        for order in self:

            order.approval_line_ids.unlink()
            config = order._get_approval_config()

            lines = []
            for level in config.level_ids.sorted('sequence'):
                lines.append((0, 0, {
                    'level': level.name,
                    'user_ids': [(6, 0, level.user_ids.ids)],
                    'state': 'pending'
                }))

            order.approval_line_ids = lines

    def _get_current_approval_line(self):
        self.ensure_one()

        return self.approval_line_ids.filtered(
            lambda l: l.state == 'pending'
        )[:1]

    def write(self, vals):
        res = super().write(vals)

        fields_that_reset_approval = [
            'order_line',
            'amount_total',
            'amount_untaxed'
        ]

        if any(field in vals for field in fields_that_reset_approval):
            for order in self:
                if order.approval_line_ids:
                    order.approval_line_ids.unlink()

                    order.write({
                        'state': 'draft',
                        'is_approved': False
                    })

        return res

    def action_reset_approval(self):
        for order in self:

            order.approval_line_ids.unlink()

            order.write({
                'state': 'draft',
                'is_approved': False
            })

class SaleOrderApprovalLine(models.Model):
    _name = 'sale.order.approval.line'
    _description = 'Sale Order Approval Line'
    _order = 'level'

    order_id = fields.Many2one('sale.order', string='Sale Order', ondelete='cascade', required=True)
    level = fields.Char(string='Level', required=True)
    user_ids = fields.Many2many('res.users', 'sale_order_approval_line_user_rel', 'line_id', 'user_id', string='Approves')
    state = fields.Selection([
            ('pending', 'Pending'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        string='Status', default='pending')
    reason = fields.Text(string='Reason')
    approved_by = fields.Many2one('res.users', string='Action By', readonly=True)
    approved_date = fields.Datetime(string='Action Date')