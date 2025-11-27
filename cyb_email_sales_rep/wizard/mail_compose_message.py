# -*- coding: utf-8 -*-

from odoo import models


class AccountMove(models.AbstractModel):
    _inherit = "account.move.send"

    def _get_default_mail_partner_ids(self, move, mail_template, mail_lang):
        result = super(AccountMove, self)._get_default_mail_partner_ids(move, mail_template, mail_lang)
        partner_list =[]
        active_id = self._context.get('active_id')
        if result:
            account_move = self.env['account.move'].browse(active_id)
            sales_rep = account_move.partner_id.x_studio_sales_team
            sales_rep_partner_email = sales_rep.x_studio_partner_email
            if sales_rep and sales_rep_partner_email and account_move.partner_id.company_type == 'company':
                rep_partner = self.env['res.partner'].search([('email','=',sales_rep_partner_email)], limit=1)
                if rep_partner:
                    result = result + rep_partner
                else:
                    sales_rep_partner_vals = {
                        'company_type': 'company',
                        'name': sales_rep.x_name or '',
                        'phone': sales_rep.x_studio_partner_phone or '',
                        'email': sales_rep.x_studio_partner_email or '',
                    }
                    sales_rep_partner = self.env['res.partner'].sudo().create(sales_rep_partner_vals)
                    result = result + sales_rep_partner
        return result
