from odoo import fields, models
from odoo.exceptions import AccessError, ValidationError

_RESULT_SHARES = {
    "jht_employee": ("jht", "employee"),
    "jht_employer": ("jht", "employer"),
    "jkk_employer": ("jkk", "employer"),
    "jkm_employer": ("jkm", "employer"),
    "jp_employee": ("jp", "employee"),
    "jp_employer": ("jp", "employer"),
}
_PROGRAM_LABELS = {"jht": "JHT", "jkk": "JKK", "jkm": "JKM", "jp": "JP"}
_SHARE_LABELS = {"employee": "Employee", "employer": "Employer"}
_JKP_STATUS_LABELS = {
    "applicable": "Applicable",
    "not_applicable": "Not applicable",
}
_PROGRAM_SHARES = {
    "jht": ("employee", "employer"),
    "jkk": ("employer",),
    "jkm": ("employer",),
    "jp": ("employee", "employer"),
}


class BpjsKetReconciliationSummaryReport(models.AbstractModel):
    _name = "report.l10n_id_payroll_bpjs_ket.bpjs_ket_reconciliation"
    _description = "BPJS Ketenagakerjaan Reconciliation Summary Report"

    def _get_report_values(self, docids, data=None):
        docs = (
            self.env["l10n.id.bpjs.ket.reconciliation.wizard"].browse(docids).exists()
        )
        docs.check_access("read")
        if len(docs) != 1:
            raise ValidationError(
                self.env._("Print one BPJS reconciliation summary at a time.")
            )
        wizard = docs
        company = wizard.company_id
        if company not in self.env.companies:
            raise AccessError(
                self.env._(
                    "You can only report on a company you are allowed to access."
                )
            )
        reporting_month = wizard.reporting_month
        if not reporting_month or reporting_month.day != 1:
            raise ValidationError(
                self.env._("Select the first day of the BPJS reporting month.")
            )

        report_month_domain = fields.Domain(
            "l10n_id_bpjs_ket_reporting_month", "=", reporting_month
        ) | (
            fields.Domain("l10n_id_bpjs_ket_reporting_month", "=", False)
            & fields.Domain("date_from", "=", reporting_month)
        )
        payslip_domain = (
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("state", "=", "done")
            & report_month_domain
        )
        payslip_model = self.env["payroll.payslip"]
        payslips = payslip_model.search(payslip_domain, order="employee_id, id")
        # Compare visible rows with the full company scope without exposing hidden
        # payslip data.
        all_company_payslips = payslip_model.sudo().search(payslip_domain)

        totals_by_program_share = {
            (program, share): 0
            for program, shares in _PROGRAM_SHARES.items()
            for share in shares
        }
        rows = []
        jkp_rows = []
        visible_reportable_payslip_ids = set()
        for payslip in payslips:
            transaction_month = (
                payslip.l10n_id_bpjs_ket_reporting_month
                or fields.Date.to_date(payslip.date_from).replace(day=1)
            )
            if transaction_month != reporting_month:
                continue
            bpjs_lines = payslip.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
            adjustments = payslip.l10n_id_bpjs_ket_contribution_adjustment_ids
            if not bpjs_lines and not adjustments:
                continue
            visible_reportable_payslip_ids.add(payslip.id)
            source_payslip = payslip.l10n_id_bpjs_ket_refund_original_id or payslip
            snapshots = source_payslip.l10n_id_bpjs_ket_snapshot_ids.sorted(
                lambda snapshot: (snapshot.calculated_at, snapshot.id), reverse=True
            )
            snapshot = snapshots[:1]
            jkp_source = (
                (snapshot.source_values or {})
                .get("employee", {})
                .get("participation", {})
                .get("jkp", {})
                if snapshot
                else {}
            )
            jkp_status = _JKP_STATUS_LABELS.get(
                jkp_source.get("status"), "Not recorded"
            )
            jkp_rows.append(
                {
                    "employee": payslip.employee_id.name,
                    "payslip": payslip.number or payslip.display_name,
                    "status": jkp_status,
                }
            )

            for line in bpjs_lines:
                result_kind = line.l10n_id_bpjs_ket_result_kind
                if result_kind not in _RESULT_SHARES:
                    continue
                program, share = _RESULT_SHARES[result_kind]
                amount = -line.total if share == "employee" else line.total
                if payslip.credit_note:
                    amount = -amount
                amount = int(company.currency_id.round(amount))
                totals_by_program_share[(program, share)] += amount
                rows.append(
                    {
                        "employee": payslip.employee_id.name,
                        "payslip": payslip.number or payslip.display_name,
                        "transaction": "Reversal"
                        if payslip.credit_note
                        else "Contribution",
                        "program": program,
                        "program_label": _PROGRAM_LABELS[program],
                        "share": share,
                        "share_label": _SHARE_LABELS[share],
                        "contribution_month": (
                            line.l10n_id_bpjs_ket_contribution_month
                            or fields.Date.to_date(payslip.date_from).replace(day=1)
                        ),
                        "reverses": (
                            payslip.l10n_id_bpjs_ket_refund_original_id.number
                            or payslip.l10n_id_bpjs_ket_refund_original_id.display_name
                            if payslip.l10n_id_bpjs_ket_refund_original_id
                            else False
                        ),
                        "reason": False,
                        "amount": amount,
                    }
                )

            for adjustment in adjustments:
                amount = (
                    -adjustment.amount if payslip.credit_note else adjustment.amount
                )
                amount = int(company.currency_id.round(amount))
                totals_by_program_share[(adjustment.program, adjustment.share)] += (
                    amount
                )
                original_adjustment = adjustment.reversal_of_id
                rows.append(
                    {
                        "employee": payslip.employee_id.name,
                        "payslip": payslip.number or payslip.display_name,
                        "transaction": "Adjustment reversal"
                        if original_adjustment
                        else "Adjustment",
                        "program": adjustment.program,
                        "program_label": _PROGRAM_LABELS[adjustment.program],
                        "share": adjustment.share,
                        "share_label": _SHARE_LABELS[adjustment.share],
                        "contribution_month": adjustment.contribution_month,
                        "reverses": (
                            original_adjustment.payslip_id.number
                            or original_adjustment.payslip_id.display_name
                            if original_adjustment
                            else False
                        ),
                        "reason": adjustment.reason,
                        "amount": amount,
                    }
                )

        totals_by_program = [
            {
                "program": program,
                "program_label": _PROGRAM_LABELS[program],
                "employee_amount": totals_by_program_share.get((program, "employee")),
                "employer_amount": totals_by_program_share.get((program, "employer")),
            }
            for program in ("jht", "jkk", "jkm", "jp")
        ]
        rows.sort(
            key=lambda row: (
                row["employee"],
                row["program"],
                row["share"],
                row["payslip"],
                row["transaction"],
            )
        )
        jkp_rows.sort(key=lambda row: (row["employee"], row["payslip"]))
        all_reportable_payslip_ids = {
            payslip.id
            for payslip in all_company_payslips
            if (
                payslip.l10n_id_bpjs_ket_reporting_month
                or fields.Date.to_date(payslip.date_from).replace(day=1)
            )
            == reporting_month
            and (
                payslip.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
                or payslip.l10n_id_bpjs_ket_contribution_adjustment_ids
            )
        }
        return {
            "doc_ids": docs.ids,
            "doc_model": "l10n.id.bpjs.ket.reconciliation.wizard",
            "docs": docs,
            "company": company,
            "reporting_month": reporting_month,
            "rows": rows,
            "jkp_rows": jkp_rows,
            "totals_by_program_share": totals_by_program_share,
            "totals_by_program": totals_by_program,
            "is_partial_scope": bool(
                all_reportable_payslip_ids - visible_reportable_payslip_ids
            ),
        }
