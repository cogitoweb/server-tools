# -*- coding: utf-8 -*-
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl.html).

from odoo.tests.common import TransactionCase


class TestFetchExportModels(TransactionCase):

    def setUp(self):
        super(TestFetchExportModels, self).setUp()
        self.group = self.env['res.groups'].create({'name': 'Export test group'})
        self.user = self.env['res.users'].create({
            'name': 'Export tester',
            'login': 'export_tester',
            'groups_id': [(6, 0, [self.env.ref('base.group_user').id, self.group.id])],
        })
        self.Users = self.env['res.users'].sudo(self.user)
        exportable = set(self.reference())
        self.model = self.env['ir.model'].search(
            [('model', 'not in', list(exportable)), ('transient', '=', False)], limit=1)
        self.assertTrue(self.model)

    def reference(self):
        """ The computation before the cache, as the user. """
        accesses = self.env['ir.model.access'].sudo(self.user).search([
            ('perm_export', '=', True),
            '|',
            ('group_id', 'in', self.user.groups_id.ids),
            ('group_id', '=', False),
        ])
        return sorted(set(a.model_id.model for a in accesses))

    def fetch(self):
        self.Users.invalidate_cache()
        return self.Users.fetch_export_models()

    def test_same_result_as_before(self):
        self.assertEqual(sorted(self.fetch()), self.reference())

    def test_second_call_runs_no_query(self):
        self.fetch()
        self.Users.invalidate_cache()
        self.user.groups_id.ids    # groups in the cache, as in a request
        before = self.cr.sql_log_count
        self.Users.fetch_export_models()
        self.assertEqual(self.cr.sql_log_count, before)

    def test_access_changes_are_seen(self):
        self.assertNotIn(self.model.model, self.fetch())
        access = self.env['ir.model.access'].create({
            'name': 'export test', 'model_id': self.model.id, 'group_id': self.group.id,
            'perm_read': True, 'perm_export': True,
        })
        self.assertIn(self.model.model, self.fetch())
        access.perm_export = False
        self.assertNotIn(self.model.model, self.fetch())
        access.perm_export = True
        self.assertIn(self.model.model, self.fetch())
        access.unlink()
        self.assertNotIn(self.model.model, self.fetch())

    def test_group_changes_are_seen(self):
        self.env['ir.model.access'].create({
            'name': 'export test', 'model_id': self.model.id, 'group_id': self.group.id,
            'perm_read': True, 'perm_export': True,
        })
        self.assertIn(self.model.model, self.fetch())
        self.user.write({'groups_id': [(3, self.group.id)]})
        self.assertNotIn(self.model.model, self.fetch())
        self.assertEqual(sorted(self.fetch()), self.reference())

    def test_result_is_a_fresh_list(self):
        first = self.fetch()
        first.append('not.a.model')
        self.assertNotIn('not.a.model', self.fetch())
