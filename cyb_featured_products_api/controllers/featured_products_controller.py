# -*- coding: utf-8 -*-

import json
import logging

from odoo import http
from odoo.http import request, Response

_logger = logging.getLogger(__name__)


class FeaturedProducts(http.Controller):

    @http.route('/featured/products', auth='public', methods=['GET', 'POST'], csrf=False, type='http')
    def return_featured_products(self):
        try:
            body = json.loads(request.httprequest.data)
            company_name = body.get('company_name')

            domain = [('featured_on_website', '=', True)]

            if company_name:
                company = request.env['res.company'].sudo().search([('name', '=', company_name)], limit=1)
                if not company:
                    return Response(
                        json.dumps({
                            "success": False,
                            "status": 400,
                            "message": f"Company '{company_name}' not found."
                        }),
                        content_type='application/json',
                        status=400
                    )
                domain.append(('company_id', '=', company.id))

            products = request.env['product.template'].sudo().search_read(domain)
            response = {
                "success": True,
                "status": 200,
                "products": products
            }
            if not products:
                response = {
                    "success": True,
                    "status": 201,
                    "products": products,
                    "message": f"No Product found of related company '{company_name}'."
                }
            return Response(
                json.dumps(response, default=str),
                content_type='application/json',
                status=200
            )

        except Exception as e:
            _logger.exception("Error occurred while fetching featured products")
            error_response = {
                "success": False,
                "status": 500,
                "message": "An error occurred while fetching featured products.",
                "details": str(e)
            }
            return Response(
                json.dumps(error_response, default=str),
                content_type='application/json',
                status=500
            )
