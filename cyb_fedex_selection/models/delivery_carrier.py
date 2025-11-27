# -*- coding: utf-8 -*-

from odoo import models, fields, api


class ProviderFedex(models.Model):
    _inherit = 'delivery.carrier'

    fedex_rest_service_type = fields.Selection(selection_add=[('INTERNATIONAL_PRIORITY', 'International Priority')])

