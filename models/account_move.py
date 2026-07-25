# -*- coding: utf-8 -*-

from odoo import models, fields, api

class AccountMove(models.Model):
    _inherit = 'account.move'

    stamp_tax_applied = fields.Boolean(
        string='Appliquer le timbre fiscal',
        compute='_compute_stamp_tax_applied',
        store=True,
        readonly=False,
        precompute=True,
        help="Cochez cette case pour appliquer automatiquement le timbre fiscal tunisien sur cette facture."
    )

    @api.depends('company_id.stamp_tax_enabled')
    def _compute_stamp_tax_applied(self):
        for move in self:
            move.stamp_tax_applied = move.company_id.stamp_tax_enabled

    @api.onchange('stamp_tax_applied', 'invoice_line_ids')
    def _onchange_stamp_tax_applied(self):
        self._apply_or_remove_stamp_tax()

    def _apply_or_remove_stamp_tax(self):
        for move in self:
            if move.state != 'draft':
                continue
            if move.move_type not in ('out_invoice', 'out_refund', 'in_invoice', 'in_refund'):
                continue
            
            company = move.company_id
            if move.move_type in ('in_invoice', 'in_refund'):
                stamp_tax = company.stamp_tax_purchase_id
            else:
                stamp_tax = company.stamp_tax_sale_id
                
            if not stamp_tax:
                continue

            for line in move.invoice_line_ids:
                if move.stamp_tax_applied:
                    if stamp_tax not in line.tax_ids:
                        line.tax_ids += stamp_tax
                else:
                    if stamp_tax in line.tax_ids:
                        line.tax_ids -= stamp_tax

    @api.model_create_multi
    def create(self, vals_list):
        moves = super(AccountMove, self).create(vals_list)
        moves._apply_or_remove_stamp_tax()
        return moves

    def write(self, vals):
        res = super(AccountMove, self).write(vals)
        if 'stamp_tax_applied' in vals or 'invoice_line_ids' in vals:
            self._apply_or_remove_stamp_tax()
        return res
