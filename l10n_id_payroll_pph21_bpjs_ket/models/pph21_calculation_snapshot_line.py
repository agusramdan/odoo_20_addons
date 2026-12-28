from odoo import fields, models


class L10nIdPayrollPph21CalculationSnapshotLine(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot.line"

    l10n_id_bpjs_ket_result_kind = fields.Char(readonly=True, copy=False, index=True)
    l10n_id_bpjs_ket_program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        readonly=True,
        copy=False,
        index=True,
    )
    l10n_id_bpjs_ket_share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")],
        readonly=True,
        copy=False,
        index=True,
    )
    l10n_id_bpjs_ket_employee_id = fields.Many2one(
        "hr.employee", readonly=True, copy=False, index=True
    )
    l10n_id_bpjs_ket_company_id = fields.Many2one(
        "res.company", readonly=True, copy=False, index=True
    )
    l10n_id_bpjs_ket_contribution_month = fields.Date(
        readonly=True, copy=False, index=True
    )
    l10n_id_bpjs_ket_reporting_month = fields.Date(
        readonly=True, copy=False, index=True
    )
    l10n_id_bpjs_ket_adjustment_ids = fields.Many2many(
        "l10n.id.bpjs.ket.contribution.adjustment",
        relation="l10n_id_pph21_bpjs_ket_snapshot_line_adjustment_rel",
        column1="snapshot_line_id",
        column2="adjustment_id",
        string="BPJS Contribution Adjustments",
        readonly=True,
        copy=False,
    )
