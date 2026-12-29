import re

from odoo import fields, models


class Pph21CalculationSnapshot(models.Model):
    _inherit = "l10n.id.payroll.pph21.calculation.snapshot"

    bpmp_position = fields.Char(string="BPMP Position", readonly=True)

    def _bpmp_errors(self):
        self.ensure_one()
        errors = []
        if (
            self.tax_id_state != "valid"
            or self.tax_id_type not in ("nik", "npwp")
            or not re.fullmatch(r"(?!0{16})[0-9]{16}", self.tax_id_number or "")
        ):
            errors.append(self.env._("Invalid recipient NIK/NPWP"))
        if not re.fullmatch(r"(?!0{16})[0-9]{16}", self.employer_npwp or ""):
            errors.append(self.env._("Invalid payer NPWP"))
        if not re.fullmatch(r"[0-9]{22}", self.nitku or "") or not self.nitku.startswith(
            self.employer_npwp
        ):
            errors.append(self.env._("Invalid payer NITKU"))
        if not (self.bpmp_position or "").strip():
            errors.append(self.env._("Missing confirmed position"))
        if (
            self.tax_year != self.tax_period.year
            or self.tax_period != self.payment_date.replace(day=1)
            or self.tax_period.month == 12
            or not self.tax_subject_start_date <= self.payment_date <= self.tax_subject_end_date
        ):
            errors.append(self.env._("Invalid tax period"))
        if (
            self.currency_id != self.env.ref("base.IDR")
            or not re.fullmatch(r"T?K/[0-3]", self.ptkp_code or "")
            or not self.taxable_gross.is_integer()
            or self.taxable_gross <= 0
            or not 0 <= self.ter_rate_percent <= 35
            or self.withholding_multiplier != 1
            or self.withholding_amount != self.tax_amount_before_multiplier
            or self.result_amount != -self.withholding_amount
            or self.withholding_amount != self.currency_id.round(
                self.taxable_gross * self.ter_rate_percent / 100
            )
        ):
            errors.append(self.env._("Invalid PTKP, gross, TER rate or withholding"))
        return errors
