from odoo import api, fields, models
from odoo.exceptions import ValidationError


class HrVersion(models.Model):
    _inherit = "hr.version"

    l10n_id_bpjs_ket_wage_frequency = fields.Selection(
        [("monthly", "Monthly"), ("daily", "Daily"), ("hourly", "Hourly")],
        string="BPJS Ketenagakerjaan Wage Frequency",
        required=True,
        default="monthly",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_monthly_basic_wage = fields.Monetary(
        string="BPJS Ketenagakerjaan Reviewed Monthly Basic Wage",
        currency_field="currency_id",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_monthly_wage_confirmed = fields.Boolean(
        string="BPJS Ketenagakerjaan Monthly Basic Wage Confirmed",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_no_fixed_allowances_confirmed = fields.Boolean(
        string="No Fixed Allowances Confirmed",
        copy=False,
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_wage_reviewed = fields.Boolean(
        string="BPJS Ketenagakerjaan Wage Reviewed",
        copy=False,
        groups="hr.group_hr_user,payroll.group_payroll_user",
        help=(
            "Confirms the monthly basic wage and every full monthly fixed allowance "
            "entitlement, "
            "including that there are no fixed allowances."
        ),
    )
    l10n_id_bpjs_ket_has_fixed_allowances = fields.Boolean(
        compute="_compute_l10n_id_bpjs_ket_allowance_totals",
        compute_sudo=True,
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_fixed_allowance_total = fields.Monetary(
        string="BPJS Monthly Fixed Allowances",
        compute="_compute_l10n_id_bpjs_ket_allowance_totals",
        compute_sudo=True,
        currency_field="currency_id",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )
    l10n_id_bpjs_ket_reviewed_contribution_wage = fields.Monetary(
        string="Reviewed BPJS Contribution Wage",
        compute="_compute_l10n_id_bpjs_ket_allowance_totals",
        compute_sudo=True,
        currency_field="currency_id",
        groups="hr.group_hr_user,payroll.group_payroll_user",
    )

    _nonnegative_monthly_basic_wage = models.Constraint(
        "CHECK (l10n_id_bpjs_ket_monthly_basic_wage >= 0 AND "
        "l10n_id_bpjs_ket_monthly_basic_wage < 'Infinity')",
        "The reviewed monthly basic wage must be a nonnegative finite amount.",
    )

    @api.depends(
        "wage",
        "l10n_id_fixed_allowance_ids.amount_type",
        "l10n_id_fixed_allowance_ids.amount",
        "l10n_id_fixed_allowance_ids.percentage",
        "l10n_id_bpjs_ket_wage_frequency",
        "l10n_id_bpjs_ket_monthly_basic_wage",
        "l10n_id_bpjs_ket_monthly_wage_confirmed",
    )
    def _compute_l10n_id_bpjs_ket_allowance_totals(self):
        # HR and payroll users may review these totals without reading allowance lines
        # directly.
        for version in self:
            basic_wage = version.wage
            if version.l10n_id_bpjs_ket_wage_frequency != "monthly":
                basic_wage = (
                    version.l10n_id_bpjs_ket_monthly_basic_wage
                    if version.l10n_id_bpjs_ket_monthly_wage_confirmed
                    else 0.0
                )
            allowances = version.l10n_id_fixed_allowance_ids
            allowance_total = sum(
                allowance.amount
                if allowance.amount_type == "fixed"
                else basic_wage * allowance.percentage / 100
                for allowance in allowances
            )
            version.l10n_id_bpjs_ket_has_fixed_allowances = bool(allowances)
            version.l10n_id_bpjs_ket_fixed_allowance_total = allowance_total
            version.l10n_id_bpjs_ket_reviewed_contribution_wage = (
                basic_wage + allowance_total
            )

    @api.constrains(
        "l10n_id_bpjs_ket_wage_frequency",
        "l10n_id_bpjs_ket_monthly_basic_wage",
        "l10n_id_bpjs_ket_monthly_wage_confirmed",
        "l10n_id_bpjs_ket_no_fixed_allowances_confirmed",
        "l10n_id_bpjs_ket_wage_reviewed",
        "l10n_id_fixed_allowance_ids",
    )
    def _check_bpjs_ket_wage_review(self):
        for version in self.filtered("l10n_id_bpjs_ket_wage_reviewed"):
            if (
                version.l10n_id_bpjs_ket_wage_frequency != "monthly"
                and not version.l10n_id_bpjs_ket_monthly_wage_confirmed
            ):
                raise ValidationError(
                    self.env._(
                        "Confirm a reviewed monthly basic wage for a daily or hourly "
                        "worker."
                    )
                )
            if (
                not version.l10n_id_bpjs_ket_has_fixed_allowances
                and not version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed
            ):
                raise ValidationError(
                    self.env._(
                        "Confirm explicitly that the employee has no fixed monthly "
                        "allowances."
                    )
                )

    def write(self, values):
        result = super().write(values)
        wage_inputs = {
            "wage",
            "l10n_id_fixed_allowance_ids",
            "l10n_id_bpjs_ket_wage_frequency",
            "l10n_id_bpjs_ket_monthly_basic_wage",
            "l10n_id_bpjs_ket_monthly_wage_confirmed",
        }
        if wage_inputs.intersection(values):
            # A fresh review is required after contribution wage inputs change.
            reset_values = {"l10n_id_bpjs_ket_wage_reviewed": False}
            if "l10n_id_fixed_allowance_ids" in values:
                reset_values["l10n_id_bpjs_ket_no_fixed_allowances_confirmed"] = False
            super().write(reset_values)
        return result
