from datetime import date
from odoo import api, fields, models

class ResPartner(models.Model):
    _inherit = 'res.partner'

    pharma_customer = fields.Boolean(string='Pharma Customer')

class ProductCategory(models.Model):
    _inherit = 'product.category'

    is_pharma_category = fields.Boolean(string='Pharma Customer Category')

class SaleOrder(models.Model):
    _inherit = 'sale.order'

    is_pharma_customer = fields.Boolean(related='partner_id.pharma_customer')







