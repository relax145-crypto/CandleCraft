from odoo import api, fields, models, _
from odoo.exceptions import ValidationError


class MrpProduction(models.Model):
    _inherit = 'mrp.production'

    candle_formulation_id = fields.Many2one('candle.formulation', string='Formulation CandleCraft', check_company=True,
                                            ondelete='restrict', copy=False)

    @api.constrains('candle_formulation_id', 'product_id', 'company_id')
    def _check_candle_formulation(self):
        for order in self.filtered('candle_formulation_id'):
            formulation = order.candle_formulation_id
            if formulation.state != 'validated' or formulation.product_id != order.product_id:
                raise ValidationError(_('La formulation doit être validée et correspondre à l’article fabriqué.'))

    def action_confirm(self):
        self._check_candle_formulation()
        return super().action_confirm()
