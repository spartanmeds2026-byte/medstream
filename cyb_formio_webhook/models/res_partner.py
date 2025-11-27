# -*- coding: utf-8 -*-

from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    credit_app_file = fields.Binary(string="Credit Application")
    credit_app_filename = fields.Char(string="Filename")

    owner_manager_ids = fields.One2many('owner.manager.detail', 'partner_id', string='Owner/Manager')

    attachment_ids = fields.Many2many(
        'ir.attachment',
        'res_partner_resale_cert_attachment_rel',
        'partner_id',
        'attachment_id',
        string='Attachments/Documents'
    )



class OwnerManagerDetails(models.Model):
    _name = "owner.manager.detail"
    _description = "Company's Owner/Manager Detail"

    partner_id = fields.Many2one('res.partner')
    name = fields.Char(string="Name")
    phone = fields.Char(string="Phone")
    mobile = fields.Char(string="Mobile")
    email = fields.Char(string="Email")
    type = fields.Char(string="Type")