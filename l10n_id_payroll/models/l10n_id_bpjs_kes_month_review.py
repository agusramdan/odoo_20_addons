from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .bpjs_helpers import _bpjs_eligible_wage, _bpjs_month_period, _bpjs_versions


class L10nIdBpjsKesMonthReview(models.Model):
    _name = "l10n.id.bpjs.kes.month.review"
    _description = "BPJS Kesehatan Contribution Month Review"
    _order = "id desc"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    contribution_month = fields.Date(required=True, index=True)
    currency_id = fields.Many2one(
        related="company_id.currency_id", related_sudo=False, readonly=True
    )
    wage_version_id = fields.Many2one(
        "hr.version",
        string="Eligible Wage Source Version",
        required=True,
        ondelete="restrict",
    )
    floor_version_id = fields.Many2one(
        "hr.version",
        string="Workplace Floor Source Version",
        required=True,
        ondelete="restrict",
    )
    eligible_wage = fields.Monetary(
        string="Reviewed Full Monthly Eligible Wage",
        currency_field="currency_id",
        readonly=True,
    )
    reason = fields.Text(required=True)
    reviewed_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, default=lambda self: self.env.user
    )
    reviewed_at = fields.Datetime(
        required=True, readonly=True, default=lambda self: self.env.cr.now()
    )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if not (
            self.env.user.has_group("hr.group_hr_user")
            or self.env.user.has_group("payroll.group_payroll_manager")
        ):
            raise AccessError(
                self.env._("Only HR users can record a BPJS contribution month review.")
            )
        employee_model = self.env["hr.employee"]
        company_model = self.env["res.company"]
        version_model = self.env["hr.version"]
        employees_by_id = {
            employee.id: employee
            for employee in employee_model.browse(
                [
                    values["employee_id"]
                    for values in vals_list
                    if values.get("employee_id")
                ]
            ).exists()
        }
        companies_by_id = {
            company.id: company
            for company in company_model.browse(
                [
                    values["company_id"]
                    for values in vals_list
                    if values.get("company_id")
                ]
            ).exists()
        }
        version_ids = [
            values[field_name]
            for values in vals_list
            for field_name in ("wage_version_id", "floor_version_id")
            if values.get(field_name)
        ]
        versions_by_id = {
            version.id: version
            for version in version_model.browse(version_ids).exists()
        }
        for values in vals_list:
            employee = employees_by_id.get(values.get("employee_id"), employee_model)
            company = companies_by_id.get(values.get("company_id"), company_model)
            if not employee or not company:
                raise ValidationError(
                    self.env._(
                        "Select an employee and company for the BPJS contribution "
                        "month review."
                    )
                )
            employee.check_access("read")
            if company not in self.env.companies:
                raise AccessError(
                    self.env._("You cannot review an employee for another company.")
                )
            month_start, month_end = _bpjs_month_period(
                self.env, values.get("contribution_month")
            )
            versions = _bpjs_versions(employee, company, month_start, month_end)
            wage_version = versions_by_id.get(
                values.get("wage_version_id"), version_model
            )
            floor_version = versions_by_id.get(
                values.get("floor_version_id"), version_model
            )
            if wage_version not in versions or floor_version not in versions:
                raise ValidationError(
                    self.env._(
                        "Choose BPJS review source versions that overlap the "
                        "employee's contribution month."
                    )
                )
            eligible_wage = _bpjs_eligible_wage(wage_version)
            reason = (values.get("reason") or "").strip()
            if not reason:
                raise ValidationError(
                    self.env._("Enter a reason for the BPJS contribution month review.")
                )
            for field_name in ("eligible_wage", "reviewed_by_id", "reviewed_at"):
                values.pop(field_name, None)
            values.update(
                {
                    "eligible_wage": float(eligible_wage),
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": self.env.cr.now(),
                    "reason": reason,
                }
            )
        return vals_list

    def write(self, values):
        raise UserError(
            self.env._(
                "BPJS contribution month reviews are historical records and cannot be "
                "changed."
            )
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_review_deletion(self):
        raise UserError(
            self.env._(
                "BPJS contribution month reviews are historical records and cannot be "
                "deleted."
            )
        )
