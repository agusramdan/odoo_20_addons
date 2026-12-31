from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrVersion(models.Model):
    _inherit = "hr.version"

    l10n_id_fixed_allowance_total = fields.Monetary(
        compute_sudo=True, groups="hr.group_hr_manager,payroll.group_payroll_user"
    )
    l10n_id_bpjs_kes_wage_frequency = fields.Selection(
        [("monthly", "Monthly"), ("daily", "Daily"), ("hourly", "Hourly")],
        string="BPJS Wage Frequency",
        required=True,
        default="monthly",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_kes_monthly_basic_wage = fields.Monetary(
        string="Reviewed Monthly Basic Wage",
        currency_field="currency_id",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_kes_monthly_wage_confirmed = fields.Boolean(
        string="Monthly Basic Wage Confirmed",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_kes_wage_reviewed = fields.Boolean(
        string="BPJS Wage and Fixed Allowances Reviewed",
        copy=False,
        groups="hr.group_hr_user,payroll.group_payroll_user",
        help="Confirms the monthly basic wage and all fixed allowance entitlements, "
        "including that there are no fixed allowances.",
    )

    _nonnegative_monthly_basic_wage = models.Constraint(
        "CHECK (l10n_id_bpjs_kes_monthly_basic_wage >= 0 AND "
        "l10n_id_bpjs_kes_monthly_basic_wage < 'Infinity')",
        "The reviewed monthly basic wage must be a nonnegative finite amount.",
    )

    @api.depends(
        "wage",
        "l10n_id_fixed_allowance_ids.amount_type",
        "l10n_id_fixed_allowance_ids.amount",
        "l10n_id_fixed_allowance_ids.percentage",
        "l10n_id_fixed_allowance_ids.monthly_amount",
        "l10n_id_bpjs_kes_wage_frequency",
        "l10n_id_bpjs_kes_monthly_basic_wage",
        "l10n_id_bpjs_kes_monthly_wage_confirmed",
    )
    def _compute_l10n_id_fixed_allowance_total(self):
        super()._compute_l10n_id_fixed_allowance_total()

    @api.constrains(
        "l10n_id_bpjs_kes_wage_frequency",
        "l10n_id_bpjs_kes_monthly_wage_confirmed",
    )
    def _check_monthly_wage_confirmation(self):
        for version in self:
            if (
                version.l10n_id_bpjs_kes_wage_frequency != "monthly"
                and not version.l10n_id_bpjs_kes_monthly_wage_confirmed
            ):
                raise ValidationError(
                    self.env._(
                        "Confirm a monthly basic wage for an hourly or daily worker "
                        "before reviewing BPJS wages."
                    )
                )

    def write(self, values):
        result = super().write(values)
        wage_inputs = {
            "wage",
            "work_location_id",
            "l10n_id_fixed_allowance_ids",
            "l10n_id_bpjs_kes_wage_frequency",
            "l10n_id_bpjs_kes_monthly_basic_wage",
            "l10n_id_bpjs_kes_monthly_wage_confirmed",
        }
        if wage_inputs.intersection(values):
            super().write({"l10n_id_bpjs_kes_wage_reviewed": False})
        return result
