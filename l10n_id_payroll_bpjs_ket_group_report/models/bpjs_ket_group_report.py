from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

_RESULTS = {
    "jht_employee": ("jht", "employee"),
    "jht_employer": ("jht", "employer"),
    "jkk_employer": ("jkk", "employer"),
    "jkm_employer": ("jkm", "employer"),
    "jp_employee": ("jp", "employee"),
    "jp_employer": ("jp", "employer"),
}
_ADJUSTMENT_RESULTS = {
    ("jht", "employee"): "jht_employee_adjustment",
    ("jht", "employer"): "jht_employer_adjustment",
    ("jkk", "employer"): "jkk_employer_adjustment",
    ("jkm", "employer"): "jkm_employer_adjustment",
    ("jp", "employee"): "jp_employee_adjustment",
    ("jp", "employer"): "jp_employer_adjustment",
}
_SOURCE_RESULT_KINDS = tuple(_RESULTS) + tuple(_ADJUSTMENT_RESULTS.values())


class BpjsKetGroupReport(models.TransientModel):
    _name = "l10n.id.bpjs.ket.group.report"
    _description = "Cross-company BPJS Ketenagakerjaan Report"

    scope_id = fields.Many2one(
        "l10n.id.statutory.employer.scope",
        required=True,
        domain=[("program", "=", "bpjs_ket"), ("verification_state", "=", "verified")],
    )
    reporting_month = fields.Date(
        required=True,
        default=lambda self: fields.Date.context_today(self).replace(day=1),
    )
    bpjs_ketenagakerjaan_npp = fields.Char(
        related="scope_id.bpjs_ketenagakerjaan_npp",
        readonly=True,
        related_sudo=False,
    )
    bpjs_ketenagakerjaan_division = fields.Char(
        related="scope_id.bpjs_ketenagakerjaan_division",
        readonly=True,
        related_sudo=False,
    )
    report_line_ids = fields.One2many(
        "l10n.id.bpjs.ket.group.report.line", "wizard_id", readonly=True
    )
    is_partial_scope = fields.Boolean(readonly=True)
    partial_reason = fields.Text(readonly=True)

    @api.constrains("reporting_month")
    def _check_reporting_month(self):
        for report in self:
            if report.reporting_month and report.reporting_month.day != 1:
                raise ValidationError(
                    self.env._(
                        "The reporting month must start on the first day of a month."
                    )
                )

    def action_generate(self):
        self.ensure_one()
        self.check_access("write")
        if not self.reporting_month or self.reporting_month.day != 1:
            raise ValidationError(
                self.env._("Select the first day of the BPJS reporting month.")
            )
        if not self.env.user.has_group(
            "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
        ):
            raise AccessError(
                self.env._(
                    "Use an assigned statutory reporting account to run this report."
                )
            )

        scope = self.env["l10n.id.statutory.employer.scope"].search(
            [
                ("id", "=", self.scope_id.id),
                ("program", "=", "bpjs_ket"),
                ("verification_state", "=", "verified"),
                ("assignment_ids.user_id", "=", self.env.user.id),
                ("assignment_ids.active", "=", True),
            ],
            limit=1,
        )
        if not scope or not (
            (scope.bpjs_ketenagakerjaan_npp or "").strip()
            and (scope.bpjs_ketenagakerjaan_division or "").strip()
        ):
            raise AccessError(
                self.env._(
                    "This verified BPJS Ketenagakerjaan scope is not assigned to you."
                )
            )

        all_mappings = scope.sudo().company_mapping_ids
        mappings = scope.company_mapping_ids
        partial_reasons = []
        if set(mappings.ids) != set(all_mappings.ids):
            partial_reasons.append(
                self.env._(
                    "One or more verified source company mappings are inaccessible."
                )
            )
        valid_mappings = mappings.filtered(
            lambda mapping: (
                mapping.verification_state == "verified"
                and mapping.employer_id == scope.employer_id
                and scope in mapping.reporting_scope_ids
            )
        )
        if len(valid_mappings) != len(mappings) or not mappings:
            partial_reasons.append(
                self.env._(
                    "One or more mapped source companies are unverified or "
                    "inaccessible."
                )
            )
        company_names = {
            company.id: company.name
            for company in valid_mappings.mapped("company_id").sudo()
        }
        for mapping in valid_mappings:
            if not (mapping.branch_reference or "").strip():
                partial_reasons.append(
                    self.env._(
                        "The BPJS Ketenagakerjaan branch reference is missing for %s.",
                        company_names[mapping.company_id.id],
                    )
                )
        company_ids = valid_mappings.company_id.ids
        month_domain = fields.Domain(
            "l10n_id_bpjs_ket_reporting_month", "=", self.reporting_month
        ) | (
            fields.Domain("l10n_id_bpjs_ket_reporting_month", "=", False)
            & fields.Domain("date_from", "=", self.reporting_month)
        )
        Payslip = self.env["payroll.payslip"].sudo()
        payslips = Payslip.search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "=", "done")
            & month_domain,
            order="company_id, employee_id, id",
        )
        unfinished_payslips = Payslip.search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "not in", ["done", "cancel"])
            & month_domain,
            order="company_id, employee_id, id",
        )
        mappings_by_company = {
            mapping.company_id.id: mapping for mapping in valid_mappings
        }
        rows = []
        result_company_ids = set()
        for payslip in payslips:
            mapping = mappings_by_company[payslip.company_id.id]
            source_payslip_reference = payslip.number or payslip.display_name
            report_month = (
                payslip.l10n_id_bpjs_ket_reporting_month
                or fields.Date.to_date(payslip.date_from).replace(day=1)
            )
            refund_payslip = payslip.l10n_id_bpjs_ket_refund_original_id
            refund_reference = (
                refund_payslip.number or refund_payslip.display_name
                if refund_payslip
                else False
            )
            for line in payslip.line_ids:
                result_kind = line.l10n_id_bpjs_ket_result_kind
                if result_kind not in _RESULTS:
                    continue
                program, share = _RESULTS[result_kind]
                amount = -line.total if share == "employee" else line.total
                if payslip.credit_note:
                    amount = -amount
                rows.append(
                    {
                        "source_company_id": payslip.company_id.id,
                        "source_company_name": company_names[payslip.company_id.id],
                        "branch_reference": mapping.branch_reference,
                        "employee_name": payslip.employee_id.name,
                        "source_employee_id": payslip.employee_id.id,
                        "bpjs_ketenagakerjaan_npp": scope.bpjs_ketenagakerjaan_npp,
                        "bpjs_ketenagakerjaan_division": (
                            scope.bpjs_ketenagakerjaan_division
                        ),
                        "reporting_month": report_month,
                        "contribution_month": (
                            line.l10n_id_bpjs_ket_contribution_month
                            or fields.Date.to_date(payslip.date_from).replace(day=1)
                        ),
                        "source_payslip_id": payslip.id,
                        "source_payslip_reference": source_payslip_reference,
                        "source_record_kind": "payslip_line",
                        "source_record_id": line.id,
                        "source_record_reference": line.salary_rule_id.name,
                        "source_result_kind": result_kind,
                        "program": program,
                        "share": share,
                        "transaction_kind": (
                            "reversal" if payslip.credit_note else "contribution"
                        ),
                        "reverses_reference": refund_reference,
                        "amount": int(payslip.company_id.currency_id.round(amount)),
                        "currency_id": payslip.company_id.currency_id.id,
                    }
                )
                result_company_ids.add(payslip.company_id.id)
            for adjustment in payslip.l10n_id_bpjs_ket_contribution_adjustment_ids:
                result_kind = _ADJUSTMENT_RESULTS[
                    (adjustment.program, adjustment.share)
                ]
                amount = (
                    -adjustment.amount
                    if payslip.credit_note
                    else adjustment.amount
                )
                original_adjustment = adjustment.reversal_of_id
                reverses_reference = refund_reference
                if original_adjustment:
                    original_payslip = original_adjustment.payslip_id
                    reverses_reference = (
                        original_payslip.number or original_payslip.display_name
                    )
                rows.append(
                    {
                        "source_company_id": payslip.company_id.id,
                        "source_company_name": company_names[payslip.company_id.id],
                        "branch_reference": mapping.branch_reference,
                        "employee_name": payslip.employee_id.name,
                        "source_employee_id": payslip.employee_id.id,
                        "bpjs_ketenagakerjaan_npp": scope.bpjs_ketenagakerjaan_npp,
                        "bpjs_ketenagakerjaan_division": (
                            scope.bpjs_ketenagakerjaan_division
                        ),
                        "reporting_month": report_month,
                        "contribution_month": adjustment.contribution_month,
                        "source_payslip_id": payslip.id,
                        "source_payslip_reference": source_payslip_reference,
                        "source_record_kind": "adjustment",
                        "source_record_id": adjustment.id,
                        "source_record_reference": adjustment.reason,
                        "source_result_kind": result_kind,
                        "program": adjustment.program,
                        "share": adjustment.share,
                        "transaction_kind": (
                            "adjustment_reversal"
                            if payslip.credit_note or original_adjustment
                            else "adjustment"
                        ),
                        "reverses_reference": reverses_reference,
                        "amount": int(payslip.company_id.currency_id.round(amount)),
                        "currency_id": payslip.company_id.currency_id.id,
                    }
                )
                result_company_ids.add(payslip.company_id.id)

        for payslip in unfinished_payslips:
            if payslip.line_ids.filtered(
                lambda line: line.l10n_id_bpjs_ket_result_kind in _SOURCE_RESULT_KINDS
            ):
                partial_reasons.append(
                    self.env._(
                        "%s has a BPJS Ketenagakerjaan payslip that is not finalized.",
                        company_names[payslip.company_id.id],
                    )
                )
                break
        for mapping in valid_mappings:
            if mapping.company_id.id not in result_company_ids:
                partial_reasons.append(
                    self.env._(
                        "No finalized BPJS Ketenagakerjaan result was found for %s.",
                        company_names[mapping.company_id.id],
                    )
                )

        line_model = self.env["l10n.id.bpjs.ket.group.report.line"]
        line_model.sudo().search([("wizard_id", "=", self.id)]).unlink()
        if rows:
            line_model.sudo().create(
                [{**row, "wizard_id": self.id} for row in rows]
            )
        self.write(
            {
                "is_partial_scope": bool(partial_reasons),
                "partial_reason": "\n".join(dict.fromkeys(partial_reasons)),
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Cross-company BPJS Ketenagakerjaan Report"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
