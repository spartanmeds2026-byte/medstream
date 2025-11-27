# -*- coding: utf-8 -*-

from odoo import models, fields

class ProductTemplate(models.Model):
    _inherit = 'product.template'

    featured_on_website = fields.Boolean(string="Featured on Website", default=False, copy=False)
