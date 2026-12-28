from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21SalaryRuleTaxClassification(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def _make_rule(self, name, code, amount_expression, classification=False):
        category = (
            self.env["payroll.salary.rule.category"]
            .with_company(self.env.company)
            .create(
                {
                    "name": f"{name} Category",
                    "code": f"{code}_CATEGORY",
                }
            )
        )
        rule = (
            self.env["payroll.salary.rule"]
            .with_company(self.env.company)
            .create(
                {
                    "name": name,
                    "code": code,
                    "category_id": category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": amount_expression,
                }
            )
        )
        if classification:
            with Form(rule) as form:
                form.l10n_id_pph21_classification = classification
            rule = form.save()
        return rule

    def _make_payslip(self, rules, *, fixed_allowance=0):
        company = self.env.company
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Classified Result Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version_values = {
            "contract_date_start": "2026-01-01",
            "wage": 8_000_000,
        }
        if fixed_allowance:
            version_values["l10n_id_fixed_allowance_ids"] = [
                Command.create(
                    {
                        "name": "Fixed Result Allowance",
                        "amount_type": "fixed",
                        "amount": fixed_allowance,
                    }
                )
            ]
        version.write(version_values)
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Classification Structure",
                    "rule_ids": [Command.set(rules.ids)],
                }
            )
        )
        return self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            }
        ), version

    def test_rule_classification_is_stable_when_its_editable_code_changes(self):
        rule = self._make_rule(
            "PPh 21 Taxable Salary",
            "PPH_TAXABLE_SALARY",
            "result = 5000000",
            "taxable_income",
        )

        with Form(rule) as form:
            form.code = "SALARY_CODE_CHANGED"
        rule = form.save()
        payslip, _version = self._make_payslip(rule)

        payslip.compute_sheet()

        result_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == rule
        )
        self.assertEqual(rule.l10n_id_pph21_classification, "taxable_income")
        self.assertEqual(len(result_line), 1)
        self.assertEqual(result_line.salary_rule_id, rule)
        self.assertEqual(result_line.l10n_id_pph21_classification, "taxable_income")
        self.assertEqual(result_line.total, 5_000_000)
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 5_000_000)

    def test_each_configured_tax_classification_is_copied_to_its_result(self):
        rules = self.env["payroll.salary.rule"]
        for name, code, amount, classification in (
            ("Taxable Income", "PPH_TAXABLE", 100_000, "taxable_income"),
            ("Non-Taxable Income", "PPH_NON_TAXABLE", 200_000, "non_taxable_income"),
            ("Permitted Deduction", "PPH_DEDUCTION", -10_000, "permitted_deduction"),
            ("Outside PPh 21", "PPH_OUTSIDE", 300_000, "outside_pph21"),
        ):
            rules |= self._make_rule(name, code, f"result = {amount}", classification)
        payslip, _version = self._make_payslip(rules)

        payslip.compute_sheet()

        results_by_rule = {
            line.salary_rule_id.code: line
            for line in payslip.line_ids.filtered(
                lambda line: line.salary_rule_id in rules
            )
        }
        self.assertEqual(
            {
                code: line.l10n_id_pph21_classification
                for code, line in results_by_rule.items()
            },
            {
                "PPH_TAXABLE": "taxable_income",
                "PPH_NON_TAXABLE": "non_taxable_income",
                "PPH_DEDUCTION": "permitted_deduction",
                "PPH_OUTSIDE": "outside_pph21",
            },
        )
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 100_000)

    def test_unclassified_paid_result_stops_payslip_calculation_with_rule_identity(
        self,
    ):
        rule = self._make_rule(
            "Unclassified Allowance Result",
            "UNCLASSIFIED_ALLOWANCE_RESULT",
            "result = 250000",
        )
        payslip, _version = self._make_payslip(rule)

        with (
            self.assertRaisesRegex(UserError, "Unclassified Allowance Result"),
            self.cr.savepoint(),
        ):
            payslip.compute_sheet()

    def test_taxable_gross_uses_the_calculated_allowance_result_once(self):
        rule = self._make_rule(
            "Prorated Fixed Allowance Result",
            "PRORATED_FIXED_ALLOWANCE_RESULT",
            "result = contract.l10n_id_fixed_allowance_total * 0.75",
            "taxable_income",
        )
        payslip, version = self._make_payslip(rule, fixed_allowance=1_200_000)

        payslip.compute_sheet()

        allowance_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == rule
        )
        self.assertEqual(version.l10n_id_fixed_allowance_total, 1_200_000)
        self.assertEqual(allowance_line.total, 900_000)
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 900_000)
