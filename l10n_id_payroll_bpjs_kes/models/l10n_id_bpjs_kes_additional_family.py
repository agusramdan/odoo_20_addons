from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_helpers import _bpjs_month_coverage_domain


class L10nIdBpjsKesAdditionalFamily(models.Model):
    _name = "l10n.id.bpjs.kes.additional.family"
    _description = "BPJS Kesehatan Additional Family Count"
    _order = "employee_id, company_id, date_start, id"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="cascade", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    additional_family_count = fields.Integer(
        string="Registered Additional Family Members",
        required=True,
        help="Count registered additional family members without recording individual "
        "identities.",
    )
    written_authorization_on_file = fields.Boolean(
        string="Written Deduction Authorization on File",
        help="Confirm the employee's written permission for additional-family payroll "
        "deductions is on file.",
    )
    date_start = fields.Date(string="First Contribution Month", required=True)
    date_end = fields.Date(string="Last Contribution Month")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The last contribution month cannot be earlier than the first month.",
    )
    _month_boundaries = models.Constraint(
        "CHECK (EXTRACT(DAY FROM date_start) = 1 AND "
        "(date_end IS NULL OR date_end = (date_trunc('month', date_end) + interval '1 "
        "month - 1 day')::date))",
        "Additional-family periods must start on the first day and end on the last "
        "day of a contribution month.",
    )
    _nonnegative_count = models.Constraint(
        "CHECK (additional_family_count >= 0)",
        "The registered additional-family count must be zero or greater.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(employee_id::bigint, employee_id::bigint, '[]')) WITH &&, "
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "Only one additional-family count can apply to an employee, employer, and "
        "contribution month.",
    )

    @api.constrains("employee_id", "company_id")
    def _check_employee_company(self):
        for coverage in self:
            employee_company = coverage.employee_id.company_id
            if (
                employee_company
                and employee_company not in coverage.company_id.parent_ids
            ):
                raise ValidationError(
                    self.env._(
                        "The employee must belong to the employer or one of its parent "
                        "companies."
                    )
                )

    @api.model
    def _get_for_month(self, employee, company, month_start):
        month_end = month_start + relativedelta(months=1, days=-1)
        records = self.search(
            _bpjs_month_coverage_domain(employee, company, month_start)
        )
        if not records:
            raise UserError(
                self.env._(
                    "Record the additional-family count and authorization status "
                    "for this employee, employer, and contribution month."
                )
            )
        if len(records) > 1:
            raise UserError(
                self.env._(
                    "Only one additional-family count can apply to an employee, "
                    "employer, and contribution month."
                )
            )
        coverage = records
        if coverage.date_start > month_start or (
            coverage.date_end and coverage.date_end < month_end
        ):
            raise UserError(
                self.env._(
                    "The additional-family count does not cover the full contribution "
                    "month."
                )
            )
        return coverage
