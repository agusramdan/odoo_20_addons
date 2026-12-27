from odoo import fields, models


class PayrollSalaryRule(models.Model):
    _inherit = "payroll.salary.rule"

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
        copy=True,
        index=True,
    )
