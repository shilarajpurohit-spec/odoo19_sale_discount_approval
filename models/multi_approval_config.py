from odoo import models, fields, api
from odoo.exceptions import ValidationError


class MultiApprovalConfig(models.Model):
    _name = 'multi.approval.config'
    _description = 'Multi Level Approval Configuration'
    _rec_name = 'name'

    name = fields.Char(required=True)
    is_default = fields.Boolean(string="Default")
    level_ids = fields.One2many(
        'multi.approval.level',
        'config_id',
        string="Approval Levels",
        copy=True
    )

    @api.constrains('is_default')
    def _check_only_one_default(self):
        for record in self:
            if record.is_default:
                count = self.search_count([
                    ('is_default', '=', True),
                    ('id', '!=', record.id)
                ])
                if count:
                    raise ValidationError("Only one configuration can be marked as Default.")

    @api.constrains('level_ids')
    def _check_levels_exist(self):
        for record in self:
            if not record.level_ids:
                raise ValidationError("At least one approval level is required.")