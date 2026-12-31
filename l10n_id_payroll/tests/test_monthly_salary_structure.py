from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestMonthlySalaryStructure(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_setup_action_reuses_company_structure_without_overwriting_edits(self):
        company = self.env.company
        Setup = self.env["l10n.id.payroll.monthly.structure.setup"]
        Structure = self.env["payroll.structure"].with_company(company)
        Rule = self.env["payroll.salary.rule"].with_company(company)
        Category = self.env["payroll.salary.rule.category"].with_company(company)
        structure_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "ID_MONTHLY"),
        ]
        rule_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "BASIC_WAGE"),
        ]
        allowance_rule_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "FIXED_ALLOWANCES"),
        ]
        proration_rule_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "PRORATION"),
        ]
        category_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "BASIC_WAGE"),
        ]
        allowance_category_domain = [
            ("company_id", "=", company.id),
            ("code", "=", "ALW"),
        ]
        structure_count = Structure.search_count(structure_domain)
        rule_count = Rule.search_count(rule_domain)
        allowance_rule_count = Rule.search_count(allowance_rule_domain)
        proration_rule_count = Rule.search_count(proration_rule_domain)
        category_count = Category.search_count(category_domain)
        allowance_category_count = Category.search_count(allowance_category_domain)

        with Form(
            Setup,
            view="l10n_id_payroll.l10n_id_payroll_monthly_structure_setup_view_form",
        ) as setup_form:
            setup_form.company_id = company
        setup = setup_form.record
        first_action = setup.action_create_structure()
        structure = Structure.browse(first_action["res_id"])
        rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "BASIC_WAGE"
        )
        allowance_rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "FIXED_ALLOWANCES"
        )
        proration_rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "PRORATION"
        )
        deduction_rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "EMPLOYEE_DEDUCTION"
        )
        category = rule.category_id

        structure.name = "Company Monthly Pay Structure"
        rule.name = "Company Basic Salary"
        rule.amount_python_compute = "result = contract.wage * 1.1"
        category.name = "Company Wage Category"
        allowance_rule.name = "Company Allowance Results"
        allowance_rule.amount_python_compute = "result = 1\nresult_rate = 75"
        proration_rule.name = "Company Proration"
        proration_rule.amount_python_compute = "result = 80"
        deduction_rule.name = "Company Authorized Deduction"
        deduction_rule.amount_python_compute = (
            "result = inputs.EMPLOYEE_DEDUCTION.amount * 2"
        )

        second_action = setup.action_create_structure()

        self.assertEqual(second_action["res_id"], structure.id)
        self.assertEqual(Structure.search_count(structure_domain), structure_count + 1)
        self.assertEqual(Rule.search_count(rule_domain), rule_count + 1)
        self.assertEqual(
            Rule.search_count(allowance_rule_domain), allowance_rule_count + 1
        )
        self.assertEqual(
            Rule.search_count(proration_rule_domain), proration_rule_count + 1
        )
        self.assertEqual(Category.search_count(category_domain), category_count + 1)
        self.assertEqual(
            Category.search_count(allowance_category_domain),
            allowance_category_count + 1,
        )
        self.assertEqual(structure.name, "Company Monthly Pay Structure")
        self.assertEqual(rule.name, "Company Basic Salary")
        self.assertEqual(rule.amount_python_compute, "result = contract.wage * 1.1")
        self.assertEqual(category.name, "Company Wage Category")
        self.assertEqual(allowance_rule.name, "Company Allowance Results")
        self.assertEqual(
            allowance_rule.amount_python_compute, "result = 1\nresult_rate = 75"
        )
        self.assertEqual(proration_rule.name, "Company Proration")
        self.assertEqual(proration_rule.amount_python_compute, "result = 80")
        self.assertEqual(deduction_rule.name, "Company Authorized Deduction")
        self.assertEqual(
            deduction_rule.amount_python_compute,
            "result = inputs.EMPLOYEE_DEDUCTION.amount * 2",
        )

    def test_company_creates_and_assigns_monthly_basic_wage_structure(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Monthly Structure Employee",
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

        wizard = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        action = wizard.action_create_structure()
        structure = self.env["payroll.structure"].browse(action["res_id"])
        rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "BASIC_WAGE"
        )
        proration_rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "PRORATION"
        )
        allowance_rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "FIXED_ALLOWANCES"
        )

        self.assertEqual(structure.company_id, company)
        self.assertEqual(rule.company_id, company)
        self.assertEqual(rule.code, "BASIC_WAGE")
        self.assertEqual(
            rule.amount_python_compute,
            (
                "if contract.l10n_id_wage_basis == 'daily':\n"
                "    result = contract.l10n_id_daily_wage\n"
                "    result_qty = worked_days.WORK100 and "
                "worked_days.WORK100.number_of_days or 0\n"
                "elif contract.l10n_id_wage_basis == 'hourly':\n"
                "    result = contract.l10n_id_hourly_wage\n"
                "    result_qty = worked_days.WORK100 and "
                "worked_days.WORK100.number_of_hours or 0\n"
                "elif contract.l10n_id_wage_basis == 'unit_result':\n"
                "    result = contract.l10n_id_unit_result_wage\n"
                "    result_qty = worked_days.UNIT_RESULT and "
                "worked_days.UNIT_RESULT.number_of_days or 0\n"
                "else:\n"
                "    result = contract.wage\n"
                "    result_rate = PRORATION"
            ),
        )
        self.assertEqual(proration_rule.company_id, company)
        self.assertFalse(proration_rule.appears_on_payslip)
        self.assertEqual(proration_rule.amount_python_compute, "result = 100")
        self.assertEqual(allowance_rule.company_id, company)
        self.assertTrue(allowance_rule.l10n_id_fixed_allowance_results)

        rule.name = "Company Basic Wage"
        with Form(
            employee.with_context(version_id=version.id), view="hr.view_employee_form"
        ) as employee_form:
            employee_form.payroll_struct_id = structure

        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            }
        )
        payslip.action_payslip_done()

        basic_wage = payslip.line_ids.filtered(lambda line: line.code == "BASIC_WAGE")
        employee_deduction = payslip.line_ids.filtered(
            lambda line: line.code == "EMPLOYEE_DEDUCTION"
        )
        employer_cost = payslip.line_ids.filtered(
            lambda line: line.code == "EMPLOYER_COST"
        )
        net_pay = payslip.line_ids.filtered(lambda line: line.code == "NET_PAY")
        self.assertEqual(basic_wage.name, "Company Basic Wage")
        self.assertEqual(basic_wage.total, 8_000_000)
        self.assertEqual(employee_deduction.total, 0)
        self.assertEqual(employer_cost.total, 0)
        self.assertEqual(net_pay.total, 8_000_000)
        self.assertEqual(payslip.state, "done")

    def test_company_deductions_and_employer_costs_are_separate_from_net_pay(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Monthly Deduction Employee",
                "company_id": company.id,
            }
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_schedule_pay": "monthly",
                "l10n_id_fixed_allowance_ids": [
                    Command.create(
                        {
                            "name": "Housing",
                            "amount_type": "percentage",
                            "percentage": 10,
                        }
                    ),
                    Command.create(
                        {
                            "name": "Transport",
                            "amount_type": "fixed",
                            "amount": 200_000,
                        }
                    ),
                ],
            }
        )

        with Form(
            self.env["l10n.id.payroll.monthly.structure.setup"],
            view="l10n_id_payroll.l10n_id_payroll_monthly_structure_setup_view_form",
        ) as setup_form:
            setup_form.company_id = company
        structure = self.env["payroll.structure"].browse(
            setup_form.record.action_create_structure()["res_id"]
        )
        rules_by_code = {rule.code: rule for rule in structure.rule_ids}

        self.assertEqual(
            set(rules_by_code),
            {
                "BASIC_WAGE",
                "PRORATION",
                "FIXED_ALLOWANCES",
                "EMPLOYEE_DEDUCTION",
                "EMPLOYER_COST",
                "NET_PAY",
            },
        )
        self.assertEqual(
            rules_by_code["EMPLOYEE_DEDUCTION"].input_ids.mapped("code"),
            ["EMPLOYEE_DEDUCTION"],
        )
        self.assertEqual(
            rules_by_code["EMPLOYER_COST"].input_ids.mapped("code"),
            ["EMPLOYER_COST"],
        )

        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
                "input_line_ids": [
                    Command.create(
                        {
                            "name": "Company employee deduction",
                            "code": "EMPLOYEE_DEDUCTION",
                            "amount": 200_000,
                            "contract_id": version.id,
                        }
                    ),
                    Command.create(
                        {
                            "name": "Company employer cost",
                            "code": "EMPLOYER_COST",
                            "amount": 300_000,
                            "contract_id": version.id,
                        }
                    ),
                ],
            }
        )
        payslip.action_payslip_done()

        allowance_lines = payslip.line_ids.filtered(
            lambda line: line.appears_on_payslip
            and line.salary_rule_id.l10n_id_fixed_allowance_results
        )
        lines_by_code = {
            line.code: line
            for line in payslip.line_ids
            if line.appears_on_payslip
            and not line.salary_rule_id.l10n_id_fixed_allowance_results
        }
        self.assertEqual(lines_by_code["BASIC_WAGE"].total, 8_000_000)
        self.assertEqual(sum(allowance_lines.mapped("total")), 1_000_000)
        self.assertEqual(lines_by_code["EMPLOYEE_DEDUCTION"].total, 200_000)
        self.assertEqual(lines_by_code["EMPLOYER_COST"].total, 300_000)
        self.assertEqual(lines_by_code["NET_PAY"].total, 8_800_000)
        self.assertEqual(payslip.state, "done")

    def test_company_structure_and_payroll_results_are_isolated(self):
        company = self.env.company
        other_company = self.env["res.company"].sudo().create(
            {"name": "Other Monthly Structure Company"}
        )
        Setup = self.env["l10n.id.payroll.monthly.structure.setup"]
        own_action = Setup.create({"company_id": company.id}).action_create_structure()
        other_action = (
            Setup.sudo()
            .with_company(other_company)
            .create({"company_id": other_company.id})
            .action_create_structure()
        )
        own_structure = self.env["payroll.structure"].browse(own_action["res_id"])
        other_structure = self.env["payroll.structure"].sudo().browse(
            other_action["res_id"]
        )
        own_rule = own_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "BASIC_WAGE"
        )
        own_proration_rule = own_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "PRORATION"
        )
        other_rule = other_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "BASIC_WAGE"
        )
        other_proration_rule = other_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "PRORATION"
        )
        own_allowance_rule = own_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "FIXED_ALLOWANCES"
        )
        other_allowance_rule = other_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "FIXED_ALLOWANCES"
        )
        own_deduction_rule = own_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "EMPLOYEE_DEDUCTION"
        )
        other_deduction_rule = other_structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.code == "EMPLOYEE_DEDUCTION"
        )

        self.assertNotEqual(own_rule.id, other_rule.id)
        self.assertNotEqual(own_proration_rule.id, other_proration_rule.id)
        self.assertNotEqual(own_allowance_rule.id, other_allowance_rule.id)
        self.assertNotEqual(own_deduction_rule.id, other_deduction_rule.id)
        self.assertEqual(own_rule.company_id.id, company.id)
        self.assertEqual(other_rule.company_id.id, other_company.id)
        self.assertEqual(own_proration_rule.company_id.id, company.id)
        self.assertEqual(other_proration_rule.company_id.id, other_company.id)
        self.assertEqual(own_allowance_rule.company_id.id, company.id)
        self.assertEqual(other_allowance_rule.company_id.id, other_company.id)
        self.assertEqual(own_deduction_rule.company_id.id, company.id)
        self.assertEqual(other_deduction_rule.company_id.id, other_company.id)
        self.assertTrue(own_allowance_rule.l10n_id_fixed_allowance_results)
        self.assertTrue(other_allowance_rule.l10n_id_fixed_allowance_results)
        own_rule.name = "Company Basic Wage"
        self.assertEqual(other_rule.name, "Basic Wage")
        own_allowance_rule.name = "Company Allowance Rules"
        self.assertEqual(other_allowance_rule.name, "Fixed Allowance Entitlements")
        own_deduction_rule.name = "Own Employee Deduction"
        self.assertEqual(other_deduction_rule.name, "Employee Deduction")
        own_proration_rule.name = "Own Proration"
        self.assertEqual(other_proration_rule.name, "Proration")

        Employee = self.env["hr.employee"].sudo()
        own_employee = Employee.with_company(company).create(
            {"name": "Own Structure Employee", "company_id": company.id}
        )
        other_employee = Employee.with_company(other_company).create(
            {
                "name": "Other Structure Employee",
                "company_id": other_company.id,
            }
        )
        own_version = own_employee.version_id
        other_version = other_employee.version_id
        own_version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_struct_id": own_structure.id,
                "l10n_id_fixed_allowance_ids": [
                    Command.create({"name": "Own Housing", "amount": 100})
                ],
            }
        )
        other_version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_struct_id": other_structure.id,
                "l10n_id_fixed_allowance_ids": [
                    Command.create({"name": "Other Housing", "amount": 200})
                ],
            }
        )
        Payslip = self.env["payroll.payslip"].sudo()
        own_payslip = Payslip.with_company(company).create(
            {
                "employee_id": own_employee.id,
                "contract_id": own_version.id,
                "struct_id": own_structure.id,
                "company_id": company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            }
        )
        other_payslip = Payslip.with_company(other_company).create(
            {
                "employee_id": other_employee.id,
                "contract_id": other_version.id,
                "struct_id": other_structure.id,
                "company_id": other_company.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            }
        )
        own_payslip.action_payslip_done()
        other_payslip.action_payslip_done()
        own_line = own_payslip.line_ids.filtered(
            lambda line: line.code == "BASIC_WAGE"
        )
        other_line = other_payslip.line_ids.filtered(
            lambda line: line.code == "BASIC_WAGE"
        )
        self.assertEqual(own_line.name, "Company Basic Wage")
        self.assertEqual(other_line.name, "Basic Wage")
        self.assertEqual(own_line.total, 8_000_000)
        self.assertEqual(other_line.total, 8_000_000)
        own_allowance_line = own_payslip.line_ids.filtered(
            lambda line: line.name == "Own Housing" and line.appears_on_payslip
        )
        other_allowance_line = other_payslip.line_ids.filtered(
            lambda line: line.name == "Other Housing" and line.appears_on_payslip
        )
        self.assertEqual(own_allowance_line.total, 100)
        self.assertEqual(other_allowance_line.total, 200)

        payroll_user = new_test_user(
            self.env,
            login="monthly_structure_company_user",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        restricted_structures = self.env["payroll.structure"].with_user(
            payroll_user
        ).with_context(allowed_company_ids=[company.id])
        self.assertEqual(
            restricted_structures.search(
                [("id", "in", [own_structure.id, other_structure.id])]
            ).ids,
            [own_structure.id],
        )
        with self.assertRaises(AccessError):
            restricted_structures.browse(other_structure.id).read(["name"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_structures.browse(other_structure.id).write(
                {"name": "Unauthorized Structure Edit"}
            )

        restricted_rules = self.env["payroll.salary.rule"].with_user(
            payroll_user
        ).with_context(allowed_company_ids=[company.id])
        self.assertEqual(
            restricted_rules.search(
                [
                    (
                        "id",
                        "in",
                        [
                            own_rule.id,
                            other_rule.id,
                            own_proration_rule.id,
                            other_proration_rule.id,
                            own_deduction_rule.id,
                            other_deduction_rule.id,
                        ],
                    )
                ]
            ).ids,
            [own_proration_rule.id, own_rule.id, own_deduction_rule.id],
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_rules.browse(other_rule.id).write(
                {"name": "Unauthorized Rule Edit"}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_rules.browse(other_proration_rule.id).write(
                {"name": "Unauthorized Proration Edit"}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_rules.browse(other_deduction_rule.id).write(
                {"name": "Unauthorized Deduction Edit"}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            self.env["l10n.id.payroll.monthly.structure.setup"].with_user(
                payroll_user
            ).with_context(allowed_company_ids=[company.id]).create(
                {"company_id": other_company.id}
            )

    def test_company_proration_applies_to_employment_and_unpaid_days(self):
        company = self.env.company
        with Form(
            self.env["l10n.id.payroll.monthly.structure.setup"],
            view="l10n_id_payroll.l10n_id_payroll_monthly_structure_setup_view_form",
        ) as setup_form:
            setup_form.company_id = company
        structure = self.env["payroll.structure"].browse(
            setup_form.record.action_create_structure()["res_id"]
        )
        rules_by_code = {rule.code: rule for rule in structure.rule_ids}
        proration_rule = rules_by_code["PRORATION"]
        self.assertEqual(proration_rule.company_id, company)
        self.assertFalse(proration_rule.appears_on_payslip)

        proration_rule.amount_python_compute = """period_days = (payslip.date_to - payslip.date_from).days + 1
start_date = max(payslip.date_from, contract.date_start)
end_date = min(payslip.date_to, contract.date_end or payslip.date_to)
service_days = max((end_date - start_date).days + 1, 0)
unpaid_days = worked_days.UNPAID and worked_days.UNPAID.number_of_days or 0
result = max(service_days - unpaid_days, 0) * 100 / period_days"""

        test_cases = [
            ("Mid-period Start Employee", "2026-04-16", False, 0, 15),
            ("Mid-period End Employee", "2026-04-01", "2026-04-15", 0, 15),
            ("Unpaid Absence Employee", "2026-04-01", False, 3, 27),
        ]
        for name, date_start, date_end, unpaid_days, paid_days in test_cases:
            employee = self.env["hr.employee"].with_company(company).create(
                {"name": name, "company_id": company.id}
            )
            version = employee.version_id
            version.write(
                {
                    "contract_date_start": date_start,
                    "contract_date_end": date_end,
                    "wage": 3_100_000,
                    "payroll_schedule_pay": "monthly",
                    "payroll_struct_id": structure.id,
                    "l10n_id_fixed_allowance_ids": [
                        Command.create({"name": "Housing", "amount": 310_000})
                    ],
                }
            )
            payslip_values = {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": "2026-04-01",
                "date_to": "2026-04-30",
            }
            if unpaid_days:
                payslip_values["worked_days_line_ids"] = [
                    Command.create(
                        {
                            "name": "Unpaid Leave",
                            "code": "UNPAID",
                            "number_of_days": unpaid_days,
                            "number_of_hours": unpaid_days * 8,
                            "contract_id": version.id,
                        }
                    )
                ]
            payslip = self.env["payroll.payslip"].with_company(company).create(
                payslip_values
            )
            payslip.action_payslip_done()

            lines_by_code = {
                line.code: line
                for line in payslip.line_ids
                if line.appears_on_payslip
                and not line.salary_rule_id.l10n_id_fixed_allowance_results
            }
            allowance_line = payslip.line_ids.filtered(
                lambda line: line.name == "Housing" and line.appears_on_payslip
            )
            proration_line = payslip.line_ids.filtered(
                lambda line: line.code == "PRORATION"
            )
            ratio = paid_days / 30
            self.assertAlmostEqual(
                lines_by_code["BASIC_WAGE"].total,
                3_100_000 * ratio,
                delta=1.0,
            )
            self.assertAlmostEqual(
                allowance_line.total, 310_000 * ratio, delta=1.0
            )
            self.assertEqual(allowance_line.l10n_id_full_monthly_amount, 310_000)
            self.assertEqual(version.l10n_id_fixed_allowance_total, 310_000)
            self.assertAlmostEqual(
                proration_line.total, ratio * 100, delta=0.01
            )
            self.assertFalse(proration_line.appears_on_payslip)
            self.assertAlmostEqual(
                lines_by_code["NET_PAY"].total,
                3_410_000 * ratio,
                delta=1.0,
            )
