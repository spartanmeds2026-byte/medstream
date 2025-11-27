# -*- coding: utf-8 -*-
# from odoo import http


# class SalesByItems(http.Controller):
#     @http.route('/sales_by_items/sales_by_items', auth='public')
#     def index(self, **kw):
#         return "Hello, world"

#     @http.route('/sales_by_items/sales_by_items/objects', auth='public')
#     def list(self, **kw):
#         return http.request.render('sales_by_items.listing', {
#             'root': '/sales_by_items/sales_by_items',
#             'objects': http.request.env['sales_by_items.sales_by_items'].search([]),
#         })

#     @http.route('/sales_by_items/sales_by_items/objects/<model("sales_by_items.sales_by_items"):obj>', auth='public')
#     def object(self, obj, **kw):
#         return http.request.render('sales_by_items.object', {
#             'object': obj
#         })

