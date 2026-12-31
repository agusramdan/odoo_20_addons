from odoo import Command
from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import UserError
from odoo.tests import Form


class TestHourlyWageBasis(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_hourly_wage_basis_computes_from_supported_period_hours(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Hourly Wage Employee",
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
            employee_form.l10n_id_wage_basis = "hourly"
            employee_form.l10n_id_hourly_wage = 50_000

        self.assertEqual(version.l10n_id_wage_basis, "hourly")
        self.assertEqual(version.l10n_id_hourly_wage, 50_000)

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
                            "name": "Supported Regular Work",
                            "code": "WORK100",
                            "number_of_days": 4.5,
                            "number_of_hours": 36,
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
        self.assertEqual(payslip.l10n_id_wage_basis, "hourly")
        self.assertEqual(payslip.state, "done")
        self.assertEqual(payslip.contract_id, version)
        self.assertEqual(payslip.worked_days_line_ids.number_of_hours, 36)
        self.assertEqual(len(basic_wage), 1)
        self.assertEqual(basic_wage.amount, 50_000)
        self.assertEqual(basic_wage.quantity, 36)
        self.assertEqual(basic_wage.total, 1_800_000)

    def test_hourly_payslip_requires_positive_supported_period_hours(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Hourly Wage Employee With Invalid Hours",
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
            employee_form.l10n_id_wage_basis = "hourly"
            employee_form.l10n_id_hourly_wage = 50_000

        setup = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        action = setup.action_create_structure()
        structure = self.env["payroll.structure"].browse(action["res_id"])

        for hours in (None, 0, -1):
            worked_days_line_ids = []
            if hours is not None:
                worked_days_line_ids = [
                    Command.create(
                        {
                            "name": "Supported Regular Work",
                            "code": "WORK100",
                            "number_of_days": 1,
                            "number_of_hours": hours,
                            "contract_id": version.id,
                        }
                    )
                ]
            payslip = self.env["payroll.payslip"].with_company(company).create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "company_id": company.id,
                    "date_from": "2026-01-01",
                    "date_to": "2026-01-31",
                    "worked_days_line_ids": worked_days_line_ids,
                }
            )

            with self.assertRaisesRegex(UserError, "supported regular hours"):
                payslip.compute_sheet()
