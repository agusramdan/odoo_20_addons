from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_helpers import _bpjs_validate_idr_currency


class L10nIdBpjsKesFloorPolicy(models.Model):
    _name = "l10n.id.bpjs.kes.floor.policy"
    _description = "BPJS Kesehatan Wage Floor Policy"
    _order = "company_id, date_start, id"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    floor_type = fields.Selection(
        [
            ("regional", "Selected UMP or UMK"),
            ("micro_small", "Micro or small employer floor"),
        ],
        required=True,
    )
    currency_id = fields.Many2one("res.currency", compute="_compute_currency_id")
    micro_small_floor_amount = fields.Monetary(string="Micro or Small Employer Floor")
    micro_small_floor_confirmed = fields.Boolean(string="Floor Amount Confirmed")
    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Through")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _nonnegative_floor = models.Constraint(
        "CHECK (micro_small_floor_amount >= 0 AND micro_small_floor_amount < "
        "'Infinity')",
        "The micro or small employer floor must be a nonnegative finite amount.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "Only one BPJS Kesehatan wage floor policy can apply to a company on a given "
        "date.",
    )

    def _compute_currency_id(self):
        self.currency_id = self.env.ref("base.IDR")

    @api.constrains("floor_type", "micro_small_floor_confirmed")
    def _check_floor_confirmation(self):
        for policy in self:
            if (
                policy.floor_type == "micro_small"
                and not policy.micro_small_floor_confirmed
            ):
                raise ValidationError(
                    self.env._(
                        "Confirm the micro or small employer floor, including when its "
                        "amount is zero."
                    )
                )

    def _check_currency_values(self, values):
        _bpjs_validate_idr_currency(
            self.env, values, "BPJS Kesehatan wage floors must be denominated in IDR."
        )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            self._check_currency_values(values)
        return vals_list

    def write(self, values):
        self.check_access("write")
        self._check_currency_values(values)
        return super().write(values)

    @api.model
    def _get_for_period(self, company, date_start, date_end):
        policies = self.search(
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("date_start", "<=", date_end)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", date_start)
            )
        )
        if not policies:
            raise UserError(
                self.env._(
                    "Configure a BPJS Kesehatan wage floor policy for this company and "
                    "contribution month."
                )
            )
        if len(policies) > 1:
            raise UserError(
                self.env._(
                    "The BPJS Kesehatan wage floor policy changes during this "
                    "contribution month; review the period before calculating payroll."
                )
            )
        policy = policies
        if policy.date_start > date_start or (
            policy.date_end and policy.date_end < date_end
        ):
            raise UserError(
                self.env._(
                    "The BPJS Kesehatan wage floor policy does not cover the full "
                    "contribution month."
                )
            )
        if (
            policy.floor_type == "micro_small"
            and not policy.micro_small_floor_confirmed
        ):
            raise UserError(
                self.env._(
                    "Confirm the micro or small employer floor before calculating BPJS "
                    "Kesehatan."
                )
            )
        return policy
