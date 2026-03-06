from odoo import models, fields, api

class SaleOrderDiscount(models.TransientModel):
    _inherit = 'sale.order.discount'

    @api.model
    def default_get(self, fields_list):
        res = super().default_get(fields_list)
        cfg = self.env['ir.config_parameter'].sudo()
        dtype = cfg.get_param('sale.discount_type')

        if dtype == 'amount':
            res['discount_type'] = 'amount'
        else:
            res['discount_type'] = 'sol_discount'

        return res