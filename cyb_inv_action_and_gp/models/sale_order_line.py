# -*- coding: utf-8 -*-

from odoo import models, fields, api


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    gross_profit = fields.Float(string="Gross Profit", compute="compute_gross_profit")
    total_gp = fields.Float(string="Total GP", compute="compute_gross_profit")

    @api.depends('price_unit', 'product_uom_qty')
    def compute_gross_profit(self):
        for line in self:
            gross_profit = line.price_unit - line.x_studio_published_cost
            line.gross_profit = gross_profit
            line.total_gp = line.gross_profit * line.product_uom_qty
