from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    is_discount_approval = fields.Many2one('multi.approval.config', string="Discount Approval")