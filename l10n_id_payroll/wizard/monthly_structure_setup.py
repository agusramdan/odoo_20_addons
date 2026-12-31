from odoo import Command, fields, models
from odoo.exceptions import AccessError


class L10nIdPayrollMonthlyStructureSetup(models.TransientModel):
    _name = "l10n.id.payroll.monthly.structure.setup"
    _description = "Set Up an Indonesian Monthly Salary Structure"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )

    def action_create_structure(self):
        self.ensure_one()
        self.check_access("read")
        if not self.env.user.has_group("payroll.group_payroll_manager"):
            raise AccessError(
                self.env._("Only payroll managers can create salary structures.")
            )
        if self.company_id not in self.env.companies:
            raise AccessError(
                self.env._("You cannot create a salary structure for this company.")
            )

        company = self.company_id
        structure_model = self.env["payroll.structure"].with_company(company)
        structure = structure_model.search(
            [("company_id", "=", company.id), ("code", "=", "ID_MONTHLY")],
            limit=1,
        )
        if not structure:
            category = (
                self.env["payroll.salary.rule.category"]
                .with_company(company)
                .create(
                    {
                        "name": "Basic Wage",
                        "code": "BASIC_WAGE",
                        "company_id": company.id,
                    }
                )
            )
            rule = self.env["payroll.salary.rule"].with_company(company).create(
                {
                    "name": "Basic Wage",
                    "code": "BASIC_WAGE",
                    "sequence": 10,
                    "category_id": category.id,
                    "company_id": company.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = contract.wage",
                }
            )
            structure = structure_model.create(
                {
                    "name": "Indonesian Monthly Salary Structure",
                    "code": "ID_MONTHLY",
                    "company_id": company.id,
                    "parent_id": False,
                    "rule_ids": [Command.link(rule.id)],
                }
            )

        allowance_category_model = (
            self.env["payroll.salary.rule.category"].with_company(company)
        )
        allowance_category = allowance_category_model.search(
            [("company_id", "=", company.id), ("code", "=", "ALW")], limit=1
        )
        if not allowance_category:
            allowance_category = allowance_category_model.create(
                {
                    "name": "Fixed Allowances",
                    "code": "ALW",
                    "company_id": company.id,
                }
            )

        allowance_rule_model = self.env["payroll.salary.rule"].with_company(company)
        allowance_rule = allowance_rule_model.search(
            [("company_id", "=", company.id), ("code", "=", "FIXED_ALLOWANCES")],
            limit=1,
        )
        if not allowance_rule:
            allowance_rule = allowance_rule_model.create(
                {
                    "name": "Fixed Allowance Entitlements",
                    "code": "FIXED_ALLOWANCES",
                    "sequence": 20,
                    "category_id": allowance_category.id,
                    "company_id": company.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = 1",
                    "l10n_id_fixed_allowance_results": True,
                }
            )
        elif not allowance_rule.l10n_id_fixed_allowance_results:
            allowance_rule.l10n_id_fixed_allowance_results = True

        if allowance_rule not in structure.rule_ids:
            structure.write({"rule_ids": [Command.link(allowance_rule.id)]})
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Monthly Salary Structure"),
            "res_model": "payroll.structure",
            "view_mode": "form",
            "res_id": structure.id,
            "target": "current",
        }
