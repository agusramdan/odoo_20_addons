from odoo import Command
from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form


class TestUnitResultWageBasis(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _create_unit_result_contract(self, company):
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Unit Result Wage Employee",
                "company_id": company.id,
            }
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_schedule_pay": "monthly",
            }
        )

        with Form(
            employee.with_context(version_id=version.id),
            view="hr.view_employee_form",
        ) as employee_form:
            employee_form.l10n_id_wage_basis = "unit_result"
            employee_form.l10n_id_unit_result_label = "finished item"
            employee_form.l10n_id_unit_result_wage = 25_000
        return employee, version

    def _create_structure(self, company):
        setup = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        action = setup.action_create_structure()
        return self.env["payroll.structure"].browse(action["res_id"])

    def _create_payslip(self, company, employee, version, structure, output):
        return self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
                "worked_days_line_ids": [
                    Command.create(
                        {
                            "name": output.get("name", "Finished item output"),
                            "code": output.get("code", "UNIT_RESULT"),
                            "number_of_days": output.get("quantity", 12),
                            "number_of_hours": 0,
                            "contract_id": version.id,
                        }
                    )
                ]
                if output
                else [],
            }
        )

    def test_setup_upgrades_known_hourly_formula_for_unit_result(self):
        company = self.env.company
        structure = self._create_structure(company)
        rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "BASIC_WAGE"
        )
        rule.amount_python_compute = (
            "if contract.l10n_id_wage_basis == 'daily':\n"
            "    result = contract.l10n_id_daily_wage\n"
            "    result_qty = worked_days.WORK100 and "
            "worked_days.WORK100.number_of_days or 0\n"
            "elif contract.l10n_id_wage_basis == 'hourly':\n"
            "    result = contract.l10n_id_hourly_wage\n"
            "    result_qty = worked_days.WORK100 and "
            "worked_days.WORK100.number_of_hours or 0\n"
            "else:\n"
            "    result = contract.wage\n"
            "    result_rate = PRORATION"
        )

        self._create_structure(company)

        self.assertIn(
            "elif contract.l10n_id_wage_basis == 'unit_result':",
            rule.amount_python_compute,
        )

    def test_unit_result_payslip_uses_contract_rate_and_keeps_output(self):
        company = self.env.company
        employee, version = self._create_unit_result_contract(company)
        structure = self._create_structure(company)
        payslip = self._create_payslip(
            company, employee, version, structure, {"quantity": 12}
        )

        payslip.compute_sheet()
        payslip.action_payslip_done()

        basic_wage = payslip.line_ids.filtered(
            lambda line: line.code == "BASIC_WAGE"
        )
        self.assertEqual(version.l10n_id_wage_basis, "unit_result")
        self.assertEqual(version.l10n_id_unit_result_label, "finished item")
        self.assertEqual(version.l10n_id_unit_result_wage, 25_000)
        self.assertEqual(payslip.l10n_id_wage_basis, "unit_result")
        self.assertEqual(payslip.contract_id, version)
        self.assertEqual(payslip.worked_days_line_ids.code, "UNIT_RESULT")
        self.assertEqual(payslip.worked_days_line_ids.number_of_days, 12)
        self.assertEqual(len(basic_wage), 1)
        self.assertEqual(basic_wage.amount, 25_000)
        self.assertEqual(basic_wage.quantity, 12)
        self.assertEqual(basic_wage.total, 300_000)

    def test_unit_result_payslip_requires_supported_positive_output(self):
        company = self.env.company
        employee, version = self._create_unit_result_contract(company)
        structure = self._create_structure(company)

        for output in (
            None,
            {"code": "UNSUPPORTED", "quantity": 12},
            {"quantity": 0},
            {"quantity": -1},
        ):
            payslip = self._create_payslip(
                company, employee, version, structure, output
            )
            with self.assertRaisesRegex(UserError, "supported unit/result output"):
                payslip.compute_sheet()

    def test_unit_result_contract_requires_label_and_positive_rate(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Invalid Unit Result Wage Employee",
                "company_id": company.id,
            }
        )
        version = employee.version_id

        with self.assertRaisesRegex(ValidationError, "unit/result label"):
            version.write(
                {
                    "l10n_id_wage_basis": "unit_result",
                    "l10n_id_unit_result_label": False,
                    "l10n_id_unit_result_wage": 25_000,
                }
            )

        with self.assertRaisesRegex(ValidationError, "positive unit/result rate"):
            version.write(
                {
                    "l10n_id_wage_basis": "unit_result",
                    "l10n_id_unit_result_label": "finished item",
                    "l10n_id_unit_result_wage": 0,
                }
            )
