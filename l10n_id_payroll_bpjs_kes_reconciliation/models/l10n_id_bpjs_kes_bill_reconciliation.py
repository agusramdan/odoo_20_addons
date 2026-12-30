from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


_STANDARD_RESULT_SHARES = {
    "standard_employee": "employee_amount",
    "standard_employer": "employer_amount",
    "additional_family_employee": "additional_family_amount",
}
_PAYMENT_STATUS_CONTEXT_KEY = "bpjs_kes_manual_payment_status"
_PAYMENT_STATUS_CONTEXT_TOKEN = object()
_SOURCE_SNAPSHOT_FIELDS = {
    "employee_amount",
    "employer_amount",
    "additional_family_amount",
    "adjustment_amount",
    "reversal_amount",
    "source_payslip_count",
}
_ACCOUNT_SCOPE_FIELDS = {
    "employer_account",
    "employer_account_verified",
    "account_evidence",
    "company_ids",
    "contribution_month",
    "currency_id",
}


class BpjsKesBillReconciliation(models.Model):
    _name = "l10n.id.bpjs.kes.bill.reconciliation"
    _description = "BPJS Kesehatan Monthly Bill Reconciliation"
    _order = "contribution_month desc, id desc"

    employer_account = fields.Char(required=True, index=True)
    employer_account_verified = fields.Boolean(
        string="Employer Account Verified", required=True, copy=False,
    )
    account_evidence = fields.Text(required=True)
    company_ids = fields.Many2many(
        "res.company", string="Source Companies", required=True,
    )
    currency_id = fields.Many2one(
        "res.currency", required=True, default=lambda self: self.env.ref("base.IDR"),
    )
    contribution_month = fields.Date(required=True, index=True)
    bill_reference = fields.Char(required=True)
    bill_date = fields.Date(required=True)
    bill_amount = fields.Monetary(required=True, currency_field="currency_id")
    employee_amount = fields.Monetary(
        readonly=True, currency_field="currency_id", copy=False,
    )
    employer_amount = fields.Monetary(
        readonly=True, currency_field="currency_id", copy=False,
    )
    additional_family_amount = fields.Monetary(
        readonly=True, currency_field="currency_id", copy=False,
    )
    adjustment_amount = fields.Monetary(
        readonly=True, currency_field="currency_id", copy=False,
    )
    reversal_amount = fields.Monetary(
        readonly=True, currency_field="currency_id", copy=False,
    )
    expected_total = fields.Monetary(
        compute="_compute_totals", store=True, currency_field="currency_id",
    )
    variance_amount = fields.Monetary(
        compute="_compute_totals", store=True, currency_field="currency_id",
    )
    source_payslip_count = fields.Integer(readonly=True, copy=False)
    variance_reason = fields.Text()
    resolution_status = fields.Selection(
        [
            ("not_required", "No variance"),
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
        ],
        required=True,
        default="not_required",
    )
    resolution_note = fields.Text()
    payment_status = fields.Selection(
        [("unpaid", "Unpaid"), ("paid", "Paid")],
        required=True,
        default="unpaid",
        readonly=True,
        copy=False,
    )
    payment_date = fields.Date(copy=False)
    payment_channel = fields.Char(copy=False)
    payment_reference = fields.Char(copy=False)
    payment_receipt = fields.Binary(copy=False, attachment=True)
    payment_receipt_filename = fields.Char(copy=False)
    history_ids = fields.One2many(
        "l10n.id.bpjs.kes.bill.reconciliation.history",
        "reconciliation_id",
        readonly=True,
        copy=False,
    )

    _one_bill_per_account_month = models.UniqueIndex(
        "(employer_account, contribution_month)",
        "Only one BPJS Kesehatan bill reconciliation is allowed per account and month.",
    )

    @api.depends(
        "bill_amount", "employee_amount", "employer_amount",
        "additional_family_amount", "adjustment_amount", "reversal_amount",
    )
    def _compute_totals(self):
        for reconciliation in self:
            reconciliation.expected_total = sum(
                reconciliation[field_name]
                for field_name in (
                    "employee_amount",
                    "employer_amount",
                    "additional_family_amount",
                    "adjustment_amount",
                    "reversal_amount",
                )
            )
            reconciliation.variance_amount = (
                reconciliation.bill_amount - reconciliation.expected_total
            )

    @api.constrains("contribution_month")
    def _check_contribution_month(self):
        for reconciliation in self:
            if reconciliation.contribution_month.day != 1:
                raise ValidationError(
                    self.env._("Select the first day of the contribution month.")
                )

    @api.constrains(
        "bill_amount",
        "employee_amount",
        "employer_amount",
        "additional_family_amount",
        "adjustment_amount",
        "reversal_amount",
        "variance_reason",
        "resolution_status",
        "resolution_note",
    )
    def _check_variance_resolution(self):
        for reconciliation in self:
            if reconciliation.currency_id.is_zero(reconciliation.variance_amount):
                continue
            if not (reconciliation.variance_reason or "").strip():
                raise ValidationError(
                    self.env._("Enter a reason for the BPJS bill variance.")
                )
            if reconciliation.resolution_status == "not_required":
                raise ValidationError(
                    self.env._("Select a resolution status for the bill variance.")
                )
            if reconciliation.resolution_status == "resolved" and not (
                reconciliation.resolution_note or ""
            ).strip():
                raise ValidationError(
                    self.env._("Enter the evidence that resolved the bill variance.")
                )

    @api.constrains(
        "payment_status",
        "payment_date",
        "payment_channel",
        "payment_reference",
        "payment_receipt",
    )
    def _check_payment_evidence(self):
        for reconciliation in self:
            if reconciliation.payment_status != "paid":
                continue
            if not (
                reconciliation.payment_date
                and (reconciliation.payment_channel or "").strip()
                and (reconciliation.payment_reference or "").strip()
                and reconciliation.payment_receipt
            ):
                raise ValidationError(
                    self.env._(
                        "Record the payment date, channel, reference, and receipt "
                        "before marking the BPJS bill paid."
                    )
                )

    @api.constrains(
        "employer_account",
        "employer_account_verified",
        "account_evidence",
        "company_ids",
    )
    def _check_account_scope(self):
        allowed_company_ids = set(self.env.user.company_ids.ids)
        for reconciliation in self:
            if not (reconciliation.employer_account or "").strip() or not (
                reconciliation.employer_account_verified
                and (reconciliation.account_evidence or "").strip()
            ):
                raise ValidationError(
                    self.env._(
                        "Verify the BPJS employer account and cite the account "
                        "evidence."
                    )
                )
            company_ids = set(reconciliation.company_ids.ids)
            if not company_ids:
                raise ValidationError(
                    self.env._(
                        "Select the Odoo companies assigned to this BPJS account."
                    )
                )
            if not company_ids.issubset(allowed_company_ids):
                raise AccessError(
                    self.env._(
                        "You can only reconcile companies you are allowed to access."
                    )
                )
            if reconciliation.company_ids.filtered(
                lambda company: company.currency_id != reconciliation.currency_id
            ):
                raise ValidationError(
                    self.env._("All source companies must use the bill currency.")
                )

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        prepared_values = []
        for values in vals_list:
            values = dict(values)
            if values.get("employer_account"):
                values["employer_account"] = values["employer_account"].strip()
            if values.get("payment_status", "unpaid") != "unpaid":
                raise ValidationError(
                    self.env._("Record payment evidence before marking the bill paid.")
                )
            if {
                "employee_amount", "employer_amount", "additional_family_amount",
                "adjustment_amount", "reversal_amount", "source_payslip_count",
            } & values.keys():
                raise ValidationError(
                    self.env._(
                        "BPJS result totals are captured from finalized payslips."
                    )
                )
            prepared_values.append(values)
        drafts = [self.new(values) for values in prepared_values]
        if drafts:
            draft_records = self.browse()
            for draft in drafts:
                draft_records |= draft
            draft_records._check_account_scope()
            for values, snapshot in zip(
                prepared_values, self._get_result_snapshots(drafts)
            ):
                values.update(snapshot)
        reconciliations = super().create(prepared_values)
        reconciliations._record_history()
        return reconciliations

    def write(self, values):
        self.check_access("write")
        if _SOURCE_SNAPSHOT_FIELDS & values.keys():
            raise ValidationError(
                self.env._(
                    "Finalized BPJS result snapshots cannot be changed directly."
                )
            )
        if _ACCOUNT_SCOPE_FIELDS & values.keys():
            raise ValidationError(
                self.env._(
                    "The employer account, source companies, currency, and month "
                    "are fixed for a reconciliation."
                )
            )
        if "payment_status" in values and (
            self.env.context.get(_PAYMENT_STATUS_CONTEXT_KEY)
            is not _PAYMENT_STATUS_CONTEXT_TOKEN
            or values["payment_status"] != "paid"
        ):
            raise ValidationError(
                self.env._("Use Record Payment to record a manual BPJS payment.")
            )
        result = super().write(values)
        self._record_history()
        return result

    def action_record_payment(self):
        self.check_access("write")
        if any(reconciliation.payment_status == "paid" for reconciliation in self):
            raise ValidationError(self.env._("The BPJS bill is already marked paid."))
        return self.with_context(
            **{_PAYMENT_STATUS_CONTEXT_KEY: _PAYMENT_STATUS_CONTEXT_TOKEN}
        ).write({"payment_status": "paid"})

    def _record_history(self):
        history_values = []
        for reconciliation in self:
            history_values.append(
                {
                    "reconciliation_id": reconciliation.id,
                    "employer_account": reconciliation.employer_account,
                    "employer_account_verified": (
                        reconciliation.employer_account_verified
                    ),
                    "account_evidence": reconciliation.account_evidence,
                    "company_ids": [(6, 0, reconciliation.company_ids.ids)],
                    "currency_id": reconciliation.currency_id.id,
                    "contribution_month": reconciliation.contribution_month,
                    "bill_reference": reconciliation.bill_reference,
                    "bill_date": reconciliation.bill_date,
                    "bill_amount": reconciliation.bill_amount,
                    "employee_amount": reconciliation.employee_amount,
                    "employer_amount": reconciliation.employer_amount,
                    "additional_family_amount": reconciliation.additional_family_amount,
                    "adjustment_amount": reconciliation.adjustment_amount,
                    "reversal_amount": reconciliation.reversal_amount,
                    "expected_total": reconciliation.expected_total,
                    "variance_amount": reconciliation.variance_amount,
                    "source_payslip_count": reconciliation.source_payslip_count,
                    "variance_reason": reconciliation.variance_reason,
                    "resolution_status": reconciliation.resolution_status,
                    "resolution_note": reconciliation.resolution_note,
                    "payment_status": reconciliation.payment_status,
                    "payment_date": reconciliation.payment_date,
                    "payment_channel": reconciliation.payment_channel,
                    "payment_reference": reconciliation.payment_reference,
                    "payment_receipt": reconciliation.payment_receipt,
                    "payment_receipt_filename": reconciliation.payment_receipt_filename,
                }
            )
        # Parent create/write already enforced access and company scope. Only
        # the append-only audit child bypasses create ACLs; create_uid remains
        # the actor who changed the reconciliation.
        self.env["l10n.id.bpjs.kes.bill.reconciliation.history"].sudo().create(
            history_values
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_reconciliation_deletion(self):
        raise UserError(
            self.env._(
                "BPJS bill reconciliations cannot be deleted; preserve their "
                "audit trail."
            )
        )

    def _get_result_snapshots(self, drafts):
        if not drafts:
            return []
        company_ids = sorted(
            {company_id for draft in drafts for company_id in draft.company_ids.ids}
        )
        if not set(company_ids).issubset(set(self.env.user.company_ids.ids)):
            raise AccessError(
                self.env._(
                    "You can only reconcile companies you are allowed to access."
                )
            )
        months = sorted({draft.contribution_month for draft in drafts})
        report_month_domain = fields.Domain(
            "l10n_id_bpjs_kes_reporting_month", "in", months
        ) | (
            fields.Domain("l10n_id_bpjs_kes_reporting_month", "=", False)
            & fields.Domain("date_from", "in", months)
        )
        # The BPJS role sees only account-scoped aggregate amounts. Elevated
        # access is restricted to finalized monthly payslips in verified
        # companies; employee rows and payslip details are never returned.
        payslips = self.env["payroll.payslip"].sudo().search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "=", "done")
            & report_month_domain,
            order="id",
        )
        totals_by_company_month = {}
        for payslip in payslips:
            transaction_month = (
                payslip.l10n_id_bpjs_kes_reporting_month
                or payslip.date_from.replace(day=1)
            )
            key = (payslip.company_id.id, transaction_month)
            totals = totals_by_company_month.setdefault(
                key,
                {
                    "employee_amount": 0,
                    "employer_amount": 0,
                    "additional_family_amount": 0,
                    "adjustment_amount": 0,
                    "reversal_amount": 0,
                    "source_payslip_count": 0,
                },
            )
            currency = payslip.company_id.currency_id
            has_result = False
            for line in payslip.line_ids:
                amount_field = _STANDARD_RESULT_SHARES.get(
                    line.l10n_id_bpjs_kes_result_kind
                )
                if not amount_field:
                    continue
                amount = (
                    -line.total
                    if line.l10n_id_bpjs_kes_result_kind
                    in ("standard_employee", "additional_family_employee")
                    else line.total
                )
                amount = int(currency.round(amount))
                if payslip.credit_note:
                    totals["reversal_amount"] -= amount
                else:
                    totals[amount_field] += amount
                has_result = True
            for adjustment in payslip.l10n_id_bpjs_kes_adjustment_ids:
                amount = int(currency.round(adjustment.amount))
                if payslip.credit_note:
                    totals["reversal_amount"] -= amount
                else:
                    totals["adjustment_amount"] += amount
                has_result = True
            totals["source_payslip_count"] += int(has_result)
        snapshots = []
        for draft in drafts:
            totals = {
                "employee_amount": 0,
                "employer_amount": 0,
                "additional_family_amount": 0,
                "adjustment_amount": 0,
                "reversal_amount": 0,
                "source_payslip_count": 0,
            }
            for company_id in draft.company_ids.ids:
                source_totals = totals_by_company_month.get(
                    (company_id, draft.contribution_month), {}
                )
                for field_name in totals:
                    totals[field_name] += source_totals.get(field_name, 0)
            snapshots.append(totals)
        return snapshots
