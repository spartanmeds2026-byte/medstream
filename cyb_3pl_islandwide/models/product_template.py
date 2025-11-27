# -*- coding: utf-8 -*-
import json
import logging

import requests

from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)


class ProductTemplate(models.Model):
    _inherit = "product.template"

    cust_prod_id = fields.Char(string='Islandwide Customer Product ID')

    @api.constrains('cust_prod_id')
    def _check_unique_cust_prod_id(self):
        for prod in self:
            if prod.cust_prod_id:
                existing = self.search([('cust_prod_id', '=', prod.cust_prod_id), ('id', '!=', prod.id)], limit=1)
                if existing:
                    raise ValidationError(
                        _("Customer Product ID '%s' must be unique. Another product with this ID already exists.") % prod.cust_prod_id
                    )

    def create_product_on_islandwide(self):
        config = request.env['ir.config_parameter'].sudo()
        islandwide_customer_no = config.get_param('cyb_3pl_islandwide.islandwide_customer_no')
        if not islandwide_customer_no:
            raise ValidationError(_("Please set Customer No. in the configurations which is provided by IslandWide."))
        headers = {'Content-Type': 'application/json'}
        payload = []
        for product in self:
            payload.append({
                "CustomerNumber": islandwide_customer_no,
                "CustprodId": str(product.id),
                "Description1": product.name,
                "Unit": product.uom_id.name or "Each",
                "Price": product.list_price or 0.0,
            })
        url = "https://preidi-tst.outsystemsenterprise.com/IslandwideWS/rest/Integration/WimCreateUpdateProductsList"
        _logger.info("Creating product on islandwide: %s", payload)
        json_res = json.dumps(payload)
        response = requests.post(url, headers=headers, json=payload)
        if response.status_code != 200:
            _logger.error("Failed to create product on islandwide: %s", response.text)
            raise ValidationError(f"Islandwide product creation failed: {response.text}")

        data = response.json()
        if data.get('Message') == 'No access' and data.get('Status') == 'Error':
            raise ValidationError(_(f"{data.get('Message')}"))
        try:
            self.cust_prod_id = data['Data'][0]['CustprodId']
        except Exception as e:
            _logger.info("Islandwide response for product(s): %s", e)
        _logger.info("Islandwide response for product(s): %s", data)

        return data['Data'][0]['CustprodId']

