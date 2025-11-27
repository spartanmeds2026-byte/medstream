from odoo import models, fields


class PackageDetails(models.Model):
    _inherit = 'stock.package.type'

    package_carrier_type = fields.Selection(selection_add=[("islandwide_provider", "Islandwide")],
                                            ondelete={'islandwide_provider': 'set default'})
