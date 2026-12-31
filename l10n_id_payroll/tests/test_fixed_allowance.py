from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestFixedAllowance(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_salary_rule_shows_allowances_and_preserves_full_monthly_amount(self):
        idr = self.env.ref("base.IDR")
        idr.sudo().active = True
        company = self.env["res.company"].create(
            {"name": "Rupiah Company", "currency_id": idr.id}
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create({"name": "Allowance Employee", "company_id": company.id})
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "l10n_id_fixed_allowance_ids": [
                    Command.create(
                        {
                            "name": "Housing",
                            "amount_type": "percentage",
                            "percentage": 10,
                        }
                    ),
                    Command.create(
                        {"name": "Transport", "amount_type": "fixed", "amount": 200_000}
                    ),
                ],
            }
        )
        setup = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        action = setup.action_create_structure()
        structure = self.env["payroll.structure"].browse(action["res_id"])
        rule = structure.rule_ids.filtered(
            lambda salary_rule: salary_rule.l10n_id_fixed_allowance_results
        )
        self.assertEqual(len(rule), 1)
        rule.amount_python_compute = "result = 1\nresult_rate = 50"
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "date_from": "2026-01-16",
                    "date_to": "2026-01-31",
                }
            )
        )
        self.assertEqual(version.currency_id, idr)
        payslip.action_payslip_done()
        allowance_lines = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == rule and line.appears_on_payslip
        )
        self.assertEqual(allowance_lines.mapped("name"), ["Housing", "Transport"])
        self.assertEqual(allowance_lines.mapped("amount"), [800_000, 200_000])
        self.assertEqual(allowance_lines.mapped("rate"), [50, 50])
        self.assertEqual(allowance_lines.mapped("total"), [400_000, 100_000])
        self.assertEqual(
            allowance_lines.mapped("l10n_id_full_monthly_amount"), [800_000, 200_000]
        )
        aggregate_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == rule and not line.appears_on_payslip
        )
        self.assertEqual(aggregate_line.code, "FIXED_ALLOWANCES")
        self.assertEqual(aggregate_line.total, 500_000)
        self.assertEqual(payslip.state, "done")

    def test_new_version_copies_allowances_without_changing_history(self):
        company = self.env.company
        employee = self.env["hr.employee"].create(
            {
                "name": "Versioned Allowance Employee",
                "company_id": company.id,
            }
        )
        setup = self.env["l10n.id.payroll.monthly.structure.setup"].create(
            {"company_id": company.id}
        )
        structure_action = setup.action_create_structure()
        structure = self.env["payroll.structure"].browse(structure_action["res_id"])
        previous = employee.version_id
        previous.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_struct_id": structure.id,
                "l10n_id_fixed_allowance_ids": [
                    Command.create(
                        {
                            "name": "Housing",
                            "amount_type": "percentage",
                            "percentage": 10,
                        }
                    ),
                    Command.create(
                        {"name": "Transport", "amount_type": "fixed", "amount": 200_000}
                    ),
                ],
            }
        )
        later = employee.create_version(
            {"date_version": "2026-02-01", "wage": 10_000_000}
        )
        self.assertEqual(later.l10n_id_fixed_allowance_total, 1_200_000)
        self.assertEqual(
            later.l10n_id_fixed_allowance_ids.mapped("name"), ["Housing", "Transport"]
        )
        transport = later.l10n_id_fixed_allowance_ids.filtered(
            lambda line: line.name == "Transport"
        )
        self.assertEqual(transport.amount, 200_000)
        later.l10n_id_fixed_allowance_ids.filtered(
            lambda line: line.name == "Transport"
        ).amount = 350_000
        self.assertEqual(transport.monthly_amount, 350_000)
        self.assertEqual(later.l10n_id_fixed_allowance_total, 1_350_000)
        self.assertEqual(previous.l10n_id_fixed_allowance_total, 1_000_000)

        payslip_model = self.env["payroll.payslip"].with_company(company)
        previous_payslip = payslip_model.create(
            {
                "employee_id": employee.id,
                "contract_id": previous.id,
                "struct_id": structure.id,
                "date_from": "2026-01-01",
                "date_to": "2026-01-31",
            }
        )
        later_payslip = payslip_model.create(
            {
                "employee_id": employee.id,
                "contract_id": later.id,
                "struct_id": structure.id,
                "date_from": "2026-02-01",
                "date_to": "2026-02-28",
            }
        )
        previous_payslip.action_payslip_done()
        later_payslip.action_payslip_done()

        previous_allowance_lines = previous_payslip.line_ids.filtered(
            lambda line: line.appears_on_payslip
            and line.salary_rule_id.l10n_id_fixed_allowance_results
        )
        later_allowance_lines = later_payslip.line_ids.filtered(
            lambda line: line.appears_on_payslip
            and line.salary_rule_id.l10n_id_fixed_allowance_results
        )
        self.assertEqual(
            previous_allowance_lines.mapped("l10n_id_full_monthly_amount"),
            [800_000, 200_000],
        )
        self.assertEqual(
            later_allowance_lines.mapped("l10n_id_full_monthly_amount"),
            [1_000_000, 350_000],
        )

    def test_employee_form_edits_selected_version(self):
        employee = self.env["hr.employee"].create({"name": "Form Allowance Employee"})
        previous = employee.version_id
        structure = self.env["payroll.structure"].create(
            {"name": "Form Test Structure"}
        )
        previous.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 8_000_000,
                "payroll_struct_id": structure.id,
            }
        )
        later = employee.create_version({"date_version": "2026-02-01"})
        with (
            Form(
                employee.with_context(version_id=later.id), view="hr.view_employee_form"
            ) as form,
            form.l10n_id_fixed_allowance_ids.new() as allowance,
        ):
            allowance.name = "Transport"
            allowance.amount_type = "fixed"
            allowance.amount = 200_000
        self.assertEqual(later.l10n_id_fixed_allowance_total, 200_000)
        self.assertEqual(previous.l10n_id_fixed_allowance_total, 0)

    def test_payroll_user_can_only_access_allowed_company_allowances(self):
        company = self.env.company
        other_company = self.env["res.company"].create(
            {"name": "Other Allowance Company"}
        )
        user = new_test_user(
            self.env,
            login="allowance_payroll_user",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        employee = self.env["hr.employee"].create(
            {"name": "Allowed Employee", "company_id": company.id}
        )
        other_employee = self.env["hr.employee"].create(
            {"name": "Other Employee", "company_id": other_company.id}
        )
        Allowance = self.env["l10n.id.payroll.fixed.allowance"]
        own, other = Allowance.create(
            [
                {
                    "name": "Own Allowance",
                    "version_id": employee.version_id.id,
                    "amount": 10,
                },
                {
                    "name": "Other Allowance",
                    "version_id": other_employee.version_id.id,
                    "amount": 20,
                },
            ]
        )
        own_version = employee.version_id
        other_version = other_employee.version_id
        self.env.invalidate_all()
        restricted = Allowance.with_user(user).with_context(
            allowed_company_ids=[company.id]
        )
        self.assertEqual(
            restricted.search([("id", "in", (own | other).ids)]).ids, own.ids
        )
        self.assertEqual(restricted.browse(own.id).monthly_amount, 10)
        created = restricted.create(
            {"name": "Allowed", "version_id": own_version.id, "amount": 5}
        )
        created.write({"amount": 7})
        self.assertEqual(created.monthly_amount, 7)
        created.unlink()
        with self.assertRaises(AccessError):
            restricted.browse(other.id).read(["amount"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(other.id).write({"amount": 1})
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(other.id).unlink()
        with self.assertRaises(AccessError):
            _ = other_version.with_user(user).l10n_id_fixed_allowance_total
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                {"name": "Forbidden", "version_id": other_version.id, "amount": 1}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.with_context(default_version_id=other_version.id).create(
                {"name": "Forbidden Default", "amount": 1}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(own.id).write({"version_id": other_version.id})
        self.assertEqual(restricted.browse(own.id).version_id.id, own_version.id)

    def test_restricted_employee_is_not_exposed_through_allowances(self):
        company = self.env.company
        user = new_test_user(
            self.env,
            login="allowance_restricted_user",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        employee = self.env["hr.employee"].create(
            {"name": "Restricted Employee", "company_id": company.id}
        )
        version = employee.version_id
        allowance = self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "Restricted Allowance",
                "version_id": version.id,
                "amount": 100,
            }
        )
        self.env["ir.access"].create(
            {
                "name": "Test restricted employee",
                "model_id": self.env["ir.model"]._get_id("hr.employee"),
                "operation": "crud",
                "domain": f"[('id', '!=', {employee.id})]",
            }
        )
        self.env.invalidate_all()
        restricted = self.env["l10n.id.payroll.fixed.allowance"].with_user(user)
        with self.assertRaises(AccessError):
            employee.with_user(user).read(["name"])
        self.assertFalse(restricted.search([("id", "=", allowance.id)]))
        with self.assertRaises(AccessError):
            restricted.browse(allowance.id).read(["amount"])
        with self.assertRaises(AccessError):
            _ = version.with_user(user).l10n_id_fixed_allowance_total
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                {"name": "Forbidden", "version_id": version.id, "amount": 1}
            )

    def test_other_currency_and_empty_structure_do_not_pay_wages(self):
        usd = self.env.ref("base.USD")
        usd.active = True
        company = self.env["res.company"].create(
            {"name": "Dollar Company", "currency_id": usd.id}
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "Dollar Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": "2026-01-01",
                "wage": 4_000,
                "l10n_id_fixed_allowance_ids": [
                    Command.create(
                        {
                            "name": "Housing",
                            "amount_type": "percentage",
                            "percentage": 5,
                        }
                    ),
                    Command.create(
                        {"name": "Travel", "amount_type": "fixed", "amount": 100}
                    ),
                ],
            }
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "Empty Dollar Structure",
                    "parent_id": False,
                }
            )
        )
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "company_id": company.id,
                    "date_from": "2026-01-01",
                    "date_to": "2026-01-31",
                }
            )
        )
        self.assertEqual(version.currency_id, usd)
        self.assertEqual(version.l10n_id_fixed_allowance_ids.currency_id, usd)
        self.assertEqual(version.l10n_id_fixed_allowance_total, 300)
        payslip.compute_sheet()
        self.assertFalse(payslip.line_ids)

    def test_employee_without_salary_access_cannot_read_allowances(self):
        user = new_test_user(
            self.env, login="allowance_hr_officer", groups="hr.group_hr_user"
        )
        employee = self.env["hr.employee"].create({"name": "Private Salary Employee"})
        version = employee.version_id
        version.write(
            {
                "l10n_id_fixed_allowance_ids": [
                    Command.create({"name": "Private Allowance", "amount": 100}),
                ]
            }
        )
        self.env.invalidate_all()
        self.assertNotIn(
            "l10n_id_fixed_allowance_total",
            self.env["hr.version"].with_user(user).fields_get(),
        )
        with self.assertRaises(AccessError):
            _ = version.with_user(user).l10n_id_fixed_allowance_total
        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.fixed.allowance"].with_user(user).search([])

    def test_allowance_cannot_be_changed_on_read_only_version(self):
        user = new_test_user(
            self.env, login="allowance_read_only", groups="payroll.group_payroll_user"
        )
        employee = self.env["hr.employee"].create(
            {"name": "Read Only Version Employee"}
        )
        version = employee.version_id
        allowance = self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "Read Only Allowance",
                "version_id": version.id,
                "amount": 100,
            }
        )
        self.env["ir.access"].create(
            {
                "name": "Test read-only version",
                "model_id": self.env["ir.model"]._get_id("hr.version"),
                "operation": "u",
                "domain": f"[('id', '!=', {version.id})]",
            }
        )
        self.env.invalidate_all()
        restricted = self.env["l10n.id.payroll.fixed.allowance"].with_user(user)
        self.assertEqual(restricted.browse(allowance.id).amount, 100)
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(allowance.id).write({"amount": 200})
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(allowance.id).unlink()
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                {"name": "Forbidden", "version_id": version.id, "amount": 1}
            )
