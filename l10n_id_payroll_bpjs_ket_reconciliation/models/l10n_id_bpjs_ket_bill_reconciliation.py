from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


_STANDARD_AMOUNT_FIELDS = {
    ("jht", "employee"): "jht_employee_amount",
    ("jht", "employer"): "jht_employer_amount",
    ("jkk", "employer"): "jkk_employer_amount",
    ("jkm", "employer"): "jkm_employer_amount",
    ("jp", "employee"): "jp_employee_amount",
    ("jp", "employer"): "jp_employer_amount",
}
_SOURCE_AMOUNT_FIELDS = set(_STANDARD_AMOUNT_FIELDS.values()) | {
    "adjustment_amount",
    "reversal_amount",
    "source_payslip_count",
}
_DERIVED_AMOUNT_FIELDS = {
    "expected_total",
    "variance_amount",
}
_PROTECTED_SOURCE_FIELDS = _SOURCE_AMOUNT_FIELDS | _DERIVED_AMOUNT_FIELDS
_SOURCE_SCOPE_FIELDS = {
    "company_id",
    "contribution_month",
    "currency_id",
}
_PAYMENT_FIELDS = {
    "payment_date",
    "payment_channel",
    "payment_reference",
    "payment_receipt",
    "payment_receipt_filename",
}
_BILL_FIELDS = {"bill_reference", "bill_date", "bill_amount"}
_PAYMENT_CONTEXT_KEY = "bpjs_ket_manual_payment_status"
_PAYMENT_CONTEXT_TOKEN = object()
_SOURCE_CONTEXT_KEY = "bpjs_ket_bill_source_snapshot"
_SOURCE_CONTEXT_TOKEN = object()


class BpjsKetBillReconciliation(models.Model):
    _name = "l10n.id.bpjs.ket.bill.reconciliation"
    _description = "BPJS Ketenagakerjaan Monthly Bill Reconciliation"
    _rec_name = "bill_reference"
    _order = "contribution_month desc, id desc"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        ondelete="restrict", index=True,
    )
    currency_id = fields.Many2one(
        "res.currency", related="company_id.currency_id", related_sudo=False,
        readonly=True,
    )
    npp = fields.Char(string="NPP", required=True, index=True)
    division = fields.Char(string="Division Code", required=True, index=True)
    npp_verified = fields.Boolean(string="NPP and Division Verified", required=True)
    npp_evidence = fields.Text(
        string="Verified Unit and Payroll Scope Evidence",
        required=True,
        help=(
            "Cite evidence for the NPP/division and explain how the finalized "
            "company payroll source population was verified for this unit."
        ),
    )
    contribution_month = fields.Date(required=True, index=True)
    bill_reference = fields.Char(required=True)
    bill_date = fields.Date(required=True)
    bill_amount = fields.Monetary(required=True, currency_field="currency_id")
    jht_employee_amount = fields.Monetary(
        string="JHT Employee", readonly=True, copy=False, currency_field="currency_id"
    )
    jht_employer_amount = fields.Monetary(
        string="JHT Employer", readonly=True, copy=False, currency_field="currency_id"
    )
    jkk_employer_amount = fields.Monetary(
        string="JKK Employer", readonly=True, copy=False, currency_field="currency_id"
    )
    jkm_employer_amount = fields.Monetary(
        string="JKM Employer", readonly=True, copy=False, currency_field="currency_id"
    )
    jp_employee_amount = fields.Monetary(
        string="JP Employee", readonly=True, copy=False, currency_field="currency_id"
    )
    jp_employer_amount = fields.Monetary(
        string="JP Employer", readonly=True, copy=False, currency_field="currency_id"
    )
    adjustment_amount = fields.Monetary(
        readonly=True, copy=False, currency_field="currency_id"
    )
    reversal_amount = fields.Monetary(
        readonly=True, copy=False, currency_field="currency_id"
    )
    expected_total = fields.Monetary(
        compute="_compute_totals", store=True, currency_field="currency_id"
    )
    variance_amount = fields.Monetary(
        compute="_compute_totals", store=True, currency_field="currency_id"
    )
    source_payslip_count = fields.Integer(readonly=True, copy=False)
    variance_reason = fields.Text()
    resolution_status = fields.Selection(
        [
            ("not_required", "No Variance"),
            ("open", "Open"),
            ("in_progress", "In Progress"),
            ("resolved", "Resolved"),
        ], required=True, default="not_required",
    )
    resolution_note = fields.Text()
    payment_status = fields.Selection(
        [("unpaid", "Unpaid"), ("paid", "Paid")],
        required=True, default="unpaid", readonly=True, copy=False,
    )
    payment_date = fields.Date(copy=False)
    payment_channel = fields.Char(copy=False)
    payment_reference = fields.Char(copy=False)
    payment_receipt = fields.Binary(copy=False, attachment=True)
    payment_receipt_filename = fields.Char(copy=False)
    source_line_ids = fields.One2many(
        "l10n.id.bpjs.ket.bill.reconciliation.line", "reconciliation_id",
        readonly=True, copy=False,
    )
    history_ids = fields.One2many(
        "l10n.id.bpjs.ket.bill.reconciliation.history", "reconciliation_id",
        readonly=True, copy=False,
    )

    _one_bill_per_source_month = models.UniqueIndex(
        "(company_id, contribution_month)",
        "The company-level finalized source population can be reconciled only once "
        "per contribution month.",
    )

    @api.depends(
        "bill_amount",
        "jht_employee_amount",
        "jht_employer_amount",
        "jkk_employer_amount",
        "jkm_employer_amount",
        "jp_employee_amount",
        "jp_employer_amount",
        "adjustment_amount",
        "reversal_amount",
    )
    def _compute_totals(self):
        for reconciliation in self:
            reconciliation.expected_total = sum(
                reconciliation[field_name]
                for field_name in (
                    "jht_employee_amount",
                    "jht_employer_amount",
                    "jkk_employer_amount",
                    "jkm_employer_amount",
                    "jp_employee_amount",
                    "jp_employer_amount",
                    "adjustment_amount",
                    "reversal_amount",
                )
            )
            reconciliation.variance_amount = (
                reconciliation.bill_amount - reconciliation.expected_total
            )

    @api.constrains(
        "npp", "division", "npp_verified", "npp_evidence", "bill_reference"
    )
    def _check_reporting_unit(self):
        for reconciliation in self:
            if not (reconciliation.npp or "").strip() or not (
                reconciliation.division or ""
            ).strip():
                raise ValidationError(
                    self.env._("Enter the BPJS Ketenagakerjaan NPP and division code.")
                )
            if not reconciliation.npp_verified or not (
                reconciliation.npp_evidence or ""
            ).strip():
                raise ValidationError(
                    self.env._(
                        "Verify the NPP and division against agency evidence before "
                        "reconciliation."
                    )
                )
            if not (reconciliation.bill_reference or "").strip():
                raise ValidationError(
                    self.env._("Enter the agency bill reference.")
                )

    @api.constrains("bill_amount")
    def _check_bill_amount(self):
        for reconciliation in self:
            if reconciliation.bill_amount < 0:
                raise ValidationError(
                    self.env._("The agency bill amount cannot be negative.")
                )

    @api.constrains("company_id", "contribution_month")
    def _check_company_and_month(self):
        allowed_company_ids = set(self.env.user.company_ids.ids)
        idr = self.env.ref("base.IDR")
        for reconciliation in self:
            if reconciliation.company_id.id not in allowed_company_ids:
                raise AccessError(
                    self.env._(
                        "You can reconcile only companies you are allowed to access."
                    )
                )
            if reconciliation.company_id.currency_id != idr:
                raise ValidationError(
                    self.env._("BPJS Ketenagakerjaan bills must use Indonesian rupiah.")
                )
            if reconciliation.contribution_month.day != 1:
                raise ValidationError(
                    self.env._("Select the first day of the contribution month.")
                )

    @api.constrains(
        "bill_amount",
        "expected_total",
        "variance_reason",
        "resolution_status",
        "resolution_note",
    )
    def _check_variance_resolution(self):
        for reconciliation in self:
            if reconciliation.currency_id.is_zero(reconciliation.variance_amount):
                if reconciliation.resolution_status != "not_required":
                    raise ValidationError(
                        self.env._("A zero variance does not need a resolution status.")
                    )
                continue
            if not (reconciliation.variance_reason or "").strip():
                raise ValidationError(
                    self.env._("Enter a reason for the BPJS bill variance.")
                )
            if reconciliation.resolution_status == "not_required":
                raise ValidationError(
                    self.env._("Select a resolution status for the BPJS bill variance.")
                )
            if reconciliation.resolution_status == "resolved" and not (
                reconciliation.resolution_note or ""
            ).strip():
                raise ValidationError(
                    self.env._("Enter evidence that resolved the BPJS bill variance.")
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
            if reconciliation.payment_status == "paid" and not (
                reconciliation.payment_date
                and (reconciliation.payment_channel or "").strip()
                and (reconciliation.payment_reference or "").strip()
                and reconciliation.payment_receipt
            ):
                raise ValidationError(
                    self.env._(
                        "Record the payment date, channel, reference, and receipt "
                        "before marking the bill paid."
                    )
                )

    @api.model
    def _prepare_create_values(self, vals_list):
        values = super()._prepare_create_values(vals_list)
        for item in values:
            if item.get("payment_status", "unpaid") != "unpaid":
                raise ValidationError(
                    self.env._("Enter payment evidence before recording a paid bill.")
                )
            if self.env.context.get(_SOURCE_CONTEXT_KEY) is not _SOURCE_CONTEXT_TOKEN:
                if _PROTECTED_SOURCE_FIELDS & item.keys():
                    raise ValidationError(
                        self.env._(
                            "BPJS source totals are captured from finalized results."
                        )
                    )
        return values

    @api.model_create_multi
    def create(self, vals_list):
        self.check_access("create")
        if any(_PROTECTED_SOURCE_FIELDS & values.keys() for values in vals_list):
            raise ValidationError(
                self.env._(
                    "BPJS source totals are captured from finalized payroll results."
                )
            )
        vals_list = [
            {
                **values,
                "npp": (values.get("npp") or "").strip(),
                "division": (values.get("division") or "").strip(),
                "bill_reference": (values.get("bill_reference") or "").strip(),
            }
            for values in vals_list
        ]
        drafts = [self.new(dict(values)) for values in vals_list]
        if not drafts:
            return self.browse()
        for draft in drafts:
            draft._check_reporting_unit()
            draft._check_company_and_month()
        requested_scopes = {
            (draft.company_id.id, draft.contribution_month) for draft in drafts
        }
        company_ids = list({company_id for company_id, _month in requested_scopes})
        months = list({month for _company_id, month in requested_scopes})
        existing = self.search_fetch(
            [
                ("company_id", "in", company_ids),
                ("contribution_month", "in", months),
            ],
            ["company_id", "contribution_month"],
        )
        existing_scopes = {
            (reconciliation.company_id.id, reconciliation.contribution_month)
            for reconciliation in existing
        }
        if existing_scopes & requested_scopes:
            raise ValidationError(
                self.env._(
                    "Finalized BPJS payroll results are company-scoped. "
                    "Only one bill can reconcile a company and contribution month."
                )
            )
        if len(requested_scopes) != len(drafts):
            raise ValidationError(
                self.env._(
                    "Finalized BPJS payroll results are company-scoped. "
                    "Only one bill can reconcile a company and contribution month."
                )
            )
        source_values = self._get_source_values(drafts)
        values_to_create = []
        for values, snapshot in zip(vals_list, source_values):
            source_totals = {
                field_name: amount
                for field_name, amount in snapshot.items()
                if field_name != "line_values"
            }
            values_to_create.append({**values, **source_totals})
        source_model = self.with_context(
            **{_SOURCE_CONTEXT_KEY: _SOURCE_CONTEXT_TOKEN}
        )
        reconciliations = super(BpjsKetBillReconciliation, source_model).create(
            values_to_create
        )
        source_lines = []
        for reconciliation, snapshot in zip(reconciliations, source_values):
            source_lines.extend(
                {
                    **line_values,
                    "reconciliation_id": reconciliation.id,
                    "company_id": reconciliation.company_id.id,
                }
                for line_values in snapshot["line_values"]
            )
        if source_lines:
            # Parent create access and company scope were checked above. This elevated
            # create is limited to immutable references and totals from finalized rows.
            self.env["l10n.id.bpjs.ket.bill.reconciliation.line"].sudo().create(
                source_lines
            )
        reconciliations._record_history()
        return reconciliations

    def write(self, values):
        self.check_access("write")
        if (_PROTECTED_SOURCE_FIELDS | _SOURCE_SCOPE_FIELDS) & values.keys():
            raise ValidationError(
                self.env._(
                    "The BPJS reporting scope and finalized source result snapshots "
                    "cannot be changed directly."
                )
            )
        if "payment_status" in values and (
            self.env.context.get(_PAYMENT_CONTEXT_KEY) is not _PAYMENT_CONTEXT_TOKEN
            or values["payment_status"] != "paid"
        ):
            raise ValidationError(
                self.env._("Use Record Payment to record a manual BPJS payment.")
            )
        if _PAYMENT_FIELDS & values.keys() and any(
            reconciliation.payment_status == "paid" for reconciliation in self
        ):
            raise UserError(
                self.env._("Payment evidence cannot be changed after a bill is paid.")
            )
        if _BILL_FIELDS & values.keys() and any(
            reconciliation.payment_status == "paid" for reconciliation in self
        ):
            raise UserError(
                self.env._("Bill details cannot be changed after a bill is paid.")
            )
        result = super().write(values)
        self._record_history()
        return result

    def action_record_payment(self):
        self.check_access("write")
        if any(reconciliation.payment_status == "paid" for reconciliation in self):
            raise UserError(self.env._("The BPJS bill is already recorded as paid."))
        return self.with_context(
            **{_PAYMENT_CONTEXT_KEY: _PAYMENT_CONTEXT_TOKEN}
        ).write({"payment_status": "paid"})

    def _get_source_values(self, reconciliations):
        # Reconciliation users receive aggregate results without payroll access.
        Snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].sudo()
        Adjustment = self.env["l10n.id.bpjs.ket.contribution.adjustment"].sudo()
        Payslip = self.env["payroll.payslip"].sudo()
        scope_keys = {
            (reconciliation.company_id.id, reconciliation.contribution_month)
            for reconciliation in reconciliations
        }
        scope_domain = fields.Domain.OR(
            [
                ("company_id", "=", company_id),
                ("contribution_month", "=", contribution_month),
            ]
            for company_id, contribution_month in scope_keys
        )
        totals_by_scope = {
            key: {field_name: 0 for field_name in _SOURCE_AMOUNT_FIELDS}
            for key in scope_keys
        }
        lines_by_scope = {key: [] for key in scope_keys}
        payslips_by_scope = {key: set() for key in scope_keys}
        currencies_by_scope = {
            (reconciliation.company_id.id, reconciliation.contribution_month): (
                reconciliation.currency_id
            )
            for reconciliation in reconciliations
        }
        snapshots = Snapshot.search(
            scope_domain
            & fields.Domain(
                [
                    ("state", "=", "finalized"),
                    ("payslip_id.state", "=", "done"),
                    ("payslip_id.credit_note", "=", False),
                ]
            ),
            order="id",
        )
        snapshots_by_payslip = {}
        scope_by_payslip = {}
        for snapshot in snapshots:
            key = (snapshot.company_id.id, snapshot.contribution_month)
            snapshots_by_payslip[snapshot.payslip_id.id] = snapshot
            scope_by_payslip[snapshot.payslip_id.id] = key
            if snapshot.line_ids:
                payslips_by_scope[key].add(snapshot.payslip_id.id)
            for source_line in snapshot.line_ids:
                amount_field = _STANDARD_AMOUNT_FIELDS.get(
                    (source_line.program, source_line.share)
                )
                if not amount_field:
                    continue
                amount = source_line.amount
                if source_line.share == "employee":
                    amount = -amount
                amount = int(currencies_by_scope[key].round(amount))
                totals_by_scope[key][amount_field] += amount
                lines_by_scope[key].append(
                    {
                        "source_kind": "component",
                        "program": source_line.program,
                        "share": source_line.share,
                        "amount": amount,
                        "source_reference": (
                            f"snapshot:{snapshot.id}/line:{source_line.id}"
                        ),
                    }
                )

        if snapshots_by_payslip:
            company_ids = {
                company_id for company_id, _contribution_month in currencies_by_scope
            }
            refunds = Payslip.search(
                [
                    ("state", "=", "done"),
                    ("credit_note", "=", True),
                    ("company_id", "in", list(company_ids)),
                    (
                        "l10n_id_bpjs_ket_refund_original_id",
                        "in",
                        list(snapshots_by_payslip),
                    ),
                ],
                order="id",
            )
            for refund in refunds:
                original_id = refund.l10n_id_bpjs_ket_refund_original_id.id
                original_snapshot = snapshots_by_payslip.get(original_id)
                if not original_snapshot:
                    continue
                key = scope_by_payslip[original_id]
                if original_snapshot.line_ids:
                    payslips_by_scope[key].add(refund.id)
                for source_line in original_snapshot.line_ids:
                    amount_field = _STANDARD_AMOUNT_FIELDS.get(
                        (source_line.program, source_line.share)
                    )
                    if not amount_field:
                        continue
                    amount = source_line.amount
                    if source_line.share == "employee":
                        amount = -amount
                    amount = -int(currencies_by_scope[key].round(amount))
                    totals_by_scope[key]["reversal_amount"] += amount
                    lines_by_scope[key].append(
                        {
                            "source_kind": "reversal",
                            "program": source_line.program,
                            "share": source_line.share,
                            "amount": amount,
                            "source_reference": (
                                f"refund-payslip:{refund.id}/snapshot:"
                                f"{original_snapshot.id}/line:{source_line.id}"
                            ),
                        }
                    )

        adjustments = Adjustment.search(
            scope_domain & fields.Domain([("payslip_id.state", "=", "done")]),
            order="id",
        )
        for adjustment in adjustments:
            key = (adjustment.company_id.id, adjustment.contribution_month)
            totals = totals_by_scope[key]
            currency = currencies_by_scope[key]
            if adjustment.reversal_of_id:
                source_kind = "reversal"
                amount = -adjustment.amount
                totals["reversal_amount"] += int(currency.round(amount))
                source_reference = (
                    f"adjustment:{adjustment.id}/reverses:"
                    f"{adjustment.reversal_of_id.id}"
                )
            else:
                source_kind = "adjustment"
                amount = adjustment.amount
                totals["adjustment_amount"] += int(currency.round(amount))
                source_reference = f"adjustment:{adjustment.id}"
            payslips_by_scope[key].add(adjustment.payslip_id.id)
            lines_by_scope[key].append(
                {
                    "source_kind": source_kind,
                    "program": adjustment.program,
                    "share": adjustment.share,
                    "amount": int(currency.round(amount)),
                    "source_reference": source_reference,
                    "reason": adjustment.reason,
                }
            )

        source_values_by_scope = {}
        for key in scope_keys:
            totals = totals_by_scope[key]
            totals["source_payslip_count"] = len(payslips_by_scope[key])
            source_values_by_scope[key] = {
                **totals,
                "line_values": lines_by_scope[key],
            }
        return [
            source_values_by_scope[
                (reconciliation.company_id.id, reconciliation.contribution_month)
            ]
            for reconciliation in reconciliations
        ]

    def _record_history(self):
        history_values = []
        for reconciliation in self:
            history_values.append(
                {
                    "reconciliation_id": reconciliation.id,
                    "company_id": reconciliation.company_id.id,
                    "recorded_by_id": self.env.user.id,
                    "recorded_at": fields.Datetime.now(),
                    "currency_id": reconciliation.currency_id.id,
                    "npp": reconciliation.npp,
                    "division": reconciliation.division,
                    "npp_verified": reconciliation.npp_verified,
                    "npp_evidence": reconciliation.npp_evidence,
                    "contribution_month": reconciliation.contribution_month,
                    "bill_reference": reconciliation.bill_reference,
                    "bill_date": reconciliation.bill_date,
                    "bill_amount": reconciliation.bill_amount,
                    "jht_employee_amount": reconciliation.jht_employee_amount,
                    "jht_employer_amount": reconciliation.jht_employer_amount,
                    "jkk_employer_amount": reconciliation.jkk_employer_amount,
                    "jkm_employer_amount": reconciliation.jkm_employer_amount,
                    "jp_employee_amount": reconciliation.jp_employee_amount,
                    "jp_employer_amount": reconciliation.jp_employer_amount,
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
        # The parent is access-checked and company-scoped. Only history append is
        # elevated; recorded_by_id preserves the operator.
        self.env["l10n.id.bpjs.ket.bill.reconciliation.history"].sudo().create(
            history_values
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_reconciliation_deletion(self):
        raise UserError(
            self.env._(
                "BPJS bill reconciliations cannot be deleted; "
                "preserve their audit trail."
            )
        )
