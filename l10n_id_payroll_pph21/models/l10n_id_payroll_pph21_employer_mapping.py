from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


class L10nIdPayrollPph21EmployerMapping(models.Model):
    _name = "l10n.id.payroll.pph21.employer.mapping"
    _description = "PPh 21 Employer Company and NITKU Mapping"
    _order = "company_id, date_start, id"

    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Paying Odoo Company",
        required=True,
        ondelete="restrict",
        index=True,
    )
    nitku = fields.Char(string="Paying NITKU", required=True)
    date_start = fields.Date(string="Effective From", required=True, index=True)
    date_end = fields.Date(string="Effective Through", index=True)

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _one_mapping_per_company_period = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "A company can have only one PPh 21 employer and NITKU mapping on a given "
        "date.",
    )

    @api.constrains("nitku")
    def _check_nitku(self):
        if any(not mapping.nitku or not mapping.nitku.strip() for mapping in self):
            raise ValidationError(
                self.env._("Enter the paying NITKU for this company mapping.")
            )

    @api.model
    def _resolve_for_period(self, company, period_start, period_end):
        if company._name != "res.company":
            raise ValidationError(
                self.env._("Select an Odoo company for the PPh 21 employer mapping.")
            )
        company.ensure_one()
        period_start = fields.Date.to_date(period_start)
        period_end = fields.Date.to_date(period_end)
        if not period_start or not period_end:
            raise UserError(
                self.env._(
                    "Set a complete payroll period before resolving the PPh 21 "
                    "employer."
                )
            )
        if period_end < period_start:
            raise ValidationError(
                self.env._(
                    "The payroll period end date cannot be earlier than its start date."
                )
            )

        mappings = self.search(
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("date_start", "<=", period_start)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", period_end)
            )
        )
        if not mappings:
            raise UserError(
                self.env._(
                    "No PPh 21 employer and NITKU mapping covers the selected company "
                    "and payroll period."
                )
            )
        if len(mappings) > 1:
            raise UserError(
                self.env._(
                    "More than one PPh 21 employer and NITKU mapping covers the "
                    "selected company and payroll period."
                )
            )
        return mappings

    @api.model
    def _resolve_and_lock_for_period(self, company, period_start, period_end):
        mapping = self._resolve_for_period(company, period_start, period_end)
        fields_to_refresh = [
            "company_id",
            "employer_id",
            "date_start",
            "date_end",
            "nitku",
        ]
        while True:
            mapping.flush_recordset(fields_to_refresh)
            self.env.cr.execute(
                "SELECT id FROM l10n_id_payroll_pph21_employer_mapping "
                "WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
                [mapping.ids],
            )
            mapping.invalidate_recordset(fields_to_refresh)
            current_mapping = self._resolve_for_period(
                company, period_start, period_end
            )
            if current_mapping == mapping:
                return current_mapping
            mapping = current_mapping
