from odoo import Command, fields, models
from odoo.exceptions import UserError

_ADJUSTMENT_SHARE_BY_RESULT_KIND = {
    "adjustment_employee": "employee",
    "adjustment_employer": "employer",
    "adjustment_additional_family_employee": "additional_family_employee",
}
_EMPLOYEE_ADJUSTMENT_SHARES = {"employee", "additional_family_employee"}


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        payslips_by_employee_contract = {}
        payslips_by_employee = {}
        for payslip in self:
            payslips_by_employee[payslip.employee_id.id] = payslip
            contract_ids = (
                payslip.contract_id.ids or payslip._get_employee_contracts().ids
            )
            for contract_id in contract_ids:
                payslips_by_employee_contract[(payslip.employee_id.id, contract_id)] = (
                    payslip
                )

        rules = self.env["payroll.salary.rule"].browse(
            list({line["salary_rule_id"] for line in lines_dict.values()})
        )
        rules_by_id = {rule.id: rule for rule in rules}
        for line in lines_dict.values():
            rule = rules_by_id[line["salary_rule_id"]]
            if not rule or not rule.l10n_id_bpjs_kes_result_kind:
                continue
            payslip = payslips_by_employee_contract.get(
                (line["employee_id"], line["contract_id"])
            ) or payslips_by_employee.get(line["employee_id"])
            if not payslip:
                raise UserError(
                    self.env._(
                        "Could not identify the payslip for a BPJS Kesehatan result "
                        "line."
                    )
                )
            if (
                not payslip._l10n_id_pph21_result_rules()
                or not payslip.l10n_id_pph21_payment_date
            ):
                continue
            line["l10n_id_pph21_classification"] = (
                payslip._l10n_id_pph21_bpjs_kes_classification(
                    rule.l10n_id_bpjs_kes_result_kind
                )
            )
        return lines_dict

    def _l10n_id_pph21_bpjs_kes_classification(self, result_kind):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 21 payment or due date before calculating withholding."
                )
            )
        profile = self.env["l10n.id.payroll.pph21.employee.profile"]._get_for_employee(
            self.employee_id,
            payment_date.year,
        )
        mapping = self.env[
            "l10n.id.payroll.pph21.bpjs.kes.classification"
        ]._get_for_result(
            profile.employee_category,
            self.l10n_id_pph21_payment_method,
            result_kind,
        )
        if not mapping:
            raise UserError(
                self.env._(
                    "Configure a BPJS Kesehatan PPh treatment mapping for "
                    "%(result_kind)s, "
                    "%(employee_category)s employees, and %(payment_method)s payments.",
                    result_kind=result_kind,
                    employee_category=profile.employee_category,
                    payment_method=self.l10n_id_pph21_payment_method
                    or self.env._("unset"),
                )
            )
        return mapping.classification

    def _l10n_id_pph21_source_line_values(self, lines_dict):
        self.ensure_one()
        source_lines, _taxable_gross = super()._l10n_id_pph21_source_line_values(
            lines_dict
        )
        line_values = [
            values
            for values in lines_dict.values()
            if values.get("employee_id") == self.employee_id.id
        ]
        rules = self.env["payroll.salary.rule"].browse(
            list({values["salary_rule_id"] for values in line_values})
        )
        rules_by_id = {rule.id: rule for rule in rules}
        remaining_source_lines = list(source_lines)
        for values in line_values:
            rule = rules_by_id[values["salary_rule_id"]]
            bpjs_result_kind = rule.l10n_id_bpjs_kes_result_kind
            if rule.l10n_id_pph21_result_kind or not bpjs_result_kind:
                continue
            source_line = next(
                (
                    source_line
                    for source_line in remaining_source_lines
                    if source_line["salary_rule_id"] == rule.id
                    and source_line.get("contract_id") == values.get("contract_id")
                    and source_line["amount"] == values["total"]
                ),
                False,
            )
            if not source_line:
                continue
            remaining_source_lines.remove(source_line)
            source_line.update(
                {
                    "classification": values.get(
                        "l10n_id_pph21_classification"
                    )
                    or self._l10n_id_pph21_bpjs_kes_classification(
                        bpjs_result_kind
                    ),
                    "bpjs_result_kind": bpjs_result_kind,
                    "source_employee_id": values["employee_id"],
                    "source_company_id": values.get("l10n_id_bpjs_kes_company_id")
                    or self.company_id.id,
                    "bpjs_contribution_month": values.get(
                        "l10n_id_bpjs_kes_contribution_month"
                    )
                    or self.date_from,
                    "bpjs_reporting_month": self.l10n_id_bpjs_kes_reporting_month,
                    "bpjs_is_reversal": self.credit_note,
                    "bpjs_adjustment_"
                    "details": self._l10n_id_pph21_bpjs_kes_adjustment_details(
                        bpjs_result_kind
                    ),
                }
            )
        taxable_gross = sum(
            line["amount"]
            for line in source_lines
            if line["classification"] == "taxable_income"
        )
        return source_lines, self.company_id.currency_id.round(taxable_gross)

    def _l10n_id_pph21_bpjs_kes_adjustment_details(self, result_kind):
        self.ensure_one()
        share = _ADJUSTMENT_SHARE_BY_RESULT_KIND.get(result_kind)
        if not share:
            return []
        adjustments = self.l10n_id_bpjs_kes_adjustment_ids.filtered(
            lambda adjustment: adjustment.share == share
        )
        return [
            {
                "share": adjustment.share,
                "amount": -adjustment.amount
                if share in _EMPLOYEE_ADJUSTMENT_SHARES
                else adjustment.amount,
                "contribution_month": fields.Date.to_string(
                    adjustment.contribution_month
                ),
                "reason": adjustment.reason,
                "reversal_of_id": adjustment.reversal_of_id.id or False,
            }
            for adjustment in adjustments
        ]

    def _l10n_id_pph21_snapshot_values(self, values):
        snapshot_values = super()._l10n_id_pph21_snapshot_values(values)
        source_line_commands = []
        for source_line, command in zip(
            values["source_lines"], snapshot_values["source_line_ids"], strict=False
        ):
            source_line_values = command[2].copy()
            for field_name in (
                "bpjs_result_kind",
                "source_employee_id",
                "source_company_id",
                "bpjs_contribution_month",
                "bpjs_reporting_month",
                "bpjs_is_reversal",
                "bpjs_adjustment_details",
            ):
                if field_name in source_line:
                    source_line_values[field_name] = source_line[field_name]
            source_line_commands.append(Command.create(source_line_values))
        snapshot_values["source_line_ids"] = source_line_commands
        return snapshot_values
