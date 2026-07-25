# -*- coding: utf-8 -*-

from odoo import models, fields, api
from odoo.exceptions import ValidationError
from odoo.tools.translate import _

class ResCompany(models.Model):
    _inherit = 'res.company'

    stamp_tax_enabled = fields.Boolean(
        string='Activer le timbre fiscal',
        default=False
    )
    stamp_tax_amount = fields.Float(
        string='Montant du timbre',
        digits=(16, 3),
        default=1.000
    )
    stamp_tax_account_purchase_id = fields.Many2one(
        'account.account',
        string="Compte de timbre fiscal (Achats)",
        domain="[('company_ids', 'in', id), ('account_type', 'in', ['expense', 'liability_current'])]",
        default=lambda self: self.env.ref('tn_timbre_fiscal.account_stamp_tax_purchase_default', raise_if_not_found=False)
    )
    stamp_tax_account_sale_id = fields.Many2one(
        'account.account',
        string="Compte de timbre fiscal (Ventes)",
        domain="[('company_ids', 'in', id), ('account_type', '=', 'liability_current')]",
        default=lambda self: self.env.ref('tn_timbre_fiscal.account_stamp_tax_sale_default', raise_if_not_found=False)
    )
    stamp_tax_purchase_id = fields.Many2one(
        'account.tax',
        string="Taxe de timbre (Achat)",
        readonly=True,
        ondelete='set null'
    )
    stamp_tax_sale_id = fields.Many2one(
        'account.tax',
        string="Taxe de timbre (Vente)",
        readonly=True,
        ondelete='set null'
    )

    @api.constrains('stamp_tax_enabled', 'stamp_tax_account_purchase_id', 'stamp_tax_account_sale_id')
    def _check_stamp_tax_accounts(self):
        for company in self:
            if company.stamp_tax_enabled:
                if not company.stamp_tax_account_purchase_id or not company.stamp_tax_account_sale_id:
                    raise ValidationError(_(
                        "Vous devez spécifier le compte d'achat et le compte de vente pour le timbre fiscal lorsque celui-ci est activé (Société: %s)."
                    ) % company.name)

    def write(self, vals):
        res = super(ResCompany, self).write(vals)
        for company in self:
            if company.stamp_tax_enabled:
                company._create_or_update_stamp_taxes()
        return res

    def _create_or_update_stamp_taxes(self):
        self.ensure_one()
        if not self.stamp_tax_account_purchase_id or not self.stamp_tax_account_sale_id:
            return

        # S'assurer de l'existence du groupe de taxe "Timbre Fiscal" (pour isoler du rapport TVA)
        tax_group = self.env['account.tax.group'].search([
            ('name', '=', 'Timbre Fiscal'),
            ('company_id', '=', self.id)
        ], limit=1)
        if not tax_group:
            tax_group = self.env['account.tax.group'].create({
                'name': 'Timbre Fiscal',
                'company_id': self.id
            })

        # Synchronisation de la Taxe Achat
        purchase_tax = self.stamp_tax_purchase_id
        if purchase_tax:
            purchase_tax.write({
                'name': f"Timbre Fiscal Achat {self.stamp_tax_amount:.3f}",
                'amount': self.stamp_tax_amount,
            })
            # Mise à jour des comptes sur les lignes de répartition
            purchase_tax.invoice_repartition_line_ids.filtered(lambda r: r.repartition_type == 'tax').write({
                'account_id': self.stamp_tax_account_purchase_id.id
            })
            purchase_tax.refund_repartition_line_ids.filtered(lambda r: r.repartition_type == 'tax').write({
                'account_id': self.stamp_tax_account_purchase_id.id
            })
        else:
            tax_vals = {
                'name': f"Timbre Fiscal Achat {self.stamp_tax_amount:.3f}",
                'amount_type': 'fixed',
                'amount': self.stamp_tax_amount,
                'type_tax_use': 'purchase',
                'tax_group_id': tax_group.id,
                'tax_exigibility': 'on_invoice',
                'company_id': self.id,
                'description': 'TIMBRE',
                'invoice_repartition_line_ids': [
                    (0, 0, {'repartition_type': 'base', 'factor_percent': 100.0}),
                    (0, 0, {'repartition_type': 'tax', 'factor_percent': 100.0, 'account_id': self.stamp_tax_account_purchase_id.id})
                ],
                'refund_repartition_line_ids': [
                    (0, 0, {'repartition_type': 'base', 'factor_percent': 100.0}),
                    (0, 0, {'repartition_type': 'tax', 'factor_percent': 100.0, 'account_id': self.stamp_tax_account_purchase_id.id})
                ],
            }
            new_tax = self.env['account.tax'].create(tax_vals)
            super(ResCompany, self).write({'stamp_tax_purchase_id': new_tax.id})

        # Synchronisation de la Taxe Vente
        sale_tax = self.stamp_tax_sale_id
        if sale_tax:
            sale_tax.write({
                'name': f"Timbre Fiscal Vente {self.stamp_tax_amount:.3f}",
                'amount': self.stamp_tax_amount,
            })
            sale_tax.invoice_repartition_line_ids.filtered(lambda r: r.repartition_type == 'tax').write({
                'account_id': self.stamp_tax_account_sale_id.id
            })
            sale_tax.refund_repartition_line_ids.filtered(lambda r: r.repartition_type == 'tax').write({
                'account_id': self.stamp_tax_account_sale_id.id
            })
        else:
            tax_vals = {
                'name': f"Timbre Fiscal Vente {self.stamp_tax_amount:.3f}",
                'amount_type': 'fixed',
                'amount': self.stamp_tax_amount,
                'type_tax_use': 'sale',
                'tax_group_id': tax_group.id,
                'tax_exigibility': 'on_invoice',
                'company_id': self.id,
                'description': 'TIMBRE',
                'invoice_repartition_line_ids': [
                    (0, 0, {'repartition_type': 'base', 'factor_percent': 100.0}),
                    (0, 0, {'repartition_type': 'tax', 'factor_percent': 100.0, 'account_id': self.stamp_tax_account_sale_id.id})
                ],
                'refund_repartition_line_ids': [
                    (0, 0, {'repartition_type': 'base', 'factor_percent': 100.0}),
                    (0, 0, {'repartition_type': 'tax', 'factor_percent': 100.0, 'account_id': self.stamp_tax_account_sale_id.id})
                ],
            }
            new_tax = self.env['account.tax'].create(tax_vals)
            super(ResCompany, self).write({'stamp_tax_sale_id': new_tax.id})

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    stamp_tax_enabled = fields.Boolean(
        related='company_id.stamp_tax_enabled',
        readonly=False,
        string='Activer le timbre fiscal'
    )
    stamp_tax_amount = fields.Float(
        related='company_id.stamp_tax_amount',
        readonly=False,
        string='Montant du timbre'
    )
    stamp_tax_account_purchase_id = fields.Many2one(
        'account.account',
        related='company_id.stamp_tax_account_purchase_id',
        readonly=False,
        string="Compte de timbre (Achats)"
    )
    stamp_tax_account_sale_id = fields.Many2one(
        'account.account',
        related='company_id.stamp_tax_account_sale_id',
        readonly=False,
        string="Compte de timbre (Ventes)"
    )
