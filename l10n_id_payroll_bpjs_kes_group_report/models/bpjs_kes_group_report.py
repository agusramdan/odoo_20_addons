from collections import defaultdict

from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError

_STANDARD_SHARES = {
    "standard_employee": "employee",
    "standard_employer": "employer",
    "additional_family_employee": "additional_family",
}
_ADJUSTMENT_SHARES = {
    "employee": "employee",
    "employer": "employer",
    "additional_family_employee": "additional_family",
}
_EMPLOYEE_SHARES = {"employee", "additional_family"}
_BPJS_RESULT_KINDS = tuple(_STANDARD_SHARES) + (
    "adjustment_employee",
    "adjustment_employer",
    "adjustment_additional_family_employee",
)


class BpjsKesGroupReport(models.TransientModel):
    _name = "l10n.id.bpjs.kes.group.report"
    _description = "Cross-company BPJS Kesehatan Report"

    scope_id = fields.Many2one(
        "l10n.id.statutory.employer.scope",
        required=True,
        domain=[("program", "=", "bpjs_kes"), ("verification_state", "=", "verified")],
    )
    reporting_month = fields.Date(
        required=True,
        default=lambda self: fields.Date.context_today(self).replace(day=1),
    )
    bpjs_kesehatan_account = fields.Char(
        related="scope_id.bpjs_kesehatan_account", readonly=True
    )
    report_line_ids = fields.One2many(
        "l10n.id.bpjs.kes.group.report.line", "wizard_id", readonly=True
    )
    is_partial_scope = fields.Boolean(readonly=True)
    partial_reason = fields.Text(readonly=True)
    currency_id = fields.Many2one("res.currency", readonly=True)
    show_totals = fields.Boolean(readonly=True)
    employee_total = fields.Monetary(currency_field="currency_id", readonly=True)
    employer_total = fields.Monetary(currency_field="currency_id", readonly=True)
    additional_family_total = fields.Monetary(
        currency_field="currency_id", readonly=True
    )
    net_total = fields.Monetary(currency_field="currency_id", readonly=True)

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
                ("program", "=", "bpjs_kes"),
                ("verification_state", "=", "verified"),
                ("assignment_ids.user_id", "=", self.env.user.id),
                ("assignment_ids.active", "=", True),
            ],
            limit=1,
        )
        if not scope or not (scope.bpjs_kesehatan_account or "").strip():
            raise AccessError(
                self.env._("This verified BPJS Kesehatan scope is not assigned to you.")
            )

        mappings = scope.company_mapping_ids
        partial_reasons = []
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
                    "One or more mapped source companies are no longer verified."
                )
            )
        # The verified assignment authorizes these mapped company labels and
        # currencies, but does not grant direct source-company access.
        source_companies = valid_mappings.mapped("company_id").sudo()
        company_names = {company.id: company.name for company in source_companies}
        for mapping in valid_mappings:
            if not (mapping.branch_reference or "").strip():
                partial_reasons.append(
                    self.env._(
                        "The BPJS branch reference is missing for %s.",
                        company_names[mapping.company_id.id],
                    )
                )

        company_ids = valid_mappings.company_id.ids
        # Access is granted by the verified scope assignment above. Keep this
        # elevated read limited to finalized BPJS results in those mapped companies.
        Payslip = self.env["payroll.payslip"].sudo()
        report_month_domain = fields.Domain(
            "l10n_id_bpjs_kes_reporting_month", "=", self.reporting_month
        ) | (
            fields.Domain("l10n_id_bpjs_kes_reporting_month", "=", False)
            & fields.Domain("date_from", "=", self.reporting_month)
        )
        payslips = Payslip.search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "=", "done")
            & report_month_domain,
            order="company_id, employee_id, id",
        )
        unfinished_payslips = Payslip.search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "not in", ["done", "cancel"])
            & report_month_domain,
            order="company_id, employee_id, id",
        )
        mappings_by_company = {
            mapping.company_id.id: mapping for mapping in valid_mappings
        }
        rows = []
        result_company_ids = set()
        for payslip in payslips:
            mapping = mappings_by_company[payslip.company_id.id]
            payslip_reference = payslip.number or payslip.display_name
            refund_payslip = payslip.l10n_id_bpjs_kes_refund_original_id
            refund_reference = (
                refund_payslip.number or refund_payslip.display_name
                if refund_payslip
                else False
            )
            result_month = (
                payslip.l10n_id_bpjs_kes_reporting_month
                or payslip.date_from.replace(day=1)
            )
            for line in payslip.line_ids:
                result_kind = line.l10n_id_bpjs_kes_result_kind
                share = _STANDARD_SHARES.get(result_kind)
                if not share:
                    continue
                amount = -line.total if share in _EMPLOYEE_SHARES else line.total
                if payslip.credit_note:
                    amount = -amount
                rows.append(
                    {
                        "source_company_id": payslip.company_id.id,
                        "source_company_name": company_names[payslip.company_id.id],
                        "branch_reference": mapping.branch_reference,
                        "employee_name": payslip.employee_id.name,
                        "source_employee_id": payslip.employee_id.id,
                        "reporting_month": result_month,
                        "contribution_month": (
                            line.l10n_id_bpjs_kes_contribution_month
                            or payslip.date_from.replace(day=1)
                        ),
                        "source_payslip_id": payslip.id,
                        "source_payslip_reference": payslip_reference,
                        "source_record_kind": "payslip_line",
                        "source_record_id": line.id,
                        "source_record_reference": line.salary_rule_id.name,
                        "source_result_kind": result_kind,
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

            for adjustment in payslip.l10n_id_bpjs_kes_adjustment_ids:
                share = _ADJUSTMENT_SHARES[adjustment.share]
                amount = (
                    -adjustment.amount if payslip.credit_note else adjustment.amount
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
                        "reporting_month": result_month,
                        "contribution_month": adjustment.contribution_month,
                        "source_payslip_id": payslip.id,
                        "source_payslip_reference": payslip_reference,
                        "source_record_kind": "adjustment",
                        "source_record_id": adjustment.id,
                        "source_record_reference": adjustment.reason,
                        "source_result_kind": "adjustment_" + adjustment.share,
                        "share": share,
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
                lambda line: line.l10n_id_bpjs_kes_result_kind in _BPJS_RESULT_KINDS
            ):
                partial_reasons.append(
                    self.env._(
                        "%s has a BPJS Kesehatan payslip that is not finalized.",
                        company_names[payslip.company_id.id],
                    )
                )
                break
        for mapping in valid_mappings:
            if mapping.company_id.id not in result_company_ids:
                partial_reasons.append(
                    self.env._(
                        "No finalized BPJS Kesehatan result was found for %s.",
                        company_names[mapping.company_id.id],
                    )
                )

        line_model = self.env["l10n.id.bpjs.kes.group.report.line"]
        # Only the report generator can create or replace its read-only rows.
        line_model.sudo().search([("wizard_id", "=", self.id)]).unlink()
        if rows:
            line_model.sudo().create(
                [{**row, "wizard_id": self.id} for row in rows]
            )

        currencies = source_companies.currency_id
        same_currency = len(currencies) <= 1
        if not same_currency:
            partial_reasons.append(
                self.env._(
                    "Mapped companies use different currencies; "
                    "combined totals are withheld."
                )
            )
        currency = currencies[:1] or self.env.ref("base.IDR")
        totals = defaultdict(int)
        if same_currency:
            for row in rows:
                totals[row["share"]] += row["amount"]
        self.write(
            {
                "is_partial_scope": bool(partial_reasons),
                "partial_reason": "\n".join(dict.fromkeys(partial_reasons)),
                "currency_id": currency.id,
                "show_totals": same_currency,
                "employee_total": totals["employee"],
                "employer_total": totals["employer"],
                "additional_family_total": totals["additional_family"],
                "net_total": sum(totals.values()),
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("BPJS Kesehatan Group Report"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }


class BpjsKesGroupReportLine(models.TransientModel):
    _name = "l10n.id.bpjs.kes.group.report.line"
    _description = "Cross-company BPJS Kesehatan Report Row"
    _order = "source_company_id, employee_name, contribution_month, id"
    _rec_name = "source_payslip_reference"

    wizard_id = fields.Many2one(
        "l10n.id.bpjs.kes.group.report", required=True, ondelete="cascade", index=True
    )
    source_company_id = fields.Integer(required=True, readonly=True)
    source_company_name = fields.Char(readonly=True)
    branch_reference = fields.Char(readonly=True)
    employee_name = fields.Char(readonly=True)
    source_employee_id = fields.Integer(readonly=True)
    reporting_month = fields.Date(readonly=True)
    contribution_month = fields.Date(readonly=True)
    source_payslip_id = fields.Integer(readonly=True)
    source_payslip_reference = fields.Char(readonly=True)
    source_record_kind = fields.Selection(
        [("payslip_line", "Finalized payslip result"), ("adjustment", "Adjustment")],
        readonly=True,
    )
    source_record_id = fields.Integer(readonly=True)
    source_record_reference = fields.Char(readonly=True)
    source_result_kind = fields.Char(readonly=True)
    share = fields.Selection(
        [
            ("employee", "Employee"),
            ("employer", "Employer"),
            ("additional_family", "Additional-family employee"),
        ],
        readonly=True,
    )
    transaction_kind = fields.Selection(
        [
            ("contribution", "Contribution"),
            ("reversal", "Reversal"),
            ("adjustment", "Adjustment"),
            ("adjustment_reversal", "Adjustment reversal"),
        ],
        readonly=True,
    )
    reverses_reference = fields.Char(readonly=True)
    amount = fields.Monetary(currency_field="currency_id", readonly=True)
    currency_id = fields.Many2one("res.currency", required=True, readonly=True)
