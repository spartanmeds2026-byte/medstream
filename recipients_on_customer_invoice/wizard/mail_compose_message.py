# -*- coding: utf-8 -*-
# Part of BrowseInfo. See LICENSE file for full copyright and licensing details.

from odoo import _, api, fields, models, tools, Command
from odoo.exceptions import UserError

class AccountMove(models.AbstractModel):
    _inherit = "account.move.send"

    def _get_default_mail_partner_ids(self, move, mail_template, mail_lang):
        result = super(AccountMove, self)._get_default_mail_partner_ids(move, mail_template, mail_lang)
        partner_list =[]
        active_id = self._context.get('active_id')
        if result:
            account_move = self.env['account.move'].browse(active_id)
            partners = self.env['res.partner'].search([('parent_id','=',account_move.partner_id.id)])
            if account_move.partner_id.company_type == 'company':
                for partner in partners:
                    partner_list.append(partner.id)
                result = result + self.env['res.partner'].browse(partner_list)
        return result
