from odoo import fields, models


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    l10n_id_bpjs_ket_participation_ids = fields.One2many(
        "l10n.id.bpjs.ket.participation",
        "employee_id",
        string="BPJS Ketenagakerjaan Program Participation",
        groups="hr.group_hr_user,payroll.group_payroll_user",
        copy=False,
    )
    l10n_id_bpjs_ket_jkn_enrollment_ids = fields.One2many(
        "l10n.id.bpjs.ket.jkn.enrollment",
        "employee_id",
        string="Same-Employer JKN PPU Enrollment",
        groups="hr.group_hr_user,payroll.group_payroll_user",
        copy=False,
    )
    l10n_id_bpjs_ket_month_review_ids = fields.One2many(
        "l10n.id.bpjs.ket.employee.month.review",
        "employee_id",
        string="BPJS Ketenagakerjaan Contribution Month Reviews",
        groups="hr.group_hr_user,payroll.group_payroll_user",
        copy=False,
    )
