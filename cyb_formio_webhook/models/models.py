# -*- coding: utf-8 -*-

from odoo import models, fields

class ResPartner(models.Model):
    _inherit = 'res.partner'

    credit_app_file = fields.Binary(string="Credit Application")
    credit_app_filename = fields.Char(string="Filename")
