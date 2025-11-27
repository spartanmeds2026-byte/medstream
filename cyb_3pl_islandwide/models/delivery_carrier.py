import logging
import requests
from odoo import models, fields
from odoo.exceptions import ValidationError
from odoo.http import request
from odoo.tools.safe_eval import json

_logger = logging.getLogger(__name__)


class DeliveryCarrier(models.Model):
    _inherit = 'delivery.carrier'

    delivery_type = fields.Selection(selection_add=[("islandwide_provider", "Islandwide")],
                                     ondelete={'islandwide_provider': 'set default'})

    def islandwide_provider_rate_shipment(self, order):
        """
           This method is used for get rate of shipment
           param : order : sale.order
           return: 'success': False : 'error message' : True
           return: 'success': True : 'error_message': False
        """
        try:
            return {'success': True, 'price': 0.0, 'error_message': False, 'warning_message': False}
        except Exception as e:
            return {'success': False, 'price': 0.0,
                    'error_message': e, 'warning_message': True}

    def islandwide_provider_send_shipping(self, picking):
        order = picking.sale_id

        url = 'https://preidi-tst.outsystemsenterprise.com/IslandwideWS/rest/Integration/WimNewOrder'
        headers = {'Content-Type': 'application/json'}
        payload = picking.get_payload_islandwide_wimneworder_creation(picking)

        try:
            _logger.warning("Sending Order creation for SO %s to Islandwide", order.name)
            _logger.warning("Order creation payload: %s", payload)

            response = requests.post(url, headers=headers, json=payload)

            if response.status_code != 200:
                _logger.error("Islandwide Order creation error [%s]: %s", response.status_code, response.text)
                raise ValidationError(f"Order creation failed: {response.status_code} - {response.text}")
            response_data = response.json()
            picking.message_post(
                body="Islandwide shipment created successfully. %s" % response.text)
            _logger.warning("Islandwide Order created for order %s: %s", order.name, response.text)

            if response_data:
                picking.islandwide_order_id = response_data['Data'][0]['OrderId']
                response_data = {'exact_price': False, 'tracking_number': False}
                response_data = [response_data]
                return response_data
            else:
                raise ValidationError(response_data)

        except requests.RequestException as e:
            _logger.exception("Order creation request failed for order %s", order.name)
            raise ValidationError(f"Failed to connect to Islandwide API: {str(e)}")
