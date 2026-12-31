from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrVersion(models.Model):
    _inherit = "hr.version"

    l10n_id_wage_basis = fields.Selection(
        selection=[
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("hourly", "Hourly"),
            ("unit_result", "Unit/Result"),
        ],
        string="Payroll Wage Basis",
        default="monthly",
        required=True,
        groups="hr.group_hr_manager",
        tracking=True,
        help="Choose how the agreed wage is paid for this contract period. "
        "The Wage field remains the full monthly basic wage; a selected daily, "
        "hourly, or unit/result rate is stored separately.",
        copy=True,
    )
    l10n_id_daily_wage = fields.Monetary(
        string="Daily Wage",
        currency_field="currency_id",
        groups="hr.group_hr_manager",
        tracking=True,
        help="Agreed amount payable for each paid workday when the daily basis "
        "is selected.",
        copy=True,
    )
    l10n_id_hourly_wage = fields.Monetary(
        string="Hourly Wage",
        currency_field="currency_id",
        groups="hr.group_hr_manager",
        tracking=True,
        help="Agreed amount payable for each supported regular work hour when "
        "the hourly basis is selected.",
        copy=True,
    )

    l10n_id_unit_result_label = fields.Char(
        string="Unit/Result Label",
        groups="hr.group_hr_manager",
        tracking=True,
        help="Name of the agreed output unit or result used to calculate "
        "unit/result wages.",
        copy=True,
    )
    l10n_id_unit_result_wage = fields.Monetary(
        string="Rate per Unit/Result",
        currency_field="currency_id",
        groups="hr.group_hr_manager",
        tracking=True,
        help="Agreed amount payable for each supported output unit or result.",
        copy=True,
    )

    l10n_id_fixed_allowance_ids = fields.One2many(
        "l10n.id.payroll.fixed.allowance",
        "version_id",
        string="Fixed Allowance Entitlements",
        help="Full monthly entitlements before proration. The wage is the basic wage, "
        "excluding these allowances.",
        copy=True,
        groups="hr.group_hr_manager",
    )
    l10n_id_fixed_allowance_total = fields.Monetary(
        string="Full Monthly Fixed Allowances",
        compute="_compute_l10n_id_fixed_allowance_total",
        groups="hr.group_hr_manager",
    )

    @api.constrains(
        "l10n_id_wage_basis",
        "l10n_id_daily_wage",
        "l10n_id_hourly_wage",
        "l10n_id_unit_result_label",
        "l10n_id_unit_result_wage",
    )
    def _check_l10n_id_wage_basis_amounts(self):
        for version in self:
            if (
                version.l10n_id_wage_basis == "daily"
                and version.currency_id.compare_amounts(
                    version.l10n_id_daily_wage,
                    0,
                ) <= 0
            ):
                raise ValidationError(
                    self.env._(
                        "A positive daily wage is required for the daily wage basis."
                    )
                )
            if (
                version.l10n_id_wage_basis == "hourly"
                and version.currency_id.compare_amounts(
                    version.l10n_id_hourly_wage,
                    0,
                )
                <= 0
            ):
                raise ValidationError(
                    self.env._(
                        "A positive hourly wage is required for the hourly wage "
                        "basis."
                    )
                )

            if version.l10n_id_wage_basis == "unit_result":
                if not (version.l10n_id_unit_result_label or "").strip():
                    raise ValidationError(
                        self.env._(
                            "A unit/result label is required for the unit/result "
                            "wage basis."
                        )
                    )
                if version.currency_id.compare_amounts(
                    version.l10n_id_unit_result_wage,
                    0,
                ) <= 0:
                    raise ValidationError(
                        self.env._(
                            "A positive unit/result rate is required for the "
                            "unit/result wage basis."
                        )
                    )

    @api.depends(
        "wage",
        "l10n_id_fixed_allowance_ids.amount_type",
        "l10n_id_fixed_allowance_ids.amount",
        "l10n_id_fixed_allowance_ids.percentage",
    )
    def _compute_l10n_id_fixed_allowance_total(self):
        for version in self:
            readable_version = version.sudo(False)
            readable_version.check_access("read")
            if readable_version.employee_id:
                readable_version.employee_id.check_access("read")
            version.l10n_id_fixed_allowance_total = sum(
                version.l10n_id_fixed_allowance_ids.mapped("monthly_amount")
            )
