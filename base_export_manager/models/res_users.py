# -*- coding: utf-8 -*-
# Copyright 2016 - Ursa Information Systems <http://ursainfosystems.com>
# License AGPL-3.0 or later (http://www.gnu.org/licenses/agpl)


from odoo import api, models, tools


class ResUsers(models.Model):
    _inherit = 'res.users'

    @api.model
    def fetch_export_models(self):
        return list(self._fetch_export_models())

    # The result depends only on the user's groups, and the web client asks
    # for it on every list view. Changing an ir.model.access or the groups of
    # a user clears the registry cache, so the cached value stays exact.
    @tools.ormcache('frozenset(self.env.user.groups_id.ids)')
    def _fetch_export_models(self):
        accessobj = self.env['ir.model.access']
        accessobj_ids = accessobj.search([
            ('perm_export', '=', True),
            '|',
            ('group_id', 'in', self.env.user.groups_id.ids),
            ('group_id', '=', False)
        ])
        return tuple(set(accessobj_ids.mapped('model_id.model')))
