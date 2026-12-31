import re
from decimal import Decimal

from odoo import models


class Pph21CalculationSnapshotBp21(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot"

    def _bp21_errors(self):
        self.ensure_one()
        errors = []
        if self.employee_category != "non_permanent":
            errors.append(self.env._("BP21 only supports non-permanent employees."))
        if (
            self.tax_id_state != "valid"
            or self.tax_id_type not in ("nik", "npwp")
            or not re.fullmatch(r"(?!0{16})[0-9]{16}", self.tax_id_number or "")
        ):
            errors.append(self.env._("Invalid recipient NIK/NPWP"))
        recipient_nitku = self.bp21_recipient_nitku or ""
        if not self.bp21_recipient_nitku_reviewed:
            errors.append(self.env._("Recipient NITKU is not reviewed"))
        if not (self.bp21_recipient_nitku_source or "").strip():
            errors.append(self.env._("Recipient NITKU source record is missing"))
        if (
            not re.fullmatch(r"[0-9]{22}", recipient_nitku)
            or not recipient_nitku.startswith(self.tax_id_number or "")
        ):
            errors.append(self.env._("Invalid recipient NITKU"))
        if not re.fullmatch(r"(?!0{16})[0-9]{16}", self.employer_npwp or ""):
            errors.append(self.env._("Invalid payer NPWP"))
        if (
            not re.fullmatch(r"[0-9]{22}", self.nitku or "")
            or not self.nitku.startswith(self.employer_npwp or "")
        ):
            errors.append(self.env._("Invalid payer NITKU"))
        if (
            self.tax_year != self.tax_period.year
            or self.tax_period != self.payment_date.replace(day=1)
            or not self.tax_subject_start_date <= self.payment_date
            <= self.tax_subject_end_date
        ):
            errors.append(self.env._("Invalid tax period or payment date"))
        if (
            self.currency_id != self.env.ref("base.IDR")
            or not re.fullmatch(r"TK/[0-3]|K/[0-3]", self.ptkp_code or "")
            or not self.taxable_gross.is_integer()
            or self.taxable_gross <= 0
            or self.withholding_multiplier != 1
            or self.withholding_amount != self.tax_amount_before_multiplier
            or self.result_amount != -self.withholding_amount
        ):
            errors.append(self.env._("Invalid PTKP, gross, currency or withholding"))
        if self.payment_method not in (
            "monthly",
            "daily",
            "weekly",
            "unit",
            "job_completion",
        ):
            errors.append(self.env._("Unsupported BP21 payment method"))
        elif self.payment_method == "monthly":
            if self.calculation_method != "monthly_ter":
                errors.append(self.env._("Unsupported monthly BP21 calculation"))
        elif self.calculation_method not in ("daily_ter", "article17_half"):
            errors.append(self.env._("Unsupported non-monthly BP21 calculation"))
        if self.payment_method in ("weekly", "unit", "job_completion"):
            if not self.workdays or self.workdays <= 0:
                errors.append(self.env._("Invalid non-monthly payment workdays"))
            elif self.average_daily_gross != self.currency_id.round(
                self.taxable_gross / self.workdays
            ):
                errors.append(self.env._("Invalid non-monthly payment context"))
        if self.calculation_method in ("monthly_ter", "daily_ter"):
            if (
                not 0 <= self.ter_rate_percent <= 35
                or self.withholding_amount != self.currency_id.round(
                    self.taxable_gross * self.ter_rate_percent / 100
                )
            ):
                errors.append(self.env._("Invalid TER rate or withholding"))
        if self.calculation_method == "article17_half" and (
            self.payment_method == "monthly" or self.ter_rate_percent != 0
        ):
            errors.append(self.env._("Unsupported Article 17 BP21 result"))
        return errors

    def _bp21_tax_object_code(self):
        self.ensure_one()
        if self.payment_method == "monthly":
            return "21-100-35"
        daily_gross = Decimal(
            str(
                self.average_daily_gross
                if self.payment_method in ("weekly", "unit", "job_completion")
                else self.taxable_gross
            )
        )
        return "21-100-24" if daily_gross <= Decimal("2500000") else "21-100-30"
