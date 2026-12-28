from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class L10nIdPayrollMinimumWage(models.Model):
    _name = "l10n.id.payroll.minimum.wage"
    _description = "Applicable Regional Minimum Wage"
    _rec_name = "work_location_id"
    _order = "date_start desc, id desc"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    work_location_id = fields.Many2one(
        "hr.work.location",
        string="Workplace",
        required=True,
        ondelete="restrict",
        index=True,
    )
    reference_type = fields.Selection([("ump", "UMP"), ("umk", "UMK")], required=True)
    currency_id = fields.Many2one("res.currency", compute="_compute_currency_id")
    amount = fields.Monetary(required=True)
    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Through")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _positive_amount = models.Constraint(
        "CHECK (amount > 0 AND amount < 'Infinity')",
        "The regional minimum wage must be a positive finite amount.",
    )

    # Range operators use PostgreSQL built-in GiST support, without btree_gist.
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(int8range(work_location_id::bigint, work_location_id::bigint, '[]')) WITH "
        "&&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "Only one regional minimum wage can apply to a workplace on a given date.",
    )

    def _compute_currency_id(self):
        self.currency_id = self.env.ref("base.IDR")

    @api.constrains("company_id", "work_location_id")
    def _check_workplace_company(self):
        for wage in self:
            if wage.work_location_id.company_id not in wage.company_id.parent_ids:
                raise ValidationError(
                    self.env._(
                        "The workplace must belong to the company or one of its parent "
                        "companies."
                    )
                )

    def _check_allowed_company_values(self, vals_list):
        if not self.env.su:
            allowed_company_ids = set(self.env.companies.ids)
            if any(
                vals.get("company_id") and vals["company_id"] not in allowed_company_ids
                for vals in vals_list
            ):
                raise AccessError(
                    self.env._(
                        "You cannot configure regional minimum wages for another "
                        "company."
                    )
                )

    def _check_currency_values(self, vals_list):
        idr_id = self.env.ref("base.IDR").id
        if any(
            "currency_id" in vals and vals["currency_id"] != idr_id
            for vals in vals_list
        ):
            raise ValidationError(
                self.env._("Regional minimum wages must be denominated in IDR.")
            )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        self._check_allowed_company_values(vals_list)
        self._check_currency_values(vals_list)
        return vals_list

    def write(self, vals):
        self.check_access("write")
        self._check_allowed_company_values([vals])
        self._check_currency_values([vals])
        return super().write(vals)

    @api.model
    def _get_applicable_wage(self, company, work_location, date):
        """Return the unique reference selected for this company, workplace and date."""
        wages = self.search(
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("work_location_id", "=", work_location.id)
            & fields.Domain("date_start", "<=", date)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", date)
            )
        )
        if len(wages) != 1:
            raise UserError(
                self.env._(
                    "Configure one applicable regional minimum wage for this workplace "
                    "and date."
                )
            )
        return wages
