from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_helpers import _bpjs_month_coverage_domain


class L10nIdBpjsKesParticipation(models.Model):
    _name = "l10n.id.bpjs.kes.participation"
    _description = "BPJS Kesehatan Employer Participation"
    _order = "employee_id, company_id, date_start, id"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="cascade", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    status = fields.Selection(
        [
            ("applicable", "Applicable through this employer"),
            ("not_applicable", "Not applicable through this employer"),
        ],
        required=True,
    )
    date_start = fields.Date(string="First Contribution Month", required=True)
    date_end = fields.Date(string="Last Contribution Month")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The last contribution month cannot be earlier than the first month.",
    )
    _month_boundaries = models.Constraint(
        "CHECK (EXTRACT(DAY FROM date_start) = 1 AND (date_end IS NULL OR date_end = "
        "(date_trunc('month', date_end) + interval '1 month - 1 day')::date))",
        "Participation periods must start on the first day and end on the last day of "
        "a contribution month.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(employee_id::bigint, employee_id::bigint, '[]')) WITH &&, "
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "An employee can have only one BPJS Kesehatan participation status for an "
        "employer and contribution month.",
    )

    @api.constrains("employee_id", "company_id")
    def _check_employee_company(self):
        for participation in self:
            if (
                participation.employee_id.company_id
                and participation.employee_id.company_id
                not in participation.company_id.parent_ids
            ):
                raise ValidationError(
                    self.env._(
                        "The employee must belong to the employer or one of its parent "
                        "companies."
                    )
                )

    @api.model
    def _get_for_month(self, employee, company, month_start):
        records = self.search(
            _bpjs_month_coverage_domain(employee, company, month_start)
        )
        if len(records) != 1:
            raise UserError(
                self.env._(
                    "Record one BPJS Kesehatan participation status for this employee, "
                    "employer, and contribution month."
                )
            )
        return records
