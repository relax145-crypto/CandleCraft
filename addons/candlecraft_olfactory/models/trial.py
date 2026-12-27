from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError


class CandleTrial(models.Model):
    _name = 'candle.trial'
    _description = 'Essai de diffusion olfactive'
    _order = 'date desc, id desc'
    _check_company_auto = True

    name = fields.Char('Référence', required=True, readonly=True, copy=False, default='Nouveau')
    formulation_id = fields.Many2one('candle.formulation', string='Formulation', required=True, ondelete='cascade',
                                      index=True, check_company=True)
    company_id = fields.Many2one(related='formulation_id.company_id', store=True, readonly=True)
    product_id = fields.Many2one(related='formulation_id.product_id', store=True)
    fragrance_pct = fields.Float(related='formulation_id.fragrance_pct', string='Concentration (%)', store=True)
    date = fields.Date('Date de l’essai', required=True, default=fields.Date.context_today)
    evaluator_id = fields.Many2one('res.users', string='Évaluateur', required=True, default=lambda self: self.env.user)
    room_volume = fields.Float('Volume pièce (m³)', required=True, default=30)
    ventilation = fields.Selection([('low', 'Faible'), ('medium', 'Moyenne'), ('high', 'Forte')],
                                   string='Ventilation', required=True, default='medium')
    duration = fields.Float('Durée observation (min)', required=True, default=60)
    intensity = fields.Float('Intensité (0–10)', required=True)
    persistence = fields.Float('Persistance (0–10)', required=True)
    uniformity = fields.Float('Homogénéité (0–10)', required=True)
    score = fields.Float('Score (/100)', compute='_compute_score', store=True, digits=(12, 2), aggregator='avg')
    state = fields.Selection([('draft', 'À mesurer'), ('done', 'Terminé')], default='draft', required=True, readonly=True, copy=False)
    notes = fields.Text('Observations')

    @api.depends('intensity', 'persistence', 'uniformity')
    def _compute_score(self):
        for rec in self:
            rec.score = round(4 * rec.intensity + 3 * rec.persistence + 3 * rec.uniformity, 2)

    @api.constrains('room_volume', 'duration', 'intensity', 'persistence', 'uniformity')
    def _check_measurements(self):
        for rec in self:
            if not 0 < rec.room_volume <= 10000 or not 0 < rec.duration <= 1440:
                raise ValidationError(_('Le volume et la durée doivent être positifs (maximum 10 000 m³ et 1 440 min).'))
            if any(not 0 <= value <= 10 for value in (rec.intensity, rec.persistence, rec.uniformity)):
                raise ValidationError(_('Chaque note doit être comprise entre 0 et 10.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('state', 'draft') != 'draft':
                raise UserError(_('Un essai doit commencer à mesurer.'))
            formulation = self.env['candle.formulation'].browse(vals.get('formulation_id'))
            if formulation.state != 'testing':
                raise UserError(_('Lancez d’abord la campagne d’essais de la formulation.'))
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('candle.trial') or 'Nouveau'
        return super().create(vals_list)

    def write(self, vals):
        if {'state', 'name', 'formulation_id'}.intersection(vals):
            raise UserError(_('Le statut et la formulation ne sont pas modifiables directement.'))
        if any(r.state != 'draft' or r.formulation_id.state != 'testing' for r in self):
            raise UserError(_('Un essai terminé ou une formulation clôturée est verrouillé.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_open(self):
        if any(r.state != 'draft' or r.formulation_id.state != 'testing' for r in self):
            raise UserError(_('Seuls les essais ouverts d’une campagne active peuvent être supprimés.'))

    def action_done(self):
        for rec in self:
            if rec.state != 'draft' or rec.formulation_id.state != 'testing':
                raise UserError(_('L’essai n’est pas modifiable.'))
            rec._check_measurements()
        return super(CandleTrial, self).write({'state': 'done'})
