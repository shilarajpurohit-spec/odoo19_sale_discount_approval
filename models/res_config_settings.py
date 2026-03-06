from odoo import models, fields, api, _
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    discount_percentage = fields.Float(
        string="Discount Limit (%)",
        config_parameter='sale.discount_limit_percent'
    )
    discount_amount = fields.Float(
        string="Discount Limit Amount",
        config_parameter='sale.discount_limit_amount'
    )
    discount_type = fields.Selection(
        [
            ('percent', 'Percentage'),
            ('amount', 'Fixed Amount'),
        ],
        string="Discount Type",
        config_parameter="sale.discount_type",
        default = 'percent'
    )

    currency_id = fields.Many2one('res.currency',
        default=lambda self: self.env.company.currency_id)

    @api.constrains('group_discount_per_so_line', 'discount_type', 'discount_percentage',
                    'discount_amount')
    def _check_discount_configuration(self):
        for rec in self:
            if rec.group_discount_per_so_line:
                if rec.discount_type == 'percent':
                    if not rec.discount_percentage:
                        raise ValidationError(
                            "Please enter Discount Percentage limit."
                        )

                if rec.discount_type == 'amount':
                    if not rec.discount_amount:
                        raise ValidationError(
                            "Please enter Discount Amount limit."
                        )