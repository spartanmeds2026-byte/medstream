# -*- coding: utf-8 -*-
# Part of Odoo. See COPYRIGHT & LICENSE files for full copyright and licensing details.

from odoo import api, models, fields
from odoo.addons.authorize_net.models import misc


class AccountPaymentRegister(models.TransientModel):
    _inherit = "account.payment.register"

    @api.model
    def default_get(self, fields_list):
        res = super(AccountPaymentRegister, self).default_get(fields_list)
        context = dict(self.env.context or {})
        company = self.env.company

        invoice_ids = False
        if self._context.get("active_model") == "account.move":
            lines = self.env["account.move"].browse(self._context.get("active_ids", [])).line_ids
        elif self._context.get("active_model") == "account.move.line":
            lines = self.env["account.move.line"].browse(self._context.get("active_ids", []))

        if lines:
            invoice_ids = lines.mapped("move_id")

        if context.get("is_register_pay") and invoice_ids and len(invoice_ids.ids) == 1:
            invoice_id = invoice_ids[0]
            transaction_ids = []

            invoice_partner_id = invoice_id.partner_id
            company_invoice_id = self.env["account.move"].search(
                [
                    ("user_id", "=", self.env.uid),
                    ("id", "=", invoice_id.id),
                    ("company_id", "child_of", [company.id]),
                ],
                limit=1,
            )

            cim_ids = invoice_partner_id.authorize_partner_ids
            if not cim_ids and invoice_partner_id.parent_id:
                cim_ids = invoice_partner_id.parent_id.authorize_partner_ids

            if company_invoice_id:
                cim_ids = cim_ids.filtered(
                    lambda x: x.company_id.id == invoice_id.company_id.id
                )
            else:
                cim_ids = cim_ids.filtered(lambda x: x.company_id.id == company.id)

            cim_id = cim_ids and cim_ids[0] or False
            res["auth_partner_id"] = cim_id and cim_id.id or False

            if cim_id and invoice_id:
                res.update(
                    {
                        "merchant_id": cim_id.merchant_id or False,
                        "customer_profile_id": cim_id.customer_profile_id,
                        "shipping_address_id": cim_id.shipping_address_id or False,
                        "provider_id": cim_id.provider_id.id or False,
                    }
                )

            if (
                res.get("customer_profile_id")
                and invoice_id
                and invoice_id.move_type in ["out_refund", "in_refund"]
            ):
                is_refund_ref = False
                if invoice_id.transaction_ids.filtered(lambda tx: tx.state == "done"):
                    is_refund_ref = True

                for transaction in invoice_id.transaction_ids.filtered(
                    lambda x: x.transaction_type == "debit"
                    and not x.refund_amount >= x.amount
                    and x.state == "done"
                    and x.payment_id
                    and (
                        x.payment_id.payment_method_type_id
                        and x.payment_id.payment_method_type_id.id
                        == self.env.ref("payment.payment_method_card").id

                        or x.payment_id.payment_method_type_id and x.payment_id.payment_method_type_id.id in self.env.ref("payment.payment_method_card").brand_ids.ids
                    )
                ):
                    amount_available_for_refund = transaction.payment_id and transaction.payment_id.amount_available_for_refund
                    remaining_amount = transaction.amount - transaction.refund_amount
                    if remaining_amount:

                        auth_invoice_refund_id = self.env["authorize.invoice.refund"].create({
                            "payment_id": transaction.payment_id.id,
                            "partner_id": transaction.partner_id.id,
                            "transaction_id": transaction.provider_reference,
                            "payment_token_id": transaction.token_id and transaction.token_id.id,
                            "credit_amount": transaction.amount,
                            "refund_amount": amount_available_for_refund,
                            "available_amount": amount_available_for_refund,
                            "payment_transaction_id": transaction.id,
                            "provider_id": transaction.provider_id.id,
                            "currency_id": transaction.currency_id.id,
                            "customer_profile_id": transaction.payment_id.customer_profile_id,
                            "merchant_id": transaction.payment_id.merchant_id,
                        })
                        transaction_ids.append(auth_invoice_refund_id.id)
                        res.update({
                            "merchant_id": False,
                            "shipping_address_id": False,
                            "provider_id": False,
                        })
                res.update(
                    {
                        "auth_invoice_refund_ids": [(6, 0, transaction_ids)],
                        # The partner_id is compute field so we can not set it : Start
                        # "partner_id": invoice_id.partner_id.id,
                        # The partner_id is compute field so we can not set it : End
                        "is_refund_ref": is_refund_ref,
                    }
                )
        return res

    def _get_billing_partner_domain(self):
        domain = [("type", "=", "invoice")]
        context = dict(self.env.context) or {}
        if context.get("active_id") and context.get("active_model") == "account.move":
            invoice_id = self.env["account.move"].browse(context["active_id"])
            domain.append(("parent_id", "=", invoice_id.partner_id.id))
        return domain

    provider_id = fields.Many2one("payment.provider", string="Provider", copy=False)
    authorize_payment_type = fields.Selection(
        [("credit_card", "Credit Card"), ("bank_account", "eCheck.Net")],
        "Authorize Transaction",
        default="credit_card",
        copy=False,
    )
    transaction_type = fields.Selection(
        [
            ("authorize", "Authorize"),
            ("capture", "Capture"),
            ("auth_capture", "Authorize and Capture"),
        ],
        "Transaction Type",
        default="authorize",
        copy=False,
        readonly=True,
    )
    auth_partner_id = fields.Many2one(
        "res.partner.authorize",
        string="Customer Profile",
        domain="[('provider_type', '=', authorize_payment_type)]",
    )
    merchant_id = fields.Char(string="Merchant", readonly=True, copy=False)
    customer_profile_id = fields.Char(
        string="Customer Profile ID", size=64, readonly=True, copy=False
    )
    shipping_address_id = fields.Char(
        string="Shipping ID", size=64, readonly=True, copy=False
    )
    bank_id = fields.Many2one(
        "res.partner.bank",
        string="Bank Account",
        domain="[('partner_id','=', partner_id), '|', ('company_id', '=', False), ('company_id', '=', company_id)]",
        copy=False,
    )
    transaction_id = fields.Char("Transaction ID", copy=False, readonly=True)
    payment_authorize = fields.Boolean("Payment via Authorize.Net", copy=False)
    is_refund_ref = fields.Boolean("Is Refund Reference", copy=False)
    auth_invoice_refund_ids = fields.Many2many(
        "authorize.invoice.refund", string="Transaction", ondelete="cascade", copy=False
    )
    # without save card
    is_wo_save_card = fields.Boolean(
        "Direct Payment(Without Save Card)", default=False, copy=False
    )
    cc_type = fields.Selection(
        [
            ("americanexpress", "American Express"),
            ("visa", "Visa"),
            ("mastercard", "Mastercard"),
            ("discover", "Discover"),
            ("dinersclub", "Diners Club"),
            ("jcb", "JCB"),
        ],
        "Card Type",
        readonly=True,
        copy=False,
    )
    cc_number = fields.Char("Card Number", size=16, copy=False)
    cc_cvv = fields.Char("CVV", size=4, copy=False)
    cc_month = fields.Selection(
        [
            ("01", "01"),
            ("02", "02"),
            ("03", "03"),
            ("04", "04"),
            ("05", "05"),
            ("06", "06"),
            ("07", "07"),
            ("08", "08"),
            ("09", "09"),
            ("10", "10"),
            ("11", "11"),
            ("12", "12"),
            ("xx", "xx"),
        ],
        "Expires Month",
        copy=False,
    )
    cc_year = fields.Char("Expires Year", size=64, copy=False)
    billing_partner_id = fields.Many2one(
        "res.partner", "Billing Partner", domain=_get_billing_partner_domain
    )

    @api.onchange("provider_id")
    def onchange_provider_id(self):
        context = dict(self.env.context or {})
        if self.provider_id:
            cim_id = self.partner_id.authorize_partner_ids.filtered(
                lambda x: x.provider_id
                and self.provider_id
                and x.provider_id.id == self.provider_id.id
            )
            self.auth_partner_id = cim_id and cim_id.id or False
            self.merchant_id = cim_id and cim_id.merchant_id or False
            self.customer_profile_id = cim_id and cim_id.customer_profile_id or False
            self.shipping_address_id = cim_id and cim_id.shipping_address_id or False
            self.payment_token_id = False

    @api.onchange("payment_authorize")
    def onchange_payment_authorize(self):
        if not self.payment_authorize:
            self.payment_token_id = False
            self.provider_id = False
        else:
            self.provider_id = self.env.ref("payment.payment_provider_authorize").id
            self.payment_token_id = False

    @api.onchange("is_wo_save_card", "cc_number")
    def onchange_cc_number(self):
        # cc type will be set based on cc number
        if self.cc_number:
            self.cc_type = misc.cc_type(self.cc_number) or False
        # Value will be set / unset
        if self.is_wo_save_card:
            self.payment_token_id = False
        else:
            self.cc_number = (
                self.cc_type
            ) = self.cc_year = self.cc_month = self.cc_cvv = False

    def _create_payments(self):
        payments = super()._create_payments()
        self.write(
            {
                "cc_number": "",
                "cc_cvv": "",
                "cc_type": "",
                "cc_year": "",
                "cc_month": "",
            }
        )
        return payments

    def _create_payment_vals_from_wizard(self, batch_result):
        payment_vals = super()._create_payment_vals_from_wizard(
            batch_result=batch_result
        )
        if self.payment_authorize:
            ach_payment_method = self.env.ref(
                "payment.payment_method_ach_direct_debit", raise_if_not_found=False
            )
            card_payment_method = self.env.ref(
                "payment.payment_method_card", raise_if_not_found=False
            )
            payment_vals.update(
                {
                    "cc_type": self.cc_type,
                    "cc_number": self.cc_number,
                    "cc_cvv": self.cc_cvv,
                    "cc_month": self.cc_month,
                    "cc_year": self.cc_year,
                    "provider_id": self.provider_id.id,
                    "authorize_payment_type": self.authorize_payment_type,
                    "transaction_type": self.transaction_type,
                    "merchant_id": self.merchant_id,
                    "customer_profile_id": self.customer_profile_id,
                    "shipping_address_id": self.shipping_address_id,
                    # "bank_id": self.bank_id.id,
                    "transaction_id": self.transaction_id,
                    "payment_authorize": self.payment_authorize,
                    "is_refund_ref": self.is_refund_ref,
                    "auth_invoice_refund_ids": self.auth_invoice_refund_ids.ids,
                    "is_wo_save_card": self.is_wo_save_card,
                    "billing_partner_id": self.billing_partner_id.id,
                    "auth_partner_id": self.auth_partner_id and self.auth_partner_id.id or False,
                    "payment_method_type_id": card_payment_method and card_payment_method.id or False,
                }
            )
            if not self.is_wo_save_card:
                payment_vals.update({
                    "payment_token_id": self.payment_token_id.id,
                    "payment_method_type_id": self.payment_token_id and self.payment_token_id.payment_method_id
                        and self.payment_token_id.payment_method_id.id or card_payment_method
                        and card_payment_method.id or False,
                })
        return payment_vals

    def action_create_refund_authorize_payments(self):
        context = dict(self.env.context)
        base_context = context
        # invoice_id = context.get('active_id')
        invoice_sudo = self.env['account.move'].sudo().browse(context.get('active_id'))
        if self.payment_authorize and self.payment_type == 'outbound' and self.auth_invoice_refund_ids:
            payment_refund_obj = self.env['payment.refund.wizard'].sudo()
            for rec in self.auth_invoice_refund_ids:
                payment_refund_id = payment_refund_obj.create({
                        "payment_id": rec.payment_id.id,
                        "amount_to_refund": rec.refund_amount,
                    })
                new_context = base_context
                new_context.update({'pay_transaction_id': rec.payment_transaction_id, 'refund_inv_id': invoice_sudo})
                context = new_context
                payment_refund_id.with_context(context).action_refund()

