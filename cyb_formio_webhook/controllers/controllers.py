# -*- coding: utf-8 -*-

import base64
import json
import logging

from odoo import http
from odoo.http import request
import mimetypes
import re

_logger = logging.getLogger(__name__)


class FormIoWebhook(http.Controller):

    @http.route('/contact/webhook', type='json', auth='public', methods=['POST'], csrf=False)
    def form_io_webhook(self):
        try:
            data = json.loads(request.httprequest.data)

            name = data['name']
            email = data['email']
            phone = data['phone']
            address = data['address']
            company_name = data['company_name']
            pdf_base64 = data['credit_app_pdf']

            company = request.env['res.company'].sudo().search([('name', 'ilike', company_name)], limit=1)

            Partner = request.env['res.partner'].sudo()
            partner_id = Partner.search([('email', '=', email)], limit=1)

            pdf_url = pdf_base64[0]['url']
            if pdf_url.startswith('data:application/pdf;base64,'):
                pdf_url = pdf_url.split('base64,')[1]
            encoded_pdf = pdf_url.encode('utf-8')
            if partner_id:
                partner_id.write({
                    'credit_app_file': encoded_pdf,
                    'credit_app_filename': pdf_base64[0]['originalName'],
                })
                return {
                    "status": "updated",
                    "code": 200,
                    "partner_id": partner_id.id
                }
            else:
                new_partner = Partner.create({
                    'name': name,
                    'email': email,
                    'phone': phone,
                    'street': address,
                    'company_id': company.id or False,
                    'credit_app_file': encoded_pdf,
                    'credit_app_filename': pdf_base64[0]['originalName'],
                })
                return {
                    "status": "created",
                    "code": 201,
                    "partner_id": new_partner.id
                }
        except Exception as e:
            _logger.exception("Unexpected error in /contact/webhook")
            return {
                "status": "error",
                "code": 500,
                "message": str(e)
            }

    @http.route('/lead/contact/webhook', type='json', auth='public', methods=['POST'], csrf=False)
    def form_io_create_lead_contact(self):
        try:
            data = json.loads(request.httprequest.data)

            fname = data['firstName']
            lname = data['lastName']
            email = data['email']
            phone = data['mobileNumber']
            address = data['address']
            company_name = data['companyName']
            subject = data['whatCanWeHelpYouWith']

            company = request.env['res.company'].sudo().search([('name', 'ilike', company_name)], limit=1)

            partner = request.env['res.partner'].sudo()
            crm = request.env['crm.lead'].sudo()
            partner_id = partner.search([('email', '=', email)], limit=1)

            if not partner_id:
                new_partner = partner.create({
                    'name': fname + ' ' + lname,
                    'email': email,
                    'phone': phone,
                    'street': address['formatted_address'],
                    'company_id': company.id or False,
                })
            crm_rec = crm.create({
                'name': subject,
                'partner_id': partner_id.id if partner_id else new_partner.id,
                'email_from': email,
                'phone': phone,
                'company_id': company.id or False,
            })
            if crm_rec:
                return {
                    "status": "Lead created Successfully",
                    "code": 200,
                    "partner_id": new_partner.id,
                    "lead_id": crm_rec.id
                }
        except Exception as e:
            _logger.exception("Unexpected error in /lead/contact/webhook")
            return {
                "status": "error",
                "code": 500,
                "message": str(e)
            }

    @http.route(
        [
            '/sms/core/webhook',
            '/sm/core/webhook',
            '/msg/corev2/webhook',
            '/msh/core/webhook',
            '/tmr/core/webhook'
        ],
        type='json', auth='public', methods=['POST'], csrf=False)
    def form_io_sms_core_app_webhook(self):
        try:
            company = False
            route_path = request.httprequest.path
            if route_path == '/sms/core/webhook':
                company = request.env['res.company'].sudo().search([('name', '=', 'Spartan Medical Supply')])
            elif route_path == '/sm/core/webhook':
                company = request.env['res.company'].sudo().search([('name', '=', 'Spartan Meds')])
            elif route_path == '/msg/corev2/webhook':
                company = request.env['res.company'].sudo().search([('name', '=', 'Medstream Global')])
            elif route_path == '/msh/core/webhook':
                company = request.env['res.company'].sudo().search([('name', '=', 'Spartan Med Supply')])
            elif route_path == '/tmr/core/webhook':
                company = request.env['res.company'].sudo().search([('name', '=', 'TraceMedRX')])

            httprequest_data = json.loads(request.httprequest.data)
            data = httprequest_data['request']['data']
            name = data.get('storeNameDba')
            email = data.get('email2')
            phone = data.get('mainPhone1')
            street = data.get('streetAddress')
            city = data.get('city')
            state = data.get('state')
            zip = data.get('zip')

            partner_sudo = request.env['res.partner'].sudo()
            partner = partner_sudo.search([('email', '=', email), ('company_id', '=', company.id)], limit=1)

            attachment_fields = [
                'uploadYourResaleCertificate',
                'uploadYourResaleCertificate1',
                'uploadYourResaleCertificate2'
            ]
            attachment_ids = []
            for field_name in attachment_fields:
                certs = data.get(field_name, [])
                for cert in certs:
                    url = cert.get('url')
                    filename = cert.get('originalName')
                    if url and url.startswith('data:'):
                        # Extract MIME type and base64 content
                        match = re.match(r'data:(.*?);base64,(.*)', url)
                        if match:
                            mime_type = match.group(1)
                            base64_data = match.group(2)

                            if not mime_type:
                                mime_type = mimetypes.guess_type(filename)[0] or 'application/octet-stream'

                            attachment = request.env['ir.attachment'].sudo().create({
                                'name': filename,
                                'datas': base64_data,
                                'res_model': 'res.partner',
                                'type': 'binary',
                                'mimetype': mime_type,
                            })
                            attachment_ids.append(attachment.id)

            if not partner:
                new_partner = partner_sudo.create({
                    'company_type': 'company',
                    'name': name,
                    'email': email,
                    'phone': phone,
                    'street': street,
                    'city': city,
                    'zip': zip,
                    'company_id': company.id,
                    'attachment_ids': [(6, 0, attachment_ids)],
                })
                if (not data['sameShippingAddressAsBillingAddress'] and
                        data.get('shippingLocations1')):

                    for ship_loc in data['shippingLocations1']:
                        ship_loc_street = ship_loc.get('address1')
                        ship_loc_street2 = ship_loc.get('address2')
                        ship_loc_city = ship_loc.get('city')
                        ship_loc_zip = ship_loc.get('postalCode')

                        child_partner = partner.create({
                            'parent_id': new_partner.id,
                            'type': 'delivery',
                            'name': name,
                            'email': email,
                            'phone': phone,
                            'street': ship_loc_street,
                            'street2': ship_loc_street2,
                            'city': ship_loc_city,
                            'zip': ship_loc_zip,
                        })

                # Owner/Manager's List
                if data.get('ownerManagerDetails1'):
                    for om in data['ownerManagerDetails1']:
                        om_name = om.get('ownerManager')
                        om_phone = om.get('mobilePhone')
                        om_mobile = om.get('mobile')
                        om_email = om.get('email2')
                        om_type = om.get('type')

                        owner_manager = request.env['owner.manager.detail'].sudo().create({
                            'partner_id': new_partner.id,
                            'name': om_name,
                            'phone': om_phone,
                            'mobile': om_mobile,
                            'email': om_email,
                            'type': om_type,
                        })
                return {
                    "status": "Contact Created",
                    "code": 201,
                    "partner_id": new_partner.id
                }
            else:
                # partner.write({
                #     'resale_certificate_file': encoded_pdf,
                #     'resale_certificate_file_filename': pdf_base64[0]['originalName'],
                # })
                return {
                    "status": "Partner already exists",
                    "code": 409,
                    "partner_id": partner.id,
                    "email": partner.email
                }
        except Exception as e:
            _logger.exception("Unexpected error in /sms/core/webhook")
            return {
                "status": "error",
                "code": 500,
                "message": str(e)
            }
