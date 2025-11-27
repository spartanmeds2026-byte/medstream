# -*- coding: utf-8 -*-

import json
import logging

from odoo import models, fields, _
from odoo.exceptions import ValidationError
from odoo.http import request

_logger = logging.getLogger(__name__)


class StockPicking(models.Model):
    _inherit = 'stock.picking'

    islandwide_order_id = fields.Char(string='IslandWide Order ID', copy=False)

    def get_payload_islandwide_wimneworder_creation(self, picking):
        for picking in self:
            config = request.env['ir.config_parameter'].sudo()
            islandwide_customer_no = config.get_param('cyb_3pl_islandwide.islandwide_customer_no')
            if not islandwide_customer_no:
                raise ValidationError(
                    _("Please set Customer No. in the configurations which is provided by IslandWide."))
            payload = []
            partner = picking.partner_id
            if not any([partner.street, partner.street2]) or not all(
                    [partner.country_id, partner.city, partner.zip, partner.mobile, partner.email]):
                raise ValidationError("Partner's address must be complete including mobile and email!")
            if not picking.scheduled_date:
                raise ValidationError('Delivery Date is required for creating shipment to Islandwide!')
            for move_line in picking.move_line_ids:
                product = move_line.product_id
                cust_prod_id = product.cust_prod_id
                if not product.cust_prod_id:
                    cust_prod_id = product.product_tmpl_id.create_product_on_islandwide()
                payload.append({
                    "CustomerNumber": islandwide_customer_no,
                    "TransactionType": "OU",
                    "OrderDate": picking.scheduled_date.strftime('%Y-%m-%d'),
                    "OrderNumber": move_line.reference,
                    "ConsigneeName": picking.partner_id.name,
                    "ConsigneeAddress1": picking.partner_id.street,
                    "ConsigneeAddress2": picking.partner_id.street2,
                    "ConsigneeCity": picking.partner_id.city,
                    "ConsigneeState": picking.partner_id.state_id.name,
                    "ConsigneeZipCode": picking.partner_id.zip,
                    "ConsigneeMobilePhone": picking.partner_id.mobile,
                    "ConsigneePhoneNumber": picking.partner_id.phone,
                    "ConsigneeEmail": picking.partner_id.email,
                    "CustProdId": cust_prod_id,
                    "OrderQuantity": move_line.qty_done,
                    "HasCOD": False
                })

            _logger.info("Generated Islandwide Payload:\n%s", json.dumps(payload, indent=2))
            return payload