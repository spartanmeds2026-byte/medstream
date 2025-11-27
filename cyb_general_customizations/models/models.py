# -*- coding: utf-8 -*-
import json

from markupsafe import Markup

from odoo import models, fields, api, _
from odoo.exceptions import UserError


class ProductProduct(models.Model):
    _inherit = 'product.template'

    available_qty = fields.Float(string='Available', compute='_compute_quantities')

    def _compute_quantities(self):
        super()._compute_quantities()
        res = self._compute_quantities_dict()
        for template in self:
            template.available_qty = res[template.id]['qty_available'] - res[template.id]['outgoing_qty']



class DeliveryCarrier(models.Model):
    _inherit = "delivery.carrier"

    is_trackable = fields.Boolean('Trackable', default=False)


class AccountMove(models.Model):
    _inherit = "account.move"

    # x_studio_tracking_ = fields.Char('Tracking')
    carrier_tracking_url = fields.Char('Carrier Tracking Url')


    def action_get_tracking_details(self):
        moves = self.search([('company_id.id', '=', self.env.company.id),('move_type', '=', 	'out_invoice')])
        for move in moves:
            pickings = False
            picking_ids = move.invoice_line_ids.mapped("sale_line_ids.move_ids.picking_id")
            if picking_ids:
                pickings = picking_ids.filtered(lambda x: x.state != 'cancel' and x.carrier_id.is_trackable == True)
            if pickings:
                move.x_studio_tracking_ = pickings[-1].carrier_tracking_ref
                move.carrier_tracking_url = pickings[-1].carrier_tracking_url
            else:
                move.x_studio_tracking_ = False
                move.carrier_tracking_url = False


    def action_update_trackings_on_invoice(self):
        moves = self.filtered(lambda x: x.status_in_payment in ['not_paid','partial'] and x.company_id.id == self.env.company.id and x.move_type == 'out_invoice')
        for move in moves:
            pickings = False
            picking_ids = move.invoice_line_ids.mapped("sale_line_ids.move_ids.picking_id")
            if picking_ids:
                pickings = picking_ids.filtered(lambda x: x.state != 'cancel' and x.carrier_id.is_trackable == True)
            if pickings:
                move.x_studio_tracking_ = pickings[-1].carrier_tracking_ref
                move.carrier_tracking_url = pickings[-1].carrier_tracking_url
            else:
                move.x_studio_tracking_ = False
                move.carrier_tracking_url = False



    def open_website_url(self):
        self.ensure_one()
        if not self.carrier_tracking_url:
            raise UserError(_("Your delivery method has no redirect on courier provider's website to track this order."))

        carrier_trackers = []
        try:
            carrier_trackers = json.loads(self.carrier_tracking_url)
        except ValueError:
            carrier_trackers = self.carrier_tracking_url
        else:
            msg = _("Tracking links for shipment:") + Markup("<br/>")
            for tracker in carrier_trackers:
                msg += Markup('<a href="%s">%s</a><br/>') % (tracker[1], tracker[0])
            self.message_post(body=msg)
            return self.env["ir.actions.actions"]._for_xml_id("stock_delivery.act_delivery_trackers_url")

        client_action = {
            'type': 'ir.actions.act_url',
            'name': "Shipment Tracking Page",
            'target': 'new',
            'url': self.carrier_tracking_url,
        }
        return client_action

