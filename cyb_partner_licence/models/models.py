from datetime import timedelta

from dateutil.utils import today

from odoo import api, fields, models
from odoo.exceptions import UserError


class ResPartner(models.Model):
    _inherit = 'res.partner'

    partner_license_ids = fields.One2many('res.partner.license', 'partner_id', string='Licenses')

    license_expiry_warning = fields.Char(
        string="License Expiry Warning",
        compute="_compute_license_expiry_warning",
        store=False
    )

    @api.onchange('partner_license_ids', 'partner_license_ids.expiration_date', 'partner_license_ids.file')
    def _onchange_issue_fields(self):
        today = fields.Date.today()
        for rec in self:
            for license in rec.partner_license_ids:
                issues = []

                if not license.expiration_date:
                    issues.append("Missing expiration date")
                elif license.expiration_date < today:
                    issues.append(f"Expired on {license.expiration_date.strftime('%d %B %Y')}")

                if not license.file:
                    issues.append("Missing license document")

                license.issue = ", ".join(issues) if issues else False

    @api.depends('partner_license_ids', 'partner_license_ids.expiration_date')
    def _compute_license_expiry_warning(self):
        today = fields.Date.today()
        deadline = today + timedelta(days=30)

        for partner in self:
            warnings = []
            block_required = False
            unblock_required = False

            for license in partner.partner_license_ids:
                exp_date = license.expiration_date
                if exp_date:
                    # License is valid (not expired), maybe nearing expiry
                    if today <= exp_date:
                        # Unblock if previously blocked
                        unblock_required = True

                        # Warn if expiring soon
                        if today <= exp_date <= deadline:
                            warnings.append(
                                f"'{license.license_id.name}' is expiring on {exp_date.strftime('%d %B %Y')}"
                            )

                    # License expired but within grace period (30 days)
                    elif exp_date <= today <= exp_date + timedelta(days=30):
                        warnings.append(
                            f"'{license.license_id.name}' expired on {exp_date.strftime('%d %B %Y')}. Please apply for renewal"
                        )

                    # License expired more than 30 days ago → Block
                    elif today > exp_date + timedelta(days=30):
                        block_required = True
                        warnings.append(
                            f"'{license.license_id.name}' expired on {exp_date.strftime('%d %B %Y')}. User is blocked"
                        )

            # Update blocking status based on evaluation
            if block_required:
                partner.sale_warn = 'block'
                partner.sale_warn_msg = "This customer is blocked due to one or more licenses having expired over 30 days ago."
            elif unblock_required and partner.sale_warn == 'block':
                partner.sale_warn = 'no-message'
                partner.sale_warn_msg = False

            # Final warning message
            if warnings:
                partner.license_expiry_warning = (
                        "Customer License Issue - " + ", ".join(warnings) + "."
                )
            else:
                partner.license_expiry_warning = False


    @api.onchange('country_id')
    def _onchange_country(self):
        for rec in self:
            if rec.country_id:
                license_configs = self.env['license.config'].search([('country_ids', '=', rec.country_id.id)])
                existing_license_ids = rec.partner_license_ids.mapped('license_id').ids
                new_lines = []
                for config in license_configs:
                    if config.id not in existing_license_ids:
                        new_lines.append((0, 0, {'license_id': config.id}))
                rec.partner_license_ids = new_lines
            else:
                rec.partner_license_ids = [(5, 0, 0)]

class ResPartnerLicense(models.Model):
    _name = 'res.partner.license'
    _description = 'Partner License'

    partner_id = fields.Many2one('res.partner', string='Partner')
    partner_country_id = fields.Many2one(related='partner_id.country_id', store=False,)
    license_id = fields.Many2one('license.config', string="License", domain="[('country_ids', 'in', partner_country_id)]")
    file = fields.Binary("License Document")
    expiration_date = fields.Date("Expiration Date")
    is_approved = fields.Boolean("Approved", readonly=True)
    issue = fields.Char(string="Issue")

    def action_approve_license(self):
        self.is_approved = True

    def action_unapprove_license(self):
        self.is_approved = False

    @api.model
    def send_email_expiration_date(self):
        today = fields.Date.today() + timedelta(days=30)
        expired_licenses = self.search([('expiration_date', '=', today)])
        template = self.env.ref('cyb_partner_licence.email_template_expired_license', raise_if_not_found=False)
        activity_type = self.env.ref('mail.mail_activity_data_todo', raise_if_not_found=False)
        admin = self.env.ref('base.user_admin')

        for license in expired_licenses:
            partner = license.partner_id
            sales_rep = partner.user_id
            # Sending the Mail to Admin Through Internal Communication
            # if sales_rep and sales_rep.partner_id:
            #     partner.message_post(
            #         body=f"License {license.license_id.display_name} for Pharma customer **{partner.display_name}** is expiring on **{license.expiration_date}**.",
            #         subject="License Expiry Reminder",
            #         message_type='notification',
            #         partner_ids=[sales_rep.partner_id.id],
            #     )

            # Sending the Mail to Partner
            if template and license.partner_id.email:
                template.send_mail(license.id, force_send=True)

            # Assigned the Activity to Partner
            if sales_rep or admin and activity_type :
                partner.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary='License Expired – Follow Up',
                    note=f"The license {license.license_id.display_name} for {partner.name} expired on {license.expiration_date}. Please follow up for renewal.",
                    user_id=sales_rep.id or admin.id,
                        date_deadline=today,
                )
        return True

    def block_customer(self):
        today = fields.Date.today()
        expired_limit = today - timedelta(days=30)
        expired_licenses = self.search([('expiration_date', '=', expired_limit)])

        for license in expired_licenses:
            partner = license.partner_id

            if partner.sale_warn:
                partner.sale_warn = 'block'
                partner.sale_warn_msg = "This customer is blocked due to one or more licenses having expired over 30 days ago."
                license.is_approved = False


class LicenseConfig(models.Model):
    _name = 'license.config'
    _description = 'License'

    name = fields.Char("License Name")
    country_ids = fields.Many2many('res.country')

class SaleOrder(models.Model):
    _inherit = "sale.order"

    license_expiry_warning = fields.Char(string="License Expiry Warning", compute="_compute_license_expiry_warning",
        store=False,
        readonly=True)

    def action_confirm(self):
        today = fields.Date.today()
        for order in self:
            partner = order.partner_id
            for license in partner.partner_license_ids:
                if license.expiration_date and license.expiration_date < today:
                    if partner.sale_warn == "block":
                        raise UserError(
                            f"Cannot confirm Sale Order!\n"
                            f"Customer '{partner.name}' has an expired license: "
                            f"{license.license_id.name} (expired on {license.expiration_date.strftime('%d %B %Y')}).\n\n"
                            f"Please request updated documents before proceeding."
                        )
        return super(SaleOrder, self).action_confirm()

    @api.depends('partner_id', 'partner_id.license_expiry_warning')
    def _compute_license_expiry_warning(self):
        for order in self:
            if order.partner_id:
                order.license_expiry_warning = order.partner_id.license_expiry_warning
            else:
                order.license_expiry_warning = False








