# -*- coding: utf-8 -*-

import json
import time

import requests

from odoo import models, fields
from odoo.http import request


class ResCompany(models.Model):
    _inherit = 'res.company'

    use_islandwide_shipping = fields.Boolean(string="Are You Use Islandwide Shipping?", default=False, copy=False,
                                             help="If use Islandwide shipping than value set TRUE.")
    islandwide_secret = fields.Char(string="Islandwide Secret", copy=False)
