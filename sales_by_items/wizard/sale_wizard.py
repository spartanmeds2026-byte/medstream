from odoo import models, fields, api
from odoo.models import TransientModel


class SaleProductShow(models.TransientModel):

    _name = "product.show.wizard"
    _description = "product show wizard"

    product_ids =fields.Many2many("product.product",string="Select Product")

    def action_print_report(self):
        return self.env.ref('sales_by_items.custom_Sale_report').report_action(self.product_ids)