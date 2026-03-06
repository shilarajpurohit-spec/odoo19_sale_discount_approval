from odoo import models, fields, api
from odoo.exceptions import ValidationError

class MultiApprovalLevel(models.Model):
    _name = 'multi.approval.level'
    _description = 'Approval Level'
    _order = 'sequence'

    sequence = fields.Integer(default=1, required=True)
    name = fields.Char(required=True)
    min_discount = fields.Float("Minimum Discount %")
    config_id = fields.Many2one(
        'multi.approval.config',
        required=True,
        ondelete='cascade'
    )

    user_ids = fields.Many2many(
        'res.users',
        string="Assigned Users",
        required=True
    )

    @api.constrains('user_ids')
    def _check_users_assigned(self):
        for level in self:
            if not level.user_ids:
                raise ValidationError("Each approval level must have at least one assigned user.")

    @api.constrains('sequence', 'config_id')
    def _check_unique_sequence(self):
        for level in self:
            existing = self.search_count([
                ('config_id', '=', level.config_id.id),
                ('sequence', '=', level.sequence),
                ('id', '!=', level.id)
            ])
            if existing:
                raise ValidationError("Sequence must be unique per configuration.")            