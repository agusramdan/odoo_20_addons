from odoo import Command, fields, models
from odoo.exceptions import AccessError

_DAILY_BASIC_WAGE_COMPUTATION = (
    "if contract.l10n_id_wage_basis == 'daily':\n"
    "    result = contract.l10n_id_daily_wage\n"
    "    result_qty = worked_days.WORK100 and "
    "worked_days.WORK100.number_of_days or 0\n"
    "else:\n"
    "    result = contract.wage\n"
    "    result_rate = PRORATION"
)
_HOURLY_BASIC_WAGE_COMPUTATION = (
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

_BASIC_WAGE_COMPUTATION = (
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
)
_PREVIOUS_BASIC_WAGE_COMPUTATIONS = {
    "result = contract.wage",
    "result = contract.wage\nresult_rate = PRORATION",
    _DAILY_BASIC_WAGE_COMPUTATION,
    _HOURLY_BASIC_WAGE_COMPUTATION,
}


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
                    "amount_python_compute": _BASIC_WAGE_COMPUTATION,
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

        proration_category_model = (
            self.env["payroll.salary.rule.category"].with_company(company)
        )
        proration_category = proration_category_model.search(
            [("company_id", "=", company.id), ("code", "=", "PRORATION")],
            limit=1,
        )
        if not proration_category:
            proration_category = proration_category_model.create(
                {
                    "name": "Proration",
                    "code": "PRORATION",
                    "company_id": company.id,
                }
            )

        proration_rule_model = self.env["payroll.salary.rule"].with_company(company)
        proration_rule = proration_rule_model.search(
            [("company_id", "=", company.id), ("code", "=", "PRORATION")],
            limit=1,
        )
        if not proration_rule:
            proration_rule = proration_rule_model.create(
                {
                    "name": "Proration",
                    "code": "PRORATION",
                    "sequence": 5,
                    "category_id": proration_category.id,
                    "company_id": company.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = 100",
                    "appears_on_payslip": False,
                }
            )
        if proration_rule not in structure.rule_ids:
            structure.write({"rule_ids": [Command.link(proration_rule.id)]})

        basic_rule = proration_rule_model.search(
            [("company_id", "=", company.id), ("code", "=", "BASIC_WAGE")],
            limit=1,
        )
        if basic_rule.amount_python_compute in _PREVIOUS_BASIC_WAGE_COMPUTATIONS:
            basic_rule.amount_python_compute = _BASIC_WAGE_COMPUTATION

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
                    "amount_python_compute": (
                        "result = 1\n"
                        "result_rate = PRORATION"
                    ),
                    "l10n_id_fixed_allowance_results": True,
                }
            )
        elif not allowance_rule.l10n_id_fixed_allowance_results:
            allowance_rule.l10n_id_fixed_allowance_results = True
        if allowance_rule.amount_python_compute == "result = 1":
            allowance_rule.amount_python_compute = (
                "result = 1\n"
                "result_rate = PRORATION"
            )

        if allowance_rule not in structure.rule_ids:
            structure.write({"rule_ids": [Command.link(allowance_rule.id)]})

        additional_categories = {
            "DED": "Employee Deductions",
            "COMPANY_COST": "Employer Costs",
            "NET": "Net Pay",
        }
        categories_by_code = {}
        for code, name in additional_categories.items():
            category = allowance_category_model.search(
                [("company_id", "=", company.id), ("code", "=", code)], limit=1
            )
            if not category:
                category = allowance_category_model.create(
                    {"name": name, "code": code, "company_id": company.id}
                )
            categories_by_code[code] = category

        additional_rules = [
            {
                "name": "Employee Deduction",
                "code": "EMPLOYEE_DEDUCTION",
                "sequence": 30,
                "category_id": categories_by_code["DED"].id,
                "amount_python_compute": (
                    "result = inputs.EMPLOYEE_DEDUCTION and "
                    "inputs.EMPLOYEE_DEDUCTION.amount"
                ),
                "input_name": "Employee Deduction",
            },
            {
                "name": "Employer Cost",
                "code": "EMPLOYER_COST",
                "sequence": 40,
                "category_id": categories_by_code["COMPANY_COST"].id,
                "amount_python_compute": (
                    "result = inputs.EMPLOYER_COST and "
                    "inputs.EMPLOYER_COST.amount"
                ),
                "input_name": "Employer Cost",
            },
            {
                "name": "Net Pay",
                "code": "NET_PAY",
                "sequence": 50,
                "category_id": categories_by_code["NET"].id,
                "amount_python_compute": (
                    "result = categories.BASIC_WAGE + categories.ALW - "
                    "categories.DED"
                ),
            },
        ]
        for rule_values in additional_rules:
            rule = allowance_rule_model.search(
                [
                    ("company_id", "=", company.id),
                    ("code", "=", rule_values["code"]),
                ],
                limit=1,
            )
            if not rule:
                rule_values_to_create = rule_values.copy()
                input_name = rule_values_to_create.pop("input_name", False)
                rule_values_to_create.update(
                    {
                        "company_id": company.id,
                        "condition_select": "none",
                        "amount_select": "code",
                    }
                )
                if input_name:
                    rule_values_to_create["input_ids"] = [
                        Command.create(
                            {
                                "name": input_name,
                                "code": rule_values_to_create["code"],
                            }
                        )
                    ]
                rule = allowance_rule_model.create(rule_values_to_create)
            if rule not in structure.rule_ids:
                structure.write({"rule_ids": [Command.link(rule.id)]})
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Monthly Salary Structure"),
            "res_model": "payroll.structure",
            "view_mode": "form",
            "res_id": structure.id,
            "target": "current",
        }
