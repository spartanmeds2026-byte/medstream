from odoo import models, fields, api
from odoo.exceptions import UserError


class PharmaLicenseWizard(models.TransientModel):
    _name = 'pharma.license.wizard'
    _description = 'Pharma License Report Wizard'

    note = fields.Text(string="Note", default="Click 'Generate' to download the Pharma Customer License Report.")

    def action_generate_report(self):
        partners = self.env['res.partner'].search([('pharma_customer', '=', True)])
        if not partners:
            raise UserError("No pharma partners found to generate the report.")
        return {
            'type': 'ir.actions.report',
            'report_name': 'cyb_licence_report.report_pharma_license_template',
            'report_type': 'qweb-pdf',
            'res_model': 'res.partner',
            'context': {'active_ids': partners.ids},
        }


