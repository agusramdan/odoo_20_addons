from odoo import Command, fields, models
from odoo.exceptions import UserError

from .l10n_id_payroll_pph21_bpjs_ket_mapping import _RESULT_IDENTITIES

_PERMANENT_CLASSIFICATIONS = {
    "jht_employee": "permitted_deduction",
    "jht_employer": "non_taxable_income",
    "jkk_employer": "taxable_income",
    "jkm_employer": "taxable_income",
    "jp_employee": "permitted_deduction",
    "jp_employer": "non_taxable_income",
    "jht_employee_adjustment": "permitted_deduction",
    "jht_employer_adjustment": "non_taxable_income",
    "jkk_employer_adjustment": "taxable_income",
    "jkm_employer_adjustment": "taxable_income",
    "jp_employee_adjustment": "permitted_deduction",
    "jp_employer_adjustment": "non_taxable_income",
}


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        payslips_by_employee_contract = {}
        payslips_by_employee = {}
        profiles_by_context = {}
        result_contexts = []
        nonpermanent_methods = set()
        for payslip in self:
            payslips_by_employee[payslip.employee_id.id] = payslip
            contract_ids = (
                payslip.contract_id.ids or payslip._get_employee_contracts().ids
            )
            for contract_id in contract_ids:
                payslips_by_employee_contract[(payslip.employee_id.id, contract_id)] = (
                    payslip
                )

        for line in lines_dict.values():
            result_kind = line.get("l10n_id_bpjs_ket_result_kind")
            if not result_kind:
                continue
            payslip = payslips_by_employee_contract.get(
                (line["employee_id"], line["contract_id"])
            ) or payslips_by_employee.get(line["employee_id"])
            if not payslip or not payslip._l10n_id_pph21_result_rules():
                continue
            payment_date = fields.Date.to_date(payslip.l10n_id_pph21_payment_date)
            if not payment_date:
                continue
            profile_key = (payslip.employee_id.id, payment_date.year)
            profile = profiles_by_context.get(profile_key)
            if not profile:
                profile = self.env[
                    "l10n.id.payroll.pph21.employee.profile"
                ]._get_for_employee(
                    payslip.employee_id,
                    payment_date.year,
                )
                profiles_by_context[profile_key] = profile
            payment_method = payslip.l10n_id_pph21_payment_method
            if profile.employee_category == "non_permanent":
                nonpermanent_methods.add(payment_method)
            result_contexts.append(
                (line, payslip, profile.employee_category, payment_method)
            )

        mappings_by_key = {}
        if nonpermanent_methods:
            mappings = self.env["l10n.id.payroll.pph21.bpjs.ket.mapping"].search(
                [
                    ("employee_category", "=", "non_permanent"),
                    ("payment_method", "in", list(nonpermanent_methods)),
                    ("state", "=", "reviewed"),
                ]
            )
            mappings_by_key = {
                (
                    mapping.payment_method,
                    mapping.result_kind,
                    mapping.program,
                    mapping.share,
                ): mapping.classification
                for mapping in mappings
            }
        for line, payslip, employee_category, payment_method in result_contexts:
            line["l10n_id_pph21_classification"] = (
                payslip._l10n_id_pph21_bpjs_ket_classification(
                    employee_category,
                    payment_method,
                    line,
                    mappings_by_key,
                )
            )
        return lines_dict

    def _l10n_id_pph21_bpjs_ket_classification(
        self,
        employee_category,
        payment_method,
        line_values,
        mappings_by_key=None,
    ):
        self.ensure_one()
        result_kind = line_values.get("l10n_id_bpjs_ket_result_kind")
        program = line_values.get("l10n_id_bpjs_ket_program")
        share = line_values.get("l10n_id_bpjs_ket_share")
        if (program, share) != _RESULT_IDENTITIES.get(result_kind):
            raise UserError(
                self.env._(
                    "BPJS result metadata does not match its semantic result kind."
                )
            )
        if employee_category == "permanent":
            return _PERMANENT_CLASSIFICATIONS[result_kind]
        if employee_category == "non_permanent":
            return self.env[
                "l10n.id.payroll.pph21.bpjs.ket.mapping"
            ]._get_nonpermanent_classification(
                payment_method,
                result_kind,
                program,
                share,
                mappings_by_key,
            )
        raise UserError(
            self.env._(
                "Review the PPh 21 employee category before classifying BPJS results."
            )
        )

    def _l10n_id_pph21_source_line_values(self, lines_dict):
        source_lines, _taxable_gross = super()._l10n_id_pph21_source_line_values(
            lines_dict
        )
        result_lines = [
            line
            for line in lines_dict.values()
            if line.get("employee_id") == self.employee_id.id
            and line.get("l10n_id_bpjs_ket_result_kind")
        ]
        for source_line in source_lines:
            matching_lines = [
                line
                for line in result_lines
                if line["salary_rule_id"] == source_line["salary_rule_id"]
                and line.get("contract_id") == source_line.get("contract_id")
                and line["total"] == source_line["amount"]
            ]
            if not matching_lines:
                continue
            line = matching_lines[0]
            result_lines.remove(line)
            self._l10n_id_pph21_bpjs_ket_validate_provenance(line)
            source_line.update(
                {
                    "classification": line["l10n_id_pph21_classification"],
                    "employee_id": line["employee_id"],
                    "l10n_id_bpjs_ket_result_kind": line[
                        "l10n_id_bpjs_ket_result_kind"
                    ],
                    "l10n_id_bpjs_ket_program": line["l10n_id_bpjs_ket_program"],
                    "l10n_id_bpjs_ket_share": line["l10n_id_bpjs_ket_share"],
                    "l10n_id_bpjs_ket_employee_id": line["employee_id"],
                    "l10n_id_bpjs_ket_company_id": line["l10n_id_bpjs_ket_company_id"],
                    "l10n_id_bpjs_ket_contribution_month": line[
                        "l10n_id_bpjs_ket_contribution_month"
                    ],
                    "l10n_id_bpjs_ket_reporting_month": fields.Date.to_date(
                        self.l10n_id_bpjs_ket_reporting_month
                    ),
                    "l10n_id_bpjs_ket_adj"
                    "ustment_ids": self._l10n_id_pph21_bpjs_ket_adjustment_ids(line),
                }
            )
        taxable_gross = self.company_id.currency_id.round(
            sum(
                line["amount"]
                for line in source_lines
                if line["classification"] == "taxable_income"
            )
        )
        return source_lines, taxable_gross

    def _l10n_id_pph21_bpjs_ket_validate_provenance(self, line_values):
        self.ensure_one()
        contribution_month = fields.Date.to_date(
            line_values.get("l10n_id_bpjs_ket_contribution_month")
        )
        reporting_month = fields.Date.to_date(self.l10n_id_bpjs_ket_reporting_month)
        if (
            line_values.get("employee_id") != self.employee_id.id
            or line_values.get("l10n_id_bpjs_ket_company_id") != self.company_id.id
            or not contribution_month
            or contribution_month.day != 1
            or not reporting_month
            or reporting_month.day != 1
        ):
            raise UserError(
                self.env._(
                    "Complete the BPJS employee, company, contribution month, and "
                    "reporting month "
                    "before calculating PPh 21."
                )
            )

    def _l10n_id_pph21_bpjs_ket_adjustment_ids(self, line_values):
        raw_commands = line_values.get("l10n_id_bpjs_ket_adjustment_ids", [])
        adjustment_ids = set()
        for command in raw_commands:
            if command[0] == 4:
                adjustment_ids.add(command[1])
            elif command[0] == 6:
                adjustment_ids.update(command[2])
        return sorted(adjustment_ids)

    def _l10n_id_pph21_snapshot_values(self, values):
        snapshot_values = super()._l10n_id_pph21_snapshot_values(values)
        source_commands = []
        for source_line, command in zip(
            values["source_lines"], snapshot_values["source_line_ids"], strict=False
        ):
            command_values = dict(command[2])
            if source_line.get("l10n_id_bpjs_ket_result_kind"):
                command_values.update(
                    {
                        "l10n_id_bpjs_ket_result_kind": source_line[
                            "l10n_id_bpjs_ket_result_kind"
                        ],
                        "l10n_id_bpjs_ket_program": source_line[
                            "l10n_id_bpjs_ket_program"
                        ],
                        "l10n_id_bpjs_ket_share": source_line["l10n_id_bpjs_ket_share"],
                        "l10n_id_bpjs_ket_employee_id": source_line[
                            "l10n_id_bpjs_ket_employee_id"
                        ],
                        "l10n_id_bpjs_ket_company_id": source_line[
                            "l10n_id_bpjs_ket_company_id"
                        ],
                        "l10n_id_bpjs_ket_contribution_month": source_line[
                            "l10n_id_bpjs_ket_contribution_month"
                        ],
                        "l10n_id_bpjs_ket_reporting_month": source_line[
                            "l10n_id_bpjs_ket_reporting_month"
                        ],
                        "l10n_id_bpjs_ket_adjustment_ids": [
                            Command.set(
                                source_line.get("l10n_id_bpjs_ket_adjustment_ids", [])
                            )
                        ],
                    }
                )
            source_commands.append(Command.create(command_values))
        snapshot_values["source_line_ids"] = source_commands
        return snapshot_values
