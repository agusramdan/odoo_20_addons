import math

from odoo import fields, models
from odoo.exceptions import UserError


class PayrollPayslipWeekly(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_pph21_workdays = fields.Integer(
        string="PPh 21 Workdays",
        copy=True,
        help="Number of workdays for this weekly, unit-based, or job-completion "
        "payment.",
    )

    def write(self, values):
        if "l10n_id_pph21_workdays" in values and self.filtered(
            lambda payslip: (
                payslip.state == "done" and payslip.l10n_id_pph21_snapshot_ids
            )
        ):
            raise UserError(
                self.env._("A confirmed PPh 21 calculation cannot change its workdays.")
            )
        return super().write(values)

    def _l10n_id_pph21_route_withholding(self, lines_dict):
        self.ensure_one()
        if self.l10n_id_pph21_payment_method in ("weekly", "unit", "job_completion"):
            return self._l10n_id_pph21_weekly_ter_values(lines_dict)
        return super()._l10n_id_pph21_route_withholding(lines_dict)

    def _l10n_id_pph21_weekly_ter_values(self, lines_dict):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 21 payment or due date before calculating withholding."
                )
            )
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        profile_model = self.env["l10n.id.payroll.pph21.employee.profile"]
        profiles = profile_model.search(
            [
                ("employee_id", "=", self.employee_id.id),
                ("tax_year", "=", payment_date.year),
            ],
            limit=2,
        )
        if len(profiles) == 1 and profiles.residency_scope == "non_resident":
            profile = profile_model._get_for_pph26_employee(
                self.employee_id, payment_date
            )
            classification, employer_mapping = (
                self._l10n_id_pph26_recipient_classification(profile, payment_date)
            )
            return self._l10n_id_pph26_withholding_values(
                lines_dict, profile, classification, employer_mapping
            )

        if self.l10n_id_pph21_workdays <= 0:
            raise UserError(
                self.env._(
                    "Enter a positive number of workdays for this PPh 21 payment."
                )
            )

        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 21 v1 requires the paying company currency to be IDR.")
            )

        tax_period = payment_date.replace(day=1)
        tax_year = payment_date.year
        profile = profile_model._get_for_employee(
            self.employee_id,
            tax_year,
        )
        if profile.employee_category != "non_permanent":
            raise UserError(
                self.env._(
                    "Weekly, unit-based, and job-completion PPh 21 payments require a "
                    "non-permanent employee."
                )
            )
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            tax_year
        )
        employer_mapping = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(
            self.company_id,
            payment_date,
            payment_date,
        )
        source_lines, taxable_gross = self._l10n_id_pph21_source_line_values(lines_dict)
        currency = self.company_id.currency_id
        if currency.compare_amounts(taxable_gross, 0) < 0:
            raise UserError(
                self.env._("PPh 21 taxable payment gross cannot be negative.")
            )

        average_daily_gross = taxable_gross / self.l10n_id_pph21_workdays
        calculation_method = "daily_ter"
        taxable_base = average_daily_gross
        rate_percent = 0
        if average_daily_gross <= 2_500_000:
            rate_percent = version._get_ter_rate(
                "daily", "daily", math.ceil(average_daily_gross)
            )
            amount_before_multiplier = currency.round(
                average_daily_gross * rate_percent / 100 * self.l10n_id_pph21_workdays
            )
        else:
            article17_values = version._l10n_id_pph21_calculate_article17(
                taxable_gross / 2
            )
            calculation_method = "article17_half"
            taxable_base = article17_values["taxable_base"]
            amount_before_multiplier = currency.round(article17_values["tax_due"])

        withholding_multiplier = profile.withholding_multiplier
        withholding_amount = currency.round(
            amount_before_multiplier * withholding_multiplier
        )
        ptkp_code = profile.ptkp_code.lower().replace("/", "_")
        return {
            "profile": profile,
            "version": version,
            "employer_mapping": employer_mapping,
            "tax_period": tax_period,
            "tax_year": tax_year,
            "payment_date": payment_date,
            "ptkp_code": profile.ptkp_code,
            "ptkp_amount": version._get_ptkp_amount(ptkp_code),
            "tax_id_state": profile.tax_id_state,
            "tax_id_type": profile.tax_id_type,
            "tax_id_number": profile.tax_id_number,
            "withholding_multiplier": withholding_multiplier,
            "employee_category": profile.employee_category,
            "payment_method": self.l10n_id_pph21_payment_method,
            "calculation_method": calculation_method,
            "ter_category": "daily",
            "ter_rate_percent": rate_percent,
            "taxable_gross": taxable_gross,
            "taxable_base": taxable_base,
            "average_daily_gross": average_daily_gross,
            "workdays": self.l10n_id_pph21_workdays,
            "tax_amount_before_multiplier": amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "source_lines": source_lines,
        }

    def _l10n_id_pph21_snapshot_values(self, values):
        snapshot_values = super()._l10n_id_pph21_snapshot_values(values)
        if values.get("payment_method") in ("weekly", "unit", "job_completion"):
            snapshot_values.update(
                {
                    "workdays": values["workdays"],
                    "average_daily_gross": values["average_daily_gross"],
                }
            )
        return snapshot_values
