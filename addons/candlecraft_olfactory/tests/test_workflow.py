from odoo.tests import TransactionCase, tagged
from odoo.exceptions import UserError, ValidationError, AccessError


@tagged('post_install', '-at_install')
class TestCandleCraft(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.F = cls.env['candle.formulation']
        cls.T = cls.env['candle.trial']
        cls.product = cls.env['product.product'].create({'name': 'Bougie test', 'type': 'consu'})
        cls.formula = cls.F.create({'title': 'Vanille A', 'product_id': cls.product.id,
                                    'fragrance': 'Vanille', 'total_mass': 200, 'fragrance_pct': 8})
        cls.user = cls.env['res.users'].with_context(no_reset_password=True).create({
            'name': 'Technicien de test', 'login': 'candle-test-technician',
            'groups_id': [(6, 0, [cls.env.ref('candlecraft_olfactory.group_candle_user').id])],
        })

    def _measure(self, intensity=8, persistence=8, uniformity=9, done=True):
        trial = self.T.create({'formulation_id': self.formula.id, 'room_volume': 30,
                               'duration': 60, 'intensity': intensity, 'persistence': persistence,
                               'uniformity': uniformity})
        if done:
            trial.action_done()
        return trial

    def test_mass_and_score(self):
        self.assertAlmostEqual(self.formula.fragrance_mass, 16)
        self.assertAlmostEqual(self.formula.wax_mass, 184)
        self.formula.action_start()
        trial = self._measure()
        self.assertAlmostEqual(trial.score, 83)
        self.assertEqual(self.formula.completed_count, 1)
        self.assertFalse(self.formula.eligible)

    def test_validation_and_lock(self):
        self.formula.action_start()
        self._measure()
        with self.assertRaises(UserError):
            self.formula.action_validate()
        self._measure(8, 7, 8)
        self.assertTrue(self.formula.eligible)
        with self.assertRaises(AccessError):
            self.formula.with_user(self.user).action_validate()
        self.formula.action_validate()
        self.assertEqual(self.formula.state, 'validated')
        with self.assertRaises(UserError):
            self.formula.write({'fragrance_pct': 10})
        with self.assertRaises(UserError):
            self.formula.trial_ids[0].write({'intensity': 5})

    def test_invalid_parameters(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.formula.fragrance_pct = 30
        with self.assertRaises(UserError):
            self.formula.write({'state': 'validated'})
        self.formula.action_start()
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._measure(intensity=11)
        with self.assertRaises(UserError):
            self.formula.action_new_production()

    def test_low_score_and_pending(self):
        self.formula.action_start()
        self._measure(10, 10, 10)
        self._measure(5, 5, 5)
        self.assertFalse(self.formula.eligible)
        with self.assertRaises(UserError):
            self.formula.action_validate()
        pending = self._measure(done=False)
        self.assertEqual(pending.state, 'draft')
        self.assertFalse(self.formula.eligible)

    def test_production_integration_and_report(self):
        self.formula.action_start()
        self._measure()
        self._measure(8, 7, 8)
        self.formula.action_validate()
        bom = self.env['mrp.bom'].create({
            'product_tmpl_id': self.product.product_tmpl_id.id, 'product_qty': 1,
            'type': 'normal',
        })
        action = self.formula.action_new_production()
        self.assertEqual(action['res_model'], 'mrp.production')
        self.assertEqual(action['context']['default_bom_id'], bom.id)
        self.assertEqual(action['context']['default_candle_formulation_id'], self.formula.id)
        production = self.env['mrp.production'].create({
            'product_id': self.product.id, 'product_qty': 1, 'product_uom_id': self.product.uom_id.id,
            'bom_id': bom.id, 'candle_formulation_id': self.formula.id,
        })
        self.assertEqual(production.candle_formulation_id, self.formula)
        html, _ = self.env['ir.actions.report']._render_qweb_html(
            'candlecraft_olfactory.action_report_formulation', [self.formula.id])
        self.assertIn(b'Vanille A', html)
