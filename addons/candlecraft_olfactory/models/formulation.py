from odoo import api, fields, models, _
from odoo.exceptions import UserError, ValidationError, AccessError


class CandleFormulation(models.Model):
    _name = 'candle.formulation'
    _description = 'Formulation de bougie'
    _order = 'id desc'
    _check_company_auto = True

    name = fields.Char('Référence', required=True, readonly=True, default='Nouveau', copy=False)
    title = fields.Char('Nom / version', required=True)
    company_id = fields.Many2one('res.company', required=True, default=lambda self: self.env.company)
    product_id = fields.Many2one('product.product', string='Article fini', required=True, check_company=True,
                                 domain="[('type', '=', 'consu')]")
    fragrance = fields.Char('Parfum', required=True)
    wax = fields.Selection([('soy', 'Soja'), ('rapeseed', 'Colza'), ('beeswax', "Cire d’abeille"),
                            ('blend', 'Mélange')], string='Type de cire', required=True, default='soy')
    total_mass = fields.Float('Masse nette (g)', required=True, default=200)
    fragrance_pct = fields.Float('Concentration parfum (%)', required=True, default=8)
    fragrance_mass = fields.Float('Masse parfum (g)', compute='_compute_masses', store=True, digits=(12, 2))
    wax_mass = fields.Float('Masse cire (g)', compute='_compute_masses', store=True, digits=(12, 2))
    threshold = fields.Float('Seuil de qualification (/100)', required=True, default=75)
    trial_ids = fields.One2many('candle.trial', 'formulation_id', string='Essais')
    completed_count = fields.Integer('Essais terminés', compute='_compute_results', store=True)
    average_score = fields.Float('Score moyen (/100)', compute='_compute_results', store=True, digits=(12, 2))
    minimum_score = fields.Float('Score minimal (/100)', compute='_compute_results', store=True, digits=(12, 2))
    eligible = fields.Boolean('Qualifiable', compute='_compute_results', store=True)
    state = fields.Selection([('draft', 'Brouillon'), ('testing', 'En essais'), ('validated', 'Validée'),
                             ('rejected', 'Rejetée')], default='draft', required=True, readonly=True, copy=False)
    validated_by = fields.Many2one('res.users', string='Validée par', readonly=True, copy=False)
    validated_on = fields.Datetime('Date de validation', readonly=True, copy=False)
    notes = fields.Text('Observations de formulation')
    production_ids = fields.One2many('mrp.production', 'candle_formulation_id', string='Ordres de fabrication')

    @api.depends('total_mass', 'fragrance_pct')
    def _compute_masses(self):
        for rec in self:
            rec.fragrance_mass = rec.total_mass * rec.fragrance_pct / 100
            rec.wax_mass = rec.total_mass - rec.fragrance_mass

    @api.depends('trial_ids.state', 'trial_ids.score', 'threshold')
    def _compute_results(self):
        for rec in self:
            scores = rec.trial_ids.filtered(lambda t: t.state == 'done').mapped('score')
            rec.completed_count = len(scores)
            rec.average_score = round(sum(scores) / len(scores), 2) if scores else 0
            rec.minimum_score = min(scores) if scores else 0
            rec.eligible = len(scores) >= 2 and rec.average_score >= rec.threshold and rec.minimum_score >= 60 and not rec.trial_ids.filtered(lambda t: t.state != 'done')


    @api.constrains('total_mass', 'fragrance_pct', 'threshold')
    def _check_parameters(self):
        for rec in self:
            if not 0 < rec.total_mass <= 100000:
                raise ValidationError(_('La masse nette doit être strictement positive (maximum 100 kg).'))
            if not 0 < rec.fragrance_pct <= 20:
                raise ValidationError(_('Le pourcentage de parfum doit être compris entre 0 (exclu) et 20.'))
            if not 60 <= rec.threshold <= 100:
                raise ValidationError(_('Le seuil doit être compris entre 60 et 100.'))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('state', 'draft') != 'draft' or vals.get('validated_by') or vals.get('validated_on'):
                raise UserError(_('Une formulation doit commencer au brouillon.'))
            if vals.get('name', 'Nouveau') == 'Nouveau':
                vals['name'] = self.env['ir.sequence'].next_by_code('candle.formulation') or 'Nouveau'
        return super().create(vals_list)

    def write(self, vals):
        if {'state', 'validated_by', 'validated_on', 'name'}.intersection(vals):
            raise UserError(_('Utilisez les boutons du workflow.'))
        formula_fields = {'title', 'product_id', 'fragrance', 'wax', 'total_mass', 'fragrance_pct', 'threshold', 'company_id', 'notes'}
        if formula_fields.intersection(vals) and any(r.state != 'draft' for r in self):
            raise UserError(_('La formulation est verrouillée après le lancement des essais. Créez une nouvelle version.'))
        return super().write(vals)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft(self):
        if any(r.state != 'draft' for r in self):
            raise UserError(_('Seule une formulation au brouillon peut être supprimée.'))

    def _manager_only(self):
        if not self.env.su and not self.env.user.has_group('candlecraft_olfactory.group_candle_manager'):
            raise AccessError(_('Seul le responsable qualité peut prendre cette décision.'))

    def _transition(self, expected, target, **extra):
        for rec in self:
            if rec.state != expected:
                raise UserError(_('Cette transition est impossible depuis l’état actuel.'))
        return super(CandleFormulation, self).write({'state': target, **extra})

    def action_start(self):
        return self._transition('draft', 'testing')

    def action_validate(self):
        self._manager_only()
        for rec in self:
            if not rec.eligible:
                raise UserError(_('Qualification refusée : au moins deux essais terminés, aucun essai ouvert, moyenne au seuil et minimum 60/100.'))
        return self._transition('testing', 'validated', validated_by=self.env.uid, validated_on=fields.Datetime.now())

    def action_reject(self):
        self._manager_only()
        return self._transition('testing', 'rejected')

    def action_new_production(self):
        self.ensure_one()
        self._manager_only()
        if self.state != 'validated':
            raise UserError(_('Une formulation non validée ne peut pas être lancée en fabrication.'))
        bom = self.env['mrp.bom']._bom_find(self.product_id, company_id=self.company_id.id, bom_type='normal').get(self.product_id)
        if not bom:
            raise UserError(_('Créez une nomenclature de fabrication pour cet article dans Odoo.'))
        return {
            'type': 'ir.actions.act_window', 'name': _('Préparer un ordre de fabrication'),
            'res_model': 'mrp.production', 'view_mode': 'form', 'target': 'current',
            'context': {'default_candle_formulation_id': self.id, 'default_product_id': self.product_id.id,
                        'default_company_id': self.company_id.id, 'default_bom_id': bom.id,
                        'default_product_qty': 1.0, 'default_origin': self.name},
        }
