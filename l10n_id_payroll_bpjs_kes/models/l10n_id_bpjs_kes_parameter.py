from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_helpers import _bpjs_validate_idr_currency


class L10nIdBpjsKesParameter(models.Model):
    _name = "l10n.id.bpjs.kes.parameter"
    _description = "BPJS Kesehatan Statutory Parameters"
    _order = "date_start, id"

    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Through")
    employee_rate = fields.Float(string="Employee Rate (%)", required=True)
    employer_rate = fields.Float(string="Employer Rate (%)", required=True)
    additional_family_rate = fields.Float(
        string="Additional Family Rate (%)", required=True
    )
    currency_id = fields.Many2one("res.currency", compute="_compute_currency_id")
    wage_ceiling = fields.Monetary(required=True)
    change_reason = fields.Char(required=True)

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _valid_rates = models.Constraint(
        "CHECK (employee_rate >= 0 AND employee_rate < 'Infinity' AND employer_rate "
        ">= 0 AND employer_rate < 'Infinity' AND additional_family_rate >= 0 AND "
        "additional_family_rate < 'Infinity')",
        "BPJS Kesehatan rates must be nonnegative finite percentages.",
    )
    _valid_ceiling = models.Constraint(
        "CHECK (wage_ceiling > 0 AND wage_ceiling < 'Infinity')",
        "The BPJS Kesehatan wage ceiling must be a positive finite amount.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist (daterange(date_start, date_end, '[]') WITH &&)",
        "Only one BPJS Kesehatan statutory parameter set can apply on a given date.",
    )

    def _compute_currency_id(self):
        self.currency_id = self.env.ref("base.IDR")

    def _check_currency_values(self, values):
        _bpjs_validate_idr_currency(
            self.env,
            values,
            "BPJS Kesehatan statutory ceilings must be denominated in IDR.",
        )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            self._check_currency_values(values)
            if not values.get("change_reason", "").strip():
                raise ValidationError(
                    self.env._(
                        "Enter a reason for creating shared BPJS Kesehatan statutory "
                        "parameters."
                    )
                )
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._create_change_audit([{} for record in records])
        return records

    def write(self, values):
        self.check_access("write")
        self._check_currency_values(values)
        fields_to_audit = {
            "date_start",
            "date_end",
            "employee_rate",
            "employer_rate",
            "additional_family_rate",
            "wage_ceiling",
        }
        changed = fields_to_audit.intersection(values)
        if not changed:
            return super().write(values)
        reason = values.get("change_reason", "").strip()
        if not reason:
            raise ValidationError(
                self.env._(
                    "Enter a reason for changing shared BPJS Kesehatan statutory "
                    "parameters."
                )
            )
        previous = [
            {
                "employee_rate": record.employee_rate,
                "employer_rate": record.employer_rate,
                "additional_family_rate": record.additional_family_rate,
                "wage_ceiling": record.wage_ceiling,
            }
            for record in self
        ]
        result = super().write(values)
        self._create_change_audit(previous)
        return result

    def _create_change_audit(self, previous_values):
        rows = []
        for parameter, previous in zip(self, previous_values, strict=False):
            rows.append(
                {
                    "parameter_id": parameter.id,
                    "employee_rate_before": previous.get("employee_rate"),
                    "employer_rate_before": previous.get("employer_rate"),
                    "additional_family_rate_before": previous.get(
                        "additional_family_rate"
                    ),
                    "wage_ceiling_before": previous.get("wage_ceiling"),
                    "employee_rate_after": parameter.employee_rate,
                    "employer_rate_after": parameter.employer_rate,
                    "additional_family_rate_after": parameter.additional_family_rate,
                    "wage_ceiling_after": parameter.wage_ceiling,
                    "changed_by_id": self.env.user.id,
                    "changed_at": self.env.cr.now(),
                    "change_reason": parameter.change_reason,
                }
            )
        # Managers can read audit entries but can create them only through a validated
        # parameter change.
        self.env["l10n.id.bpjs.kes.parameter.audit"].sudo().create(rows)

    @api.model
    def _get_for_period(self, date_start, date_end):
        parameters = self.search(
            fields.Domain("date_start", "<=", date_end)
            & (
                fields.Domain("date_end", "=", False)
                | fields.Domain("date_end", ">=", date_start)
            )
        )
        if not parameters:
            raise UserError(
                self.env._(
                    "Configure BPJS Kesehatan rates and ceiling for this contribution "
                    "month."
                )
            )
        if len(parameters) > 1:
            raise UserError(
                self.env._(
                    "BPJS Kesehatan statutory parameters change during this "
                    "contribution month; review the period before calculating payroll."
                )
            )
        parameter = parameters
        if parameter.date_start > date_start or (
            parameter.date_end and parameter.date_end < date_end
        ):
            raise UserError(
                self.env._(
                    "BPJS Kesehatan statutory parameters do not cover the full "
                    "contribution month."
                )
            )
        return parameter

    @api.ondelete(at_uninstall=False)
    def _prevent_parameter_deletion(self):
        raise UserError(
            self.env._("BPJS Kesehatan statutory parameter history cannot be deleted.")
        )
