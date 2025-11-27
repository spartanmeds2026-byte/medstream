# -*- coding: utf-8 -*-

import json
import time

import requests

from odoo import models, fields
from odoo.http import request


class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    islandwide_customer_no = fields.Char(string="Islandwide Customer Number",
                                         config_parameter="cyb_3pl_islandwide.islandwide_customer_no", copy=False)
