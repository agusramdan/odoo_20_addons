import math

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .bpjs_ket_helpers import _validate_non_overlapping_periods


class L10nIdBpjsKetParameter(models.Model):
    _name = "l10n.id.bpjs.ket.parameter"
    _description = "BPJS Ketenagakerjaan Statutory Parameters"
    _order = "date_start desc, id desc"

    date_start = fields.Date(
        string="Effective From", required=True, default=fields.Date.context_today
    )
    date_end = fields.Date(string="Effective Through")
    jht_employee_rate = fields.Float(
        string="JHT Employee Rate (%)", required=True, default=2.0
    )
    jht_employer_rate = fields.Float(
        string="JHT Employer Rate (%)", required=True, default=3.7
    )
    jkk_standard_rate_class_1 = fields.Float(
        string="Standard JKK Class 1 (%)", required=True, default=0.24
    )
    jkk_standard_rate_class_2 = fields.Float(
        string="Standard JKK Class 2 (%)", required=True, default=0.54
    )
    jkk_standard_rate_class_3 = fields.Float(
        string="Standard JKK Class 3 (%)", required=True, default=0.89
    )
    jkk_standard_rate_class_4 = fields.Float(
        string="Standard JKK Class 4 (%)", required=True, default=1.27
    )
    jkk_standard_rate_class_5 = fields.Float(
        string="Standard JKK Class 5 (%)", required=True, default=1.74
    )
    jkk_jkp_rate_class_1 = fields.Float(
        string="JKP JKK Class 1 (%)", required=True, default=0.10
    )
    jkk_jkp_rate_class_2 = fields.Float(
        string="JKP JKK Class 2 (%)", required=True, default=0.40
    )
    jkk_jkp_rate_class_3 = fields.Float(
        string="JKP JKK Class 3 (%)", required=True, default=0.75
    )
    jkk_jkp_rate_class_4 = fields.Float(
        string="JKP JKK Class 4 (%)", required=True, default=1.13
    )
    jkk_jkp_rate_class_5 = fields.Float(
        string="JKP JKK Class 5 (%)", required=True, default=1.60
    )
    jkm_standard_rate = fields.Float(
        string="Standard JKM Rate (%)", required=True, default=0.30
    )
    jkm_jkp_rate = fields.Float(string="JKP JKM Rate (%)", required=True, default=0.20)
    jp_employee_rate = fields.Float(
        string="JP Employee Rate (%)", required=True, default=1.0
    )
    jp_employer_rate = fields.Float(
        string="JP Employer Rate (%)", required=True, default=2.0
    )
    currency_id = fields.Many2one("res.currency", compute="_compute_currency_id")
    jp_wage_ceiling = fields.Monetary(string="JP Wage Ceiling", required=True)
    change_reason = fields.Char(required=True)
    audit_ids = fields.One2many(
        "l10n.id.bpjs.ket.parameter.audit", "parameter_id", readonly=True
    )

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The effective end date cannot be earlier than the start date.",
    )
    _valid_rates = models.Constraint(
        "CHECK ("
        "jht_employee_rate >= 0 AND jht_employee_rate < 'Infinity' AND "
        "jht_employer_rate >= 0 AND jht_employer_rate < 'Infinity' AND "
        "jkk_standard_rate_class_1 >= 0 AND jkk_standard_rate_class_1 < 'Infinity' AND "
        "jkk_standard_rate_class_2 >= 0 AND jkk_standard_rate_class_2 < 'Infinity' AND "
        "jkk_standard_rate_class_3 >= 0 AND jkk_standard_rate_class_3 < 'Infinity' AND "
        "jkk_standard_rate_class_4 >= 0 AND jkk_standard_rate_class_4 < 'Infinity' AND "
        "jkk_standard_rate_class_5 >= 0 AND jkk_standard_rate_class_5 < 'Infinity' AND "
        "jkk_jkp_rate_class_1 >= 0 AND jkk_jkp_rate_class_1 < 'Infinity' AND "
        "jkk_jkp_rate_class_2 >= 0 AND jkk_jkp_rate_class_2 < 'Infinity' AND "
        "jkk_jkp_rate_class_3 >= 0 AND jkk_jkp_rate_class_3 < 'Infinity' AND "
        "jkk_jkp_rate_class_4 >= 0 AND jkk_jkp_rate_class_4 < 'Infinity' AND "
        "jkk_jkp_rate_class_5 >= 0 AND jkk_jkp_rate_class_5 < 'Infinity' AND "
        "jkm_standard_rate >= 0 AND jkm_standard_rate < 'Infinity' AND "
        "jkm_jkp_rate >= 0 AND jkm_jkp_rate < 'Infinity' AND "
        "jp_employee_rate >= 0 AND jp_employee_rate < 'Infinity' AND "
        "jp_employer_rate >= 0 AND jp_employer_rate < 'Infinity')",
        "BPJS Ketenagakerjaan contribution rates must be nonnegative finite "
        "percentages.",
    )
    _valid_ceiling = models.Constraint(
        "CHECK (jp_wage_ceiling > 0 AND jp_wage_ceiling < 'Infinity')",
        "The JP wage ceiling must be a positive finite amount.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist (daterange(date_start, date_end, '[]') WITH &&)",
        "Only one BPJS Ketenagakerjaan statutory parameter set can apply on a given "
        "date.",
    )

    _rate_fields = (
        "jht_employee_rate",
        "jht_employer_rate",
        "jkk_standard_rate_class_1",
        "jkk_standard_rate_class_2",
        "jkk_standard_rate_class_3",
        "jkk_standard_rate_class_4",
        "jkk_standard_rate_class_5",
        "jkk_jkp_rate_class_1",
        "jkk_jkp_rate_class_2",
        "jkk_jkp_rate_class_3",
        "jkk_jkp_rate_class_4",
        "jkk_jkp_rate_class_5",
        "jkm_standard_rate",
        "jkm_jkp_rate",
        "jp_employee_rate",
        "jp_employer_rate",
    )
    _audited_fields = set(_rate_fields) | {"date_start", "date_end", "jp_wage_ceiling"}

    def _compute_currency_id(self):
        self.currency_id = self.env.ref("base.IDR")

    def _validate_values(self, values_list):
        for values in values_list:
            if any(
                not math.isfinite(float(values[field_name]))
                or float(values[field_name]) < 0
                for field_name in self._rate_fields
            ):
                raise ValidationError(
                    self.env._(
                        "BPJS Ketenagakerjaan contribution rates must be nonnegative "
                        "finite percentages."
                    )
                )
            ceiling = float(values["jp_wage_ceiling"])
            if not math.isfinite(ceiling) or ceiling <= 0:
                raise ValidationError(
                    self.env._("The JP wage ceiling must be a positive finite amount.")
                )
            if not (values.get("change_reason") or "").strip():
                raise ValidationError(
                    self.env._(
                        "Enter a reason for creating shared BPJS Ketenagakerjaan "
                        "statutory parameters."
                    )
                )

    def _validate_candidate_periods(self, candidates, excluded_ids=()):
        _validate_non_overlapping_periods(self, candidates, excluded_ids)

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        self._validate_values(vals_list)
        self._validate_candidate_periods(vals_list)
        return vals_list

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)
        records._create_change_audit({})
        return records

    def write(self, values):
        self.check_access("write")
        changed_fields = self._audited_fields.intersection(values)
        if not changed_fields:
            if "change_reason" in values:
                raise ValidationError(
                    self.env._("Change a statutory value together with its reason.")
                )
            return super().write(values)
        if not (values.get("change_reason") or "").strip():
            raise ValidationError(
                self.env._(
                    "Enter a reason for changing shared BPJS Ketenagakerjaan statutory "
                    "parameters."
                )
            )
        if changed_fields.intersection({"date_start", "date_end"}):
            self._validate_candidate_periods(
                [
                    {
                        "date_start": values.get("date_start", record.date_start),
                        "date_end": values.get("date_end", record.date_end),
                    }
                    for record in self
                ],
                excluded_ids=self.ids,
            )
        projected = [
            {
                **{
                    field_name: values.get(field_name, record[field_name])
                    for field_name in self._rate_fields
                },
                "jp_wage_ceiling": values.get(
                    "jp_wage_ceiling", record.jp_wage_ceiling
                ),
                "change_reason": values["change_reason"],
            }
            for record in self
        ]
        self._validate_values(projected)
        before_values = {record.id: record._get_parameter_snapshot() for record in self}
        result = super().write(values)
        self._create_change_audit(before_values)
        return result

    def _get_parameter_snapshot(self):
        self.ensure_one()
        values = {field_name: self[field_name] for field_name in self._rate_fields}
        values.update(
            {
                "date_start": fields.Date.to_string(self.date_start),
                "date_end": fields.Date.to_string(self.date_end)
                if self.date_end
                else False,
                "jp_wage_ceiling": self.jp_wage_ceiling,
            }
        )
        return values

    def _create_change_audit(self, before_values):
        # Audit rows are read-only by ACL and can only be created after parameter
        # validation.
        self.env["l10n.id.bpjs.ket.parameter.audit"].sudo().create(
            [
                {
                    "parameter_id": parameter.id,
                    "changed_by_id": self.env.user.id,
                    "changed_at": self.env.cr.now(),
                    "change_reason": parameter.change_reason,
                    "before_values": before_values.get(parameter.id, {}),
                    "after_values": parameter._get_parameter_snapshot(),
                }
                for parameter in self
            ]
        )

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
                    "Configure BPJS Ketenagakerjaan statutory parameters for this "
                    "contribution month."
                )
            )
        if len(parameters) > 1:
            raise UserError(
                self.env._(
                    "BPJS Ketenagakerjaan statutory parameters change during this "
                    "contribution month; "
                    "review the period before payroll."
                )
            )
        parameter = parameters
        if parameter.date_start > date_start or (
            parameter.date_end and parameter.date_end < date_end
        ):
            raise UserError(
                self.env._(
                    "BPJS Ketenagakerjaan statutory parameters do not cover the full "
                    "contribution month."
                )
            )
        return parameter

    @api.ondelete(at_uninstall=False)
    def _prevent_parameter_deletion(self):
        raise UserError(
            self.env._(
                "BPJS Ketenagakerjaan statutory parameter history cannot be deleted."
            )
        )
