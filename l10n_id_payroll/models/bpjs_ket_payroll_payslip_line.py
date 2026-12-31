from odoo import fields, models


class PayrollPayslipLine(models.Model):
    _inherit = "payroll.payslip.line"

    l10n_id_bpjs_ket_result_kind = fields.Selection(
        selection=[
            ("jht_employee", "JHT employee share"),
            ("jht_employer", "JHT employer share"),
            ("jkk_employer", "JKK employer share"),
            ("jkm_employer", "JKM employer share"),
            ("jp_employee", "JP employee share"),
            ("jp_employer", "JP employer share"),
            ("jht_employee_adjustment", "JHT employee adjustment"),
            ("jht_employer_adjustment", "JHT employer adjustment"),
            ("jkk_employer_adjustment", "JKK employer adjustment"),
            ("jkm_employer_adjustment", "JKM employer adjustment"),
            ("jp_employee_adjustment", "JP employee adjustment"),
            ("jp_employer_adjustment", "JP employer adjustment"),
        ],
        string="BPJS Ketenagakerjaan Result",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_ket_program = fields.Selection(
        [
            ("jht", "JHT"),
            ("jkk", "JKK"),
            ("jkm", "JKM"),
            ("jp", "JP"),
        ],
        string="BPJS Ketenagakerjaan Program",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_ket_share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")],
        string="BPJS Ketenagakerjaan Share",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_ket_company_id = fields.Many2one(
        "res.company",
        string="BPJS Ketenagakerjaan Employer",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_ket_contribution_month = fields.Date(
        string="BPJS Ketenagakerjaan Contribution Month",
        readonly=True,
        copy=True,
        index=True,
    )
    l10n_id_bpjs_ket_adjustment_ids = fields.Many2many(
        "l10n.id.bpjs.ket.contribution.adjustment",
        relation="l10n_id_bpjs_ket_adjustment_line_rel",
        column1="line_id",
        column2="adjustment_id",
        string="BPJS Contribution Adjustments",
        readonly=True,
        copy=False,
    )
