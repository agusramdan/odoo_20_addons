from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .bpjs_ket_refund_constants import (
    REFUND_WORKFLOW_CONTEXT_KEY,
    REFUND_WORKFLOW_CONTEXT_TOKEN,
)

_ADJUSTMENT_RESULT_KINDS = {
    ("jht", "employee"): "jht_employee_adjustment",
    ("jht", "employer"): "jht_employer_adjustment",
    ("jkk", "employer"): "jkk_employer_adjustment",
    ("jkm", "employer"): "jkm_employer_adjustment",
    ("jp", "employee"): "jp_employee_adjustment",
    ("jp", "employer"): "jp_employer_adjustment",
}


class L10nIdBpjsKetContributionAdjustment(models.Model):
    _name = "l10n.id.bpjs.ket.contribution.adjustment"
    _description = "BPJS Ketenagakerjaan Contribution Adjustment"
    _order = "payslip_id, contribution_month, program, share, id"

    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="cascade", index=True
    )
    employee_id = fields.Many2one(
        "hr.employee",
        related="payslip_id.employee_id",
        store=True,
        readonly=True,
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        related="payslip_id.company_id",
        store=True,
        readonly=True,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", readonly=True
    )
    program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        required=True,
        index=True,
    )
    share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")], required=True, index=True
    )
    amount = fields.Monetary(
        string="Signed Adjustment", required=True, currency_field="currency_id"
    )
    contribution_month = fields.Date(
        string="Original Contribution Month", required=True, index=True
    )
    reason = fields.Text(required=True)
    reversal_of_id = fields.Many2one(
        "l10n.id.bpjs.ket.contribution.adjustment",
        string="Reverses Adjustment",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )

    _valid_program_share = models.Constraint(
        "CHECK ((program IN ('jht', 'jp')) OR share = 'employer')",
        "Employee adjustments are limited to JHT and JP.",
    )
    _month_start = models.Constraint(
        "CHECK (EXTRACT(DAY FROM contribution_month) = 1)",
        "The original contribution month must start on the first day.",
    )
    _nonzero_amount = models.Constraint(
        "CHECK (amount != 0)",
        "Enter a non-zero BPJS contribution adjustment.",
    )
    _one_reversal_per_adjustment = models.UniqueIndex(
        "(reversal_of_id)",
        "A BPJS Ketenagakerjaan adjustment can be reversed only once.",
    )

    @api.model
    def _adjustment_result_kind(self, program, share):
        return _ADJUSTMENT_RESULT_KINDS.get((program, share))

    @api.model
    def _adjustment_result_kinds(self):
        return _ADJUSTMENT_RESULT_KINDS.items()

    def _check_adjustment_values(self, values, current=None):  # noqa: C901
        if current and current.reversal_of_id:
            raise UserError(self.env._("A BPJS adjustment reversal cannot be changed."))
        reversal_id = values.get("reversal_of_id")
        if reversal_id:
            if (
                self.env.context.get(REFUND_WORKFLOW_CONTEXT_KEY)
                is not REFUND_WORKFLOW_CONTEXT_TOKEN
            ):
                raise ValidationError(
                    self.env._(
                        "BPJS adjustment reversals are created by the refund workflow."
                    )
                )
            return self._check_refund_reversal_values(values)

        payslip_id = values.get(
            "payslip_id", current.payslip_id.id if current else False
        )
        payslip = self.env["payroll.payslip"].browse(payslip_id).exists()
        if not payslip:
            raise ValidationError(
                self.env._("Select the regular payslip for this BPJS adjustment.")
            )
        payslip.check_access("write")
        payslip.employee_id.check_access("read")
        if payslip.company_id not in self.env.companies:
            raise AccessError(
                self.env._("You cannot adjust payroll for another company.")
            )
        if payslip.state != "draft":
            raise UserError(
                self.env._(
                    "BPJS contribution adjustments can only be changed on a draft "
                    "payslip."
                )
            )
        if payslip.credit_note:
            raise ValidationError(
                self.env._("BPJS adjustments require a regular payslip, not a refund.")
            )
        if not payslip._l10n_id_bpjs_ket_has_standard_result_rules():
            raise ValidationError(
                self.env._(
                    "Enter BPJS adjustments on a regular BPJS contribution payslip."
                )
            )
        month_start = (
            fields.Date.to_date(payslip.date_from) if payslip.date_from else False
        )
        month_end = fields.Date.to_date(payslip.date_to) if payslip.date_to else False
        if not month_start or not month_end:
            raise ValidationError(
                self.env._("Set a full calendar month on the regular payslip.")
            )
        expected_end = month_start.replace(day=1) + relativedelta(months=1, days=-1)
        if month_start.day != 1 or month_end != expected_end:
            raise ValidationError(
                self.env._("BPJS adjustments require a calendar-month payslip.")
            )
        if payslip.company_id.currency_id != self.env.ref("base.IDR"):
            raise ValidationError(
                self.env._("BPJS adjustments require an IDR company.")
            )

        program = values.get("program", current.program if current else False)
        share = values.get("share", current.share if current else False)
        result_kind = _ADJUSTMENT_RESULT_KINDS.get((program, share))
        if not result_kind:
            raise ValidationError(
                self.env._(
                    "Employee adjustments are limited to JHT and JP; employer "
                    "adjustments cover JHT, JKK, JKM, and JP."
                )
            )
        if result_kind not in payslip._get_salary_rules().mapped(
            "l10n_id_bpjs_ket_result_kind"
        ):
            raise ValidationError(
                self.env._(
                    "Add the matching BPJS adjustment salary rule to the payslip "
                    "structure."
                )
            )

        contribution_month = fields.Date.to_date(
            values.get(
                "contribution_month", current.contribution_month if current else False
            )
        )
        if not contribution_month or contribution_month.day != 1:
            raise ValidationError(
                self.env._("Select the first day of the original contribution month.")
            )
        if contribution_month >= month_start.replace(day=1):
            raise ValidationError(
                self.env._(
                    "The original contribution month must be earlier than the regular "
                    "payslip month."
                )
            )
        reason = (values.get("reason", current.reason if current else "") or "").strip()
        if not reason:
            raise ValidationError(
                self.env._("Enter a reason for the BPJS contribution adjustment.")
            )
        amount = values.get("amount", current.amount if current else 0)
        if payslip.company_id.currency_id.compare_amounts(amount, 0) == 0:
            raise ValidationError(
                self.env._("Enter a non-zero BPJS contribution adjustment.")
            )
        return payslip, result_kind, contribution_month, reason

    def _check_refund_reversal_values(self, values):
        original = self.browse(values.get("reversal_of_id")).exists()
        payslip = self.env["payroll.payslip"].browse(values.get("payslip_id")).exists()
        if not original or not payslip:
            raise ValidationError(
                self.env._(
                    "Select the original BPJS adjustment and its refund payslip."
                )
            )
        payslip.check_access("write")
        original.payslip_id.check_access("read")
        if (
            not payslip.credit_note
            or payslip.l10n_id_bpjs_ket_refund_original_id != original.payslip_id
            or payslip.state != "draft"
            or original.payslip_id.state != "done"
        ):
            raise ValidationError(
                self.env._(
                    "A BPJS adjustment can only be reversed on its original payslip "
                    "refund."
                )
            )
        if (
            payslip.company_id != original.company_id
            or payslip.employee_id != original.employee_id
        ):
            raise ValidationError(
                self.env._(
                    "A BPJS adjustment reversal must retain its employee and company."
                )
            )
        if (
            values.get("program") != original.program
            or values.get("share") != original.share
            or values.get("amount") != original.amount
            or fields.Date.to_date(values.get("contribution_month"))
            != original.contribution_month
            or (values.get("reason") or "").strip() != original.reason
        ):
            raise ValidationError(
                self.env._(
                    "A BPJS adjustment reversal must retain the original adjustment "
                    "values."
                )
            )
        result_kind = self._adjustment_result_kind(original.program, original.share)
        if result_kind not in payslip._get_salary_rules().mapped(
            "l10n_id_bpjs_ket_result_kind"
        ):
            raise ValidationError(
                self.env._(
                    "The refund structure is missing the original BPJS adjustment rule."
                )
            )
        return payslip, result_kind, original.contribution_month, original.reason

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            for protected_field in ("employee_id", "company_id", "currency_id"):
                values.pop(protected_field, None)
            _, _, contribution_month, reason = self._check_adjustment_values(values)
            values["contribution_month"] = contribution_month
            values["reason"] = reason
        return vals_list

    def write(self, values):
        self.check_access("write")
        for adjustment in self:
            if adjustment.reversal_of_id:
                raise UserError(
                    self.env._("A BPJS adjustment reversal cannot be changed.")
                )
            _, _, contribution_month, reason = self._check_adjustment_values(
                values, adjustment
            )
            if "contribution_month" in values:
                values["contribution_month"] = contribution_month
            if "reason" in values:
                values["reason"] = reason
        return super().write(values)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft_adjustments(self):
        if any(
            adjustment.reversal_of_id or adjustment.payslip_id.state != "draft"
            for adjustment in self
        ):
            raise UserError(
                self.env._("Only draft BPJS contribution adjustments can be removed.")
            )
