from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class L10nIdBpjsKetJknEnrollment(models.Model):
    _name = "l10n.id.bpjs.ket.jkn.enrollment"
    _description = "BPJS Ketenagakerjaan Same-Employer JKN PPU Enrollment"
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
        default="applicable",
    )
    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Through")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The last contribution month cannot be earlier than the first month.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(employee_id::bigint, employee_id::bigint, '[]')) WITH &&, "
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "An employee can have only one same-employer JKN PPU status for a "
        "contribution month.",
    )

    @api.constrains("employee_id", "company_id")
    def _check_employee_company(self):
        for enrollment in self:
            if (
                enrollment.employee_id.company_id
                and enrollment.employee_id.company_id
                not in enrollment.company_id.parent_ids
            ):
                raise ValidationError(
                    self.env._(
                        "The employee must belong to the employer or one of its parent "
                        "companies."
                    )
                )

    def _check_allowed_employee_company(self, values_list):
        if self.env.su:
            return
        allowed_company_ids = set(self.env.companies.ids)
        if any(
            values.get("company_id") and values["company_id"] not in allowed_company_ids
            for values in values_list
        ):
            raise AccessError(
                self.env._("You cannot manage JKN enrollment for another company.")
            )
        employee_ids = {
            values["employee_id"] for values in values_list if values.get("employee_id")
        }
        self.env["hr.employee"].browse(employee_ids).check_access("read")

    def _validate_candidate_periods(self, candidates, excluded_ids=()):
        normalized = []
        for candidate in candidates:
            employee_id = candidate["employee_id"]
            company_id = candidate.get("company_id") or self.env.company.id
            date_start = fields.Date.to_date(candidate["date_start"])
            date_end = fields.Date.to_date(candidate.get("date_end")) or date.max
            if date_end < date_start:
                raise ValidationError(
                    self.env._(
                        "The last contribution month cannot be earlier than the first "
                        "month."
                    )
                )
            domain = [
                ("employee_id", "=", employee_id),
                ("company_id", "=", company_id),
                ("date_start", "<=", date_end),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", date_start),
            ]
            if excluded_ids:
                domain.append(("id", "not in", tuple(excluded_ids)))
            if self.search(domain, limit=1):
                raise ValidationError(
                    self.env._(
                        "JKN enrollment periods cannot overlap for the same employee "
                        "and employer."
                    )
                )
            for (
                previous_employee_id,
                previous_company_id,
                previous_start,
                previous_end,
            ) in normalized:
                if (employee_id, company_id) != (
                    previous_employee_id,
                    previous_company_id,
                ):
                    continue
                if date_start <= previous_end and previous_start <= date_end:
                    raise ValidationError(
                        self.env._(
                            "JKN enrollment periods cannot overlap for the same "
                            "employee and employer."
                        )
                    )
            normalized.append((employee_id, company_id, date_start, date_end))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        self._check_allowed_employee_company(vals_list)
        self._validate_candidate_periods(vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        candidates = [
            {
                "employee_id": values.get("employee_id", record.employee_id.id),
                "company_id": values.get("company_id", record.company_id.id),
            }
            for record in self
        ]
        self._check_allowed_employee_company(candidates)
        if {"employee_id", "company_id", "date_start", "date_end"}.intersection(values):
            self._validate_candidate_periods(
                [
                    {
                        "employee_id": values.get("employee_id", record.employee_id.id),
                        "company_id": values.get("company_id", record.company_id.id),
                        "date_start": values.get("date_start", record.date_start),
                        "date_end": values.get("date_end", record.date_end),
                    }
                    for record in self
                ],
                excluded_ids=self.ids,
            )
        return super().write(values)

    @api.model
    def _get_for_month(self, employee, company, month_start):
        month_start = fields.Date.to_date(month_start)
        if not month_start or month_start.day != 1:
            raise UserError(
                self.env._(
                    "Choose the first day of a calendar month for JKN enrollment."
                )
            )
        month_end = month_start + relativedelta(months=1, days=-1)
        records = self.search(
            [
                ("employee_id", "=", employee.id),
                ("company_id", "=", company.id),
                ("date_start", "<=", month_start),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", month_end),
            ]
        )
        if len(records) != 1:
            raise UserError(
                self.env._(
                    "Record one same-employer JKN PPU status "
                    "for this employee, employer, and contribution month."
                )
            )
        return records
