from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_SHARE_RESULT_KINDS = {
    "employee": "adjustment_employee",
    "employer": "adjustment_employer",
    "additional_family_employee": "adjustment_additional_family_employee",
}


class L10nIdBpjsKesContributionAdjustment(models.Model):
    _name = "l10n.id.bpjs.kes.contribution.adjustment"
    _description = "BPJS Kesehatan Contribution Adjustment"
    _order = "payslip_id, contribution_month, share, id"

    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="cascade", index=True, readonly=True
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
        "res.currency", related="payslip_id.company_id.currency_id"
    )
    share = fields.Selection(
        [
            ("employee", "Employee"),
            ("employer", "Employer"),
            ("additional_family_employee", "Additional-family employee"),
        ],
        required=True,
        index=True,
    )
    amount = fields.Monetary(
        string="Signed Adjustment", required=True, currency_field="currency_id"
    )
    contribution_month = fields.Date(
        string="Original Contribution Month", required=True, index=True
    )
    reason = fields.Text(required=True)
    authorization_id = fields.Many2one(
        "l10n.id.bpjs.kes.additional.family",
        string="Additional-family Authorization",
        readonly=True,
        ondelete="restrict",
    )
    reversal_of_id = fields.Many2one(
        "l10n.id.bpjs.kes.contribution.adjustment",
        string="Reverses Adjustment",
        readonly=True,
        copy=False,
        ondelete="restrict",
        index=True,
    )

    _month_start = models.Constraint(
        "CHECK (EXTRACT(DAY FROM contribution_month) = 1)",
        "The original contribution period must start on the first day of a month.",
    )
    _one_reversal_per_adjustment = models.UniqueIndex(
        "(reversal_of_id)",
        "A BPJS contribution adjustment can be reversed only once.",
    )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        prepared = []
        authorization_requests = []
        for values in vals_list:
            payslip = self.env["payroll.payslip"].browse(values.get("payslip_id"))
            reversal = self.browse(values.get("reversal_of_id"))
            self._check_payslip(payslip, reversal)
            prepared.append((payslip, reversal))
            month_start = fields.Date.to_date(values.get("contribution_month"))
            if (
                not reversal
                and values.get("share") == "additional_family_employee"
                and values.get("amount", 0) > 0
                and month_start
                and month_start.day == 1
            ):
                authorization_requests.append(
                    (
                        payslip.employee_id.id,
                        payslip.company_id.id,
                        month_start,
                    )
                )

        authorizations = self._get_authorizations(authorization_requests)
        for values, (payslip, reversal) in zip(vals_list, prepared, strict=False):
            reason = (values.get("reason") or "").strip()
            if not reason:
                raise ValidationError(
                    self.env._("Enter a reason for the BPJS contribution adjustment.")
                )
            values["reason"] = reason

            contribution_month = fields.Date.to_date(values.get("contribution_month"))
            if not contribution_month or contribution_month.day != 1:
                raise ValidationError(
                    self.env._(
                        "Select the first day of the original contribution month."
                    )
                )
            if contribution_month >= payslip.date_from.replace(day=1):
                raise ValidationError(
                    self.env._(
                        "The original contribution month must be earlier than the "
                        "regular payslip month."
                    )
                )

            if reversal:
                if (
                    reversal.payslip_id != payslip.l10n_id_bpjs_kes_refund_original_id
                    or reversal.share != values.get("share")
                    or reversal.amount != values.get("amount")
                    or reversal.contribution_month != contribution_month
                    or reversal.reason != reason
                ):
                    raise ValidationError(
                        self.env._(
                            "A BPJS adjustment reversal must retain the original "
                            "adjustment."
                        )
                    )
                values["authorization_id"] = reversal.authorization_id.id
            else:
                if payslip.credit_note:
                    raise ValidationError(
                        self.env._(
                            "BPJS adjustments on a refund must come from the original "
                            "payslip."
                        )
                    )
                values["authorization_id"] = self._get_authorization(
                    payslip,
                    values.get("share"),
                    values.get("amount"),
                    contribution_month,
                    authorizations,
                ).id
            self._check_salary_rules(payslip, {values.get("share")})
        return vals_list

    def _check_payslip(self, payslip, reversal):
        if not payslip:
            raise ValidationError(
                self.env._("Select a payslip for the BPJS contribution adjustment.")
            )
        payslip.check_access("write")
        if payslip.state != "draft":
            raise UserError(
                self.env._("BPJS adjustments can only be entered on a draft payslip.")
            )
        month_start = payslip.date_from.replace(day=1)
        month_end = month_start + relativedelta(months=1, days=-1)
        if payslip.date_from != month_start or payslip.date_to != month_end:
            raise ValidationError(
                self.env._("BPJS adjustments require a calendar-month payslip.")
            )
        if payslip.company_id.currency_id != self.env.ref("base.IDR"):
            raise ValidationError(
                self.env._("BPJS adjustments require an IDR company.")
            )
        if payslip.credit_note:
            if (
                not reversal
                or payslip.l10n_id_bpjs_kes_refund_original_id != reversal.payslip_id
            ):
                raise ValidationError(
                    self.env._(
                        "BPJS refund adjustments must reverse an original payslip "
                        "adjustment."
                    )
                )
        elif reversal or not payslip._l10n_id_bpjs_kes_has_regular_result_rules():
            raise ValidationError(
                self.env._(
                    "Enter BPJS adjustments on a regular BPJS contribution payslip."
                )
            )

    def _check_salary_rules(self, payslip, shares):
        required_kinds = {
            _SHARE_RESULT_KINDS[share]
            for share in shares
            if share in _SHARE_RESULT_KINDS
        }
        present_kinds = set(
            payslip._get_salary_rules().mapped("l10n_id_bpjs_kes_result_kind")
        )
        if required_kinds - present_kinds:
            raise ValidationError(
                self.env._(
                    "Include its BPJS adjustment salary rule in the payslip structure."
                )
            )

    def _get_authorizations(self, requests):
        Family = self.env["l10n.id.bpjs.kes.additional.family"]
        keys = set(requests)
        if not keys:
            return {}
        domains = []
        for employee_id, company_id, month_start in keys:
            month_end = month_start + relativedelta(months=1, days=-1)
            domains.append(
                fields.Domain("employee_id", "=", employee_id)
                & fields.Domain("company_id", "=", company_id)
                & fields.Domain("date_start", "<=", month_start)
                & (
                    fields.Domain("date_end", "=", False)
                    | fields.Domain("date_end", ">=", month_end)
                )
            )
        coverages = Family.search(fields.Domain.OR(domains))
        authorizations = {key: Family for key in keys}
        for coverage in coverages:
            for employee_id, company_id, month_start in keys:
                month_end = month_start + relativedelta(months=1, days=-1)
                if (
                    coverage.employee_id.id == employee_id
                    and coverage.company_id.id == company_id
                    and coverage.date_start <= month_start
                    and (not coverage.date_end or coverage.date_end >= month_end)
                ):
                    authorizations[(employee_id, company_id, month_start)] |= coverage
        for key, coverage in authorizations.items():
            if not coverage:
                raise UserError(
                    self.env._(
                        "Record the additional-family count and authorization status "
                        "for this employee, employer, and contribution month."
                    )
                )
            if len(coverage) > 1:
                raise UserError(
                    self.env._(
                        "Only one additional-family count can apply to an employee, "
                        "employer, and contribution month."
                    )
                )
            if coverage.date_start > key[2] or (
                coverage.date_end
                and coverage.date_end < key[2] + relativedelta(months=1, days=-1)
            ):
                raise UserError(
                    self.env._(
                        "The additional-family count does not cover the full "
                        "contribution month."
                    )
                )
        return authorizations

    def _get_authorization(
        self, payslip, share, amount, contribution_month, authorizations
    ):
        if share != "additional_family_employee" or amount <= 0:
            return self.env["l10n.id.bpjs.kes.additional.family"]
        key = (payslip.employee_id.id, payslip.company_id.id, contribution_month)
        coverage = authorizations[key]
        if not coverage.written_authorization_on_file:
            raise ValidationError(
                self.env._(
                    "A positive additional-family adjustment requires written "
                    "authorization for its original contribution month."
                )
            )
        return coverage

    def _check_payslip_editable(self):
        for adjustment in self:
            adjustment._check_payslip(adjustment.payslip_id, adjustment.reversal_of_id)
            if adjustment.reversal_of_id:
                raise UserError(
                    self.env._("A BPJS adjustment reversal cannot be changed.")
                )

    def write(self, values):
        self.check_access("write")
        self._check_payslip_editable()
        if "authorization_id" in values or "reversal_of_id" in values:
            raise ValidationError(
                self.env._(
                    "BPJS adjustment authorization and reversal links are managed "
                    "automatically."
                )
            )
        authorization_requests = []
        for adjustment in self:
            payslip = adjustment.payslip_id
            share = values.get("share", adjustment.share)
            amount = values.get("amount", adjustment.amount)
            contribution_month = fields.Date.to_date(
                values.get("contribution_month", adjustment.contribution_month)
            )
            if (
                share == "additional_family_employee"
                and amount > 0
                and contribution_month
                and contribution_month.day == 1
            ):
                authorization_requests.append(
                    (
                        payslip.employee_id.id,
                        payslip.company_id.id,
                        contribution_month,
                    )
                )
        authorizations = self._get_authorizations(authorization_requests)
        for adjustment in self:
            payslip = adjustment.payslip_id
            share = values.get("share", adjustment.share)
            amount = values.get("amount", adjustment.amount)
            contribution_month = fields.Date.to_date(
                values.get("contribution_month", adjustment.contribution_month)
            )
            if not contribution_month or contribution_month.day != 1:
                raise ValidationError(
                    self.env._(
                        "Select the first day of the original contribution month."
                    )
                )
            if contribution_month >= payslip.date_from.replace(day=1):
                raise ValidationError(
                    self.env._(
                        "The original contribution month must be earlier than the "
                        "regular payslip month."
                    )
                )
            reason = values.get("reason", adjustment.reason)
            if not (reason or "").strip():
                raise ValidationError(
                    self.env._("Enter a reason for the BPJS contribution adjustment.")
                )
            authorization = self._get_authorization(
                payslip, share, amount, contribution_month, authorizations
            )
            if authorization and adjustment.authorization_id != authorization:
                raise ValidationError(
                    self.env._(
                        "Delete and recreate this adjustment to record its "
                        "authorization."
                    )
                )
            if (
                not authorization
                and adjustment.authorization_id
                and (
                    share != adjustment.share
                    or contribution_month != adjustment.contribution_month
                )
            ):
                raise ValidationError(
                    self.env._(
                        "Delete and recreate this adjustment to change its original "
                        "period."
                    )
                )
            self._check_salary_rules(payslip, {share})
        return super().write(values)

    @api.ondelete(at_uninstall=False)
    def _unlink_only_draft_adjustments(self):
        for adjustment in self:
            if adjustment.reversal_of_id or adjustment.payslip_id.state != "draft":
                raise UserError(
                    self.env._("Only draft payslip adjustments can be removed.")
                )

    def _check_authorization(self):
        for adjustment in self.filtered(
            lambda record: (
                record.share == "additional_family_employee"
                and record.amount > 0
                and not record.reversal_of_id
            )
        ):
            authorization = adjustment.authorization_id
            if not authorization or not authorization.written_authorization_on_file:
                raise UserError(
                    self.env._(
                        "A positive additional-family adjustment requires written "
                        "authorization for its original contribution month."
                    )
                )
