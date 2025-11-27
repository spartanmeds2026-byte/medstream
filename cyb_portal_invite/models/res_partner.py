# -*- coding: utf-8 -*-

from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
from odoo.tools import email_normalize


class ResPartner(models.Model):
    _inherit = 'res.partner'

    disable_portal_access = fields.Boolean(string="Portal Access",
                                           compute="_compute_disable_portal_access",
                                           inverse="_inverse_disable_portal_access",
                                           store=True)

    @api.depends('user_ids.groups_id')
    def _compute_disable_portal_access(self):
        portal_group = self.env.ref('base.group_portal')
        for partner in self:
            has_access = any(user for user in partner.user_ids if portal_group in user.groups_id)
            partner.disable_portal_access = has_access

    def _inverse_disable_portal_access(self):
        portal_group = self.env.ref('base.group_portal')
        public_group = self.env.ref('base.group_public')
        for partner in self:
            user = self.with_context(active_test=False).user_ids
            if user:
                user_sudo = user[-1].sudo()
                if not user_sudo:
                    raise UserError(_("No user is linked to this partner."))

                if partner.disable_portal_access:
                    user_sudo.write({
                        'active': True,
                        'groups_id': [(4, portal_group.id), (3, public_group.id)]
                    })
                else:
                    user_sudo.write({
                        'groups_id': [(3, portal_group.id), (4, public_group.id)],
                        'active': False
                    })
            else:
                partner.disable_portal_access = False

    def action_grant_portal_access_and_invite(self):
        self.ensure_one()
        if not self.email:
            raise ValidationError ('Please Update Email')

        if not self.disable_portal_access:

            is_portal, is_internal = self._check_is_portal_or_internal_user()

            if is_portal and is_internal:
                raise UserError(_('The partner "%s" already has the portal access.', self.name))

            group_portal = self.env.ref('base.group_portal')
            group_public = self.env.ref('base.group_public')

            self._update_partner_email()
            user_sudo = self.user_id.sudo()

            if not user_sudo:
                company = self.company_id or self.env.company
                user_sudo = self.sudo().with_company(company.id)._create_user()
                self.disable_portal_access = True

            if not user_sudo.active or not is_portal:
                user_sudo.write({'active': True, 'groups_id': [(4, group_portal.id), (3, group_public.id)]})
                user_sudo.partner_id.signup_prepare()

        template = self.env.ref('cyb_portal_invite.mail_template_portal_welcome_letter')
        if not template:
            return

        credit_limit = self.parent_id and self.parent_id.credit_limit or 0
        payment_terms = self.parent_id and self.parent_id.property_payment_term_id.name or "Not Set"

        template_ctx = {
            'default_model': 'res.partner',
            'default_res_ids': self.ids,
            'default_template_id': template.id,
            'force_email': True,
            'credit_limit': credit_limit,
            'payment_terms': payment_terms
        }

        return {
            'type': 'ir.actions.act_window',
            'res_model': 'mail.compose.message',
            'view_mode': 'form',
            'view_id': False,
            'target': 'new',
            'context': template_ctx,
        }

    def _check_is_portal_or_internal_user(self):
        is_internal = False
        is_portal = False
        for partner in self:
            user = partner.user_id

            if user and user._is_internal():
                is_internal = True
                is_portal = False
            elif user and user._is_portal():
                is_internal = False
                is_portal = True
            else:
                is_internal = False
                is_portal = False

        return is_portal, is_internal

    def _update_partner_email(self):
        """Update partner email on portal action, if a new one was introduced and is valid."""
        email_normalized = email_normalize(self.email)
        if email_normalize(self.email) != email_normalized:
            self.write({'email': email_normalized})

    def _create_user(self):
        """ create a new user for wizard_user.partner_id
            :returns record of res.users

        """
        user = self.env['res.users'].sudo().with_context(active_test=False).search([('login','=',email_normalize(self.email))])
        if user:
            return user[-1]

        return self.env['res.users'].with_context(no_reset_password=True)._create_user_from_template({
            'email': email_normalize(self.email),
            'login': email_normalize(self.email),
            'partner_id': self.id,
            'company_id': self.env.company.id,
            'company_ids': [(6, 0, self.env.company.ids)],
        })
