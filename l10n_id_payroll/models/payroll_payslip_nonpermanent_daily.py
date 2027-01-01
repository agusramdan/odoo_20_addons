from odoo import fields, models
from odoo.exceptions import UserError

from .pph21_payroll_payslip import _PTKP_STATUTORY_CODES


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    def _l10n_id_pph21_route_withholding(self, lines_dict):
        self.ensure_one()
        if self.l10n_id_pph21_payment_method != "daily":
            return super()._l10n_id_pph21_route_withholding(lines_dict)

        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 21 payment or due date before calculating withholding."
                )
            )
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
        profile = profile_model._get_for_employee(
            self.employee_id,
            payment_date.year,
        )
        if profile.employee_category != "non_permanent":
            raise UserError(
                self.env._(
                    "The daily PPh 21 method is only for non-permanent employees."
                )
            )
        return self._l10n_id_pph21_daily_values(lines_dict, profile)

    def _l10n_id_pph21_daily_values(self, lines_dict, profile):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 21 payment or due date before calculating withholding."
                )
            )
        idr = self.env.ref("base.IDR")
        if self.company_id.currency_id != idr:
            raise UserError(
                self.env._("PPh 21 v1 requires the paying company currency to be IDR.")
            )

        tax_period = payment_date.replace(day=1)
        tax_year = payment_date.year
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
                self.env._("PPh 21 taxable daily gross cannot be negative.")
            )

        ptkp_statutory_code = _PTKP_STATUTORY_CODES.get(profile.ptkp_code)
        if not ptkp_statutory_code:
            raise UserError(
                self.env._(
                    "The reviewed PTKP code '%(code)s' is not supported for PPh 21 "
                    "withholding.",
                    code=profile.ptkp_code,
                )
            )
        ptkp_amount = version._get_ptkp_amount(ptkp_statutory_code)

        daily_ter_lines = version.ter_line_ids.filtered(
            lambda line: line.period_type == "daily" and line.category == "daily"
        )
        daily_ter_maximum = max(daily_ter_lines.mapped("maximum_amount"))
        if taxable_gross <= daily_ter_maximum:
            ter_rate_percent = version._get_ter_rate("daily", "daily", taxable_gross)
            taxable_base = taxable_gross
            tax_amount_before_multiplier = currency.round(
                taxable_gross * ter_rate_percent / 100
            )
            calculation_method = "daily_ter"
        else:
            article17 = version._l10n_id_pph21_calculate_article17(taxable_gross / 2)
            ter_rate_percent = 0
            taxable_base = article17["taxable_base"]
            tax_amount_before_multiplier = article17["tax_due"]
            calculation_method = "article17_half"

        withholding_amount = currency.round(
            tax_amount_before_multiplier * profile.withholding_multiplier
        )
        return {
            "profile": profile,
            "version": version,
            "employer_mapping": employer_mapping,
            "tax_period": tax_period,
            "tax_year": tax_year,
            "payment_date": payment_date,
            "ptkp_code": profile.ptkp_code,
            "ptkp_amount": ptkp_amount,
            "tax_id_state": profile.tax_id_state,
            "tax_id_type": profile.tax_id_type,
            "tax_id_number": profile.tax_id_number,
            "withholding_multiplier": profile.withholding_multiplier,
            "ter_category": "daily",
            "ter_rate_percent": ter_rate_percent,
            "calculation_method": calculation_method,
            "taxable_gross": taxable_gross,
            "taxable_base": taxable_base,
            "tax_amount_before_multiplier": tax_amount_before_multiplier,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "employee_category": profile.employee_category,
            "payment_method": self.l10n_id_pph21_payment_method,
            "source_lines": source_lines,
        }

    def _l10n_id_pph21_snapshot_values(self, values):
        snapshot_values = super()._l10n_id_pph21_snapshot_values(values)
        snapshot_values.update(
            {
                "employee_category": values.get("employee_category", "permanent"),
                "payment_method": values.get("payment_method", "monthly"),
                "calculation_method": values.get("calculation_method", "monthly_ter"),
                "taxable_base": values.get("taxable_base", values["taxable_gross"]),
            }
        )
        return snapshot_values
