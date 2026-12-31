from datetime import date

from odoo import Command
from odoo.tests import Form

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsKesConsolidated(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_standard_contribution_runs_from_core_payroll_addon(self):
        idr = self.env.ref("base.IDR")
        idr.sudo().active = True
        company = self.env["res.company"].create(
            {"name": "Consolidated JKN Company", "currency_id": idr.id}
        )
        workplace = self.env["hr.work.location"].with_company(company).create(
            {"name": "Consolidated JKN Workplace", "company_id": company.id}
        )
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Consolidated JKN Employee", "company_id": company.id}
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "wage": 10_000_000,
                "work_location_id": workplace.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": workplace.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        with Form(
            self.env["l10n.id.bpjs.kes.participation"].with_company(company)
        ) as form:
            form.employee_id = employee
            form.company_id = company
            form.status = "applicable"
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)
        with Form(self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company)) as form:
            form.company_id = company
            form.floor_type = "regional"
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)
        rules = self.env["payroll.salary.rule"].browse(
            [
                self.env.ref("l10n_id_payroll.salary_rule_standard_employee").id,
                self.env.ref("l10n_id_payroll.salary_rule_standard_employer").id,
            ]
        )
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": "Consolidated JKN Structure",
                "rule_ids": [Command.set(rules.ids)],
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "date_from": date(2026, 12, 1),
                "date_to": date(2026, 12, 31),
            }
        )

        payslip.compute_sheet()

        employee_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employee"
        )
        employer_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employer"
        )
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)
