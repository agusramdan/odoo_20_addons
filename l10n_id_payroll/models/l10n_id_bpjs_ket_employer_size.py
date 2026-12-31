from odoo import fields, models
from odoo.exceptions import AccessError

from .bpjs_ket_helpers import _validate_non_overlapping_periods


class L10nIdBpjsKetEmployerSize(models.Model):
    _name = "l10n.id.bpjs.ket.employer.size"
    _description = "BPJS Ketenagakerjaan Employer Size"
    _order = "date_start desc, id desc"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    employer_size = fields.Selection(
        [
            ("micro", "Micro"),
            ("small", "Small"),
            ("medium", "Medium"),
            ("large", "Large"),
        ],
        required=True,
    )
    date_start = fields.Date(
        string="Effective From", required=True, default=fields.Date.context_today
    )
    date_end = fields.Date(string="Effective Through")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "Only one BPJS employer size can apply to a company on a given date.",
    )

    def _check_allowed_company_values(self, values_list):
        if not self.env.su:
            allowed_company_ids = set(self.env.companies.ids)
            if any(
                values.get("company_id")
                and values["company_id"] not in allowed_company_ids
                for values in values_list
            ):
                raise AccessError(
                    self.env._(
                        "You cannot configure BPJS Ketenagakerjaan values for another "
                        "company."
                    )
                )

    def _validate_candidate_periods(self, candidates, excluded_ids=()):
        _validate_non_overlapping_periods(
            self, candidates, excluded_ids, company_scoped=True
        )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        self._check_allowed_company_values(vals_list)
        self._validate_candidate_periods(vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        self._check_allowed_company_values([values])
        if {"company_id", "date_start", "date_end"}.intersection(values):
            self._validate_candidate_periods(
                [
                    {
                        "company_id": values.get("company_id", record.company_id.id),
                        "date_start": values.get("date_start", record.date_start),
                        "date_end": values.get("date_end", record.date_end),
                    }
                    for record in self
                ],
                excluded_ids=self.ids,
            )
        return super().write(values)
