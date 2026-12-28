from odoo import fields, models
from odoo.exceptions import AccessError, ValidationError

_RESULT_SHARES = {
    "standard_employee": ("employee", "Employee"),
    "standard_employer": ("employer", "Employer"),
    "additional_family_employee": ("additional_family", "Additional-family employee"),
}
_ADJUSTMENT_SHARES = {
    "employee": ("employee", "Employee"),
    "employer": ("employer", "Employer"),
    "additional_family_employee": ("additional_family", "Additional-family employee"),
}
_EMPLOYEE_SHARES = {"employee", "additional_family"}


class BpjsReconciliationSummaryReport(models.AbstractModel):
    _name = "report.l10n_id_payroll_bpjs_kes.bpjs_recon_summary"
    _description = "BPJS Kesehatan Reconciliation Summary Report"

    def _get_report_values(self, docids, data=None):
        docs = (
            self.env["l10n.id.bpjs.kes.reconciliation.wizard"].browse(docids).exists()
        )
        docs.check_access("read")
        if len(docs) != 1:
            raise ValidationError(
                self.env._("Print one BPJS reconciliation summary at a time.")
            )
        wizard = docs
        company = wizard.company_id
        if company not in self.env.user.company_ids:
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
            "l10n_id_bpjs_kes_reporting_month", "=", reporting_month
        ) | (
            fields.Domain("l10n_id_bpjs_kes_reporting_month", "=", False)
            & fields.Domain("date_from", "=", reporting_month)
        )
        payslips = self.env["payroll.payslip"].search(
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("state", "=", "done")
            & report_month_domain,
            order="employee_id, id",
        )

        rows = []
        totals = {"employee": 0, "employer": 0, "additional_family": 0}
        for payslip in payslips:
            transaction_month = (
                payslip.l10n_id_bpjs_kes_reporting_month
                or payslip.date_from.replace(day=1)
            )
            if transaction_month != reporting_month:
                continue
            for line in payslip.line_ids:
                result_kind = line.l10n_id_bpjs_kes_result_kind
                if result_kind not in _RESULT_SHARES:
                    continue
                share, share_label = _RESULT_SHARES[result_kind]
                amount = -line.total if share in _EMPLOYEE_SHARES else line.total
                if payslip.credit_note:
                    amount = -amount
                amount = int(company.currency_id.round(amount))
                totals[share] += amount
                rows.append(
                    {
                        "employee": payslip.employee_id.name,
                        "payslip": payslip.number or payslip.display_name,
                        "share": share,
                        "share_label": share_label,
                        "transaction_label": "Reversal"
                        if payslip.credit_note
                        else "Contribution",
                        "amount": amount,
                        "reporting_month": transaction_month,
                        "original_contribution_month": (
                            line.l10n_id_bpjs_kes_contribution_month
                            or payslip.date_from.replace(day=1)
                        ),
                        "reverses": (
                            payslip.l10n_id_bpjs_kes_refund_original_id.number
                            if payslip.l10n_id_bpjs_kes_refund_original_id
                            else False
                        ),
                        "reason": False,
                    }
                )

            for adjustment in payslip.l10n_id_bpjs_kes_adjustment_ids:
                share, share_label = _ADJUSTMENT_SHARES[adjustment.share]
                amount = adjustment.amount
                if payslip.credit_note:
                    amount = -amount
                amount = int(company.currency_id.round(amount))
                totals[share] += amount
                reversed_adjustment = adjustment.reversal_of_id
                rows.append(
                    {
                        "employee": payslip.employee_id.name,
                        "payslip": payslip.number or payslip.display_name,
                        "share": share,
                        "share_label": share_label,
                        "transaction_label": "Adjustment reversal"
                        if payslip.credit_note
                        else "Adjustment",
                        "amount": amount,
                        "reporting_month": transaction_month,
                        "original_contribution_month": adjustment.contribution_month,
                        "reverses": (
                            (
                                reversed_adjustment.payslip_id.number
                                or reversed_adjustment.payslip_id.display_name
                            )
                            if reversed_adjustment
                            else False
                        ),
                        "reason": adjustment.reason,
                    }
                )

        net = sum(totals.values())
        totals.update(
            {
                "net": net,
                "due": max(net, 0),
                "credit": max(-net, 0),
            }
        )
        return {
            "doc_ids": docs.ids,
            "doc_model": "l10n.id.bpjs.kes.reconciliation.wizard",
            "docs": docs,
            "company": company,
            "reporting_month": reporting_month,
            "rows": rows,
            "totals": totals,
            "is_partial_scope": not self.env.user.has_group(
                "payroll.group_payroll_manager"
            ),
        }
