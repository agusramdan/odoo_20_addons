from odoo import Command
from odoo.tests import Form
from odoo.addons.base.tests.common import BaseCommon


class TestDailyWageBasis(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_daily_wage_basis_computes_through_regular_payslip(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Daily Wage Employee",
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
            employee_form.l10n_id_wage_basis = "daily"
            employee_form.l10n_id_daily_wage = 125_000

        self.assertEqual(version.l10n_id_wage_basis, "daily")
        self.assertEqual(version.l10n_id_daily_wage, 125_000)

        setup = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        action = setup.action_create_structure()
        structure = self.env["payroll.structure"].browse(action["res_id"])
        payslip = self.env["payroll.payslip"].with_company(company).create(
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
                            "name": "Normal Work Days",
                            "code": "WORK100",
                            "number_of_days": 5,
                            "number_of_hours": 40,
                            "contract_id": version.id,
                        }
                    )
                ],
            }
        )

        payslip.compute_sheet()
        payslip.action_payslip_done()

        basic_wage = payslip.line_ids.filtered(
            lambda line: line.code == "BASIC_WAGE"
        )
        self.assertEqual(payslip.l10n_id_wage_basis, "daily")
        self.assertEqual(payslip.state, "done")
        self.assertEqual(payslip.contract_id, version)
        self.assertEqual(len(basic_wage), 1)
        self.assertEqual(basic_wage.amount, 125_000)
        self.assertEqual(basic_wage.quantity, 5)
        self.assertEqual(basic_wage.total, 625_000)
