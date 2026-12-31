from datetime import date

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestStandardContribution(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _make_case(
        self,
        name,
        wage,
        *,
        status="applicable",
        floor_type="regional",
        floor=5_000_000,
        reviewed=True,
        month_start=date(2026, 12, 1),
        month_end=date(2026, 12, 31),
        frequency="monthly",
        monthly_basic_wage=0,
        monthly_wage_confirmed=False,
        configure_floor=True,
        configure_participation=True,
        currency=None,
        fixed_allowances=None,
        add_prorated_lines=False,
    ):
        idr = self.env.ref("base.IDR")
        idr.sudo().active = True
        company = self.env["res.company"].create(
            {
                "name": f"{name} Company",
                "currency_id": (currency or idr).id,
            }
        )
        location = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Workplace",
                    "company_id": company.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version_values = {
            "contract_date_start": month_start,
            "wage": wage,
            "work_location_id": location.id,
            "l10n_id_bpjs_kes_wage_frequency": frequency,
            "l10n_id_bpjs_kes_monthly_basic_wage": monthly_basic_wage,
            "l10n_id_bpjs_kes_monthly_wage_confirmed": monthly_wage_confirmed,
        }
        if fixed_allowances:
            version_values["l10n_id_fixed_allowance_ids"] = [
                Command.create(
                    {
                        "name": allowance[0],
                        "amount_type": allowance[1],
                        "amount": allowance[2] if allowance[1] == "fixed" else 0,
                        "percentage": allowance[2]
                        if allowance[1] == "percentage"
                        else 0,
                    }
                )
                for allowance in fixed_allowances
            ]
        version.write(version_values)
        version.l10n_id_bpjs_kes_wage_reviewed = reviewed
        if configure_participation:
            with Form(
                self.env["l10n.id.bpjs.kes.participation"].with_company(company)
            ) as form:
                form.employee_id = employee
                form.company_id = company
                form.status = status
                form.date_start = month_start
                form.date_end = month_end
            participation = self.env["l10n.id.bpjs.kes.participation"].search(
                [
                    ("employee_id", "=", employee.id),
                    ("company_id", "=", company.id),
                ]
            )
        else:
            participation = self.env["l10n.id.bpjs.kes.participation"]
        if configure_floor:
            if floor_type == "regional":
                self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
                    {
                        "company_id": company.id,
                        "work_location_id": location.id,
                        "reference_type": "ump",
                        "amount": floor,
                        "date_start": month_start,
                        "date_end": month_end,
                    }
                )
            with Form(
                self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company)
            ) as form:
                form.company_id = company
                form.floor_type = floor_type
                form.date_start = month_start
                form.date_end = month_end
                if floor_type == "micro_small":
                    form.micro_small_floor_amount = floor
                    form.micro_small_floor_confirmed = True

        rules = [
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"),
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"),
        ]
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Structure",
                    "rule_ids": [Command.set([rule.id for rule in rules])],
                }
            )
        )
        prorated_rule = self.env["payroll.salary.rule"]
        attendance_rule = self.env["payroll.salary.rule"]
        if add_prorated_lines:
            prorated_category = (
                self.env["payroll.salary.rule.category"]
                .with_company(company)
                .create(
                    {
                        "name": f"{name} Prorated Earnings",
                        "code": f"PRORATED_{employee.id}",
                    }
                )
            )
            attendance_category = (
                self.env["payroll.salary.rule.category"]
                .with_company(company)
                .create(
                    {
                        "name": f"{name} Attendance Allowances",
                        "code": f"ATTENDANCE_{employee.id}",
                    }
                )
            )
            prorated_rule = (
                self.env["payroll.salary.rule"]
                .with_company(company)
                .create(
                    {
                        "name": f"{name} Prorated Basic Pay",
                        "code": f"PRORATED_BASIC_{employee.id}",
                        "category_id": prorated_category.id,
                        "sequence": 10,
                        "condition_select": "none",
                        "amount_select": "code",
                        "amount_python_compute": "result = contract.wage / 2",
                    }
                )
            )
            attendance_rule = (
                self.env["payroll.salary.rule"]
                .with_company(company)
                .create(
                    {
                        "name": f"{name} Attendance Allowance",
                        "code": f"ATTENDANCE_ALLOWANCE_{employee.id}",
                        "category_id": attendance_category.id,
                        "sequence": 20,
                        "condition_select": "none",
                        "amount_select": "fix",
                        "amount_fix": 700_000,
                    }
                )
            )
            structure.write(
                {
                    "rule_ids": [
                        Command.link(prorated_rule.id),
                        Command.link(attendance_rule.id),
                    ]
                }
            )
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "date_from": month_start,
                    "date_to": month_end,
                }
            )
        )
        return {
            "company": company,
            "location": location,
            "employee": employee,
            "participation": participation,
            "version": version,
            "payslip": payslip,
            "prorated_rule": prorated_rule,
            "attendance_rule": attendance_rule,
        }

    def _bpjs_lines(self, payslip):
        employee_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employee"
        )
        employer_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employer"
        )
        return employee_line, employer_line

    def _add_adjustment_rules(self, payslip, shares):
        rule_xmlids = {
            "employee": "salary_rule_adjustment_employee",
            "employer": "salary_rule_adjustment_employer",
            "additional_family_em"
            "ployee": "salary_rule_adjustment_additional_family_employee",
        }
        rules = [
            self.env.ref(f"l10n_id_payroll.{rule_xmlids[share]}")
            for share in shares
        ]
        payslip.struct_id.write({"rule_ids": [Command.link(rule.id) for rule in rules]})

    def test_payroll_shows_employee_deduction_and_employer_cost(self):
        idr = self.env.ref("base.IDR")
        idr.sudo().active = True
        company = self.env["res.company"].create(
            {
                "name": "BPJS Standard Test Company",
                "currency_id": idr.id,
            }
        )
        location = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Standard Test Workplace",
                    "company_id": company.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Standard Test Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": "2026-12-01",
                "wage": 10_000_000,
                "work_location_id": location.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": "2026-12-01",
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
        with Form(
            self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company)
        ) as form:
            form.company_id = company
            form.floor_type = "regional"
            form.date_start = date(2026, 12, 1)

        earnings_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Test Earnings",
                    "code": "BPJS_TEST_GROSS",
                }
            )
        )
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Test Net",
                    "code": "BPJS_TEST_NET",
                }
            )
        )
        earnings_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Test Basic Wage",
                    "code": "BPJS_TEST_BASIC",
                    "category_id": earnings_category.id,
                    "sequence": 1,
                    "condition_select": "none",
                    "amount_select": "fix",
                    "amount_fix": 10_000_000,
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Test Net Pay",
                    "code": "BPJS_TEST_NET_PAY",
                    "category_id": net_category.id,
                    "sequence": 200,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = categories.BPJS_TEST_GROSS + "
                    "categories.BPJS_EMPLOYEE",
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Standard Test Structure",
                    "rule_ids": [
                        Command.set(
                            [
                                self.env.ref(
                                    "l10n_id_payroll.salary_rule_standard_employee"
                                ).id,
                                self.env.ref(
                                    "l10n_id_payroll.salary_rule_standard_employer"
                                ).id,
                                earnings_rule.id,
                                net_rule.id,
                            ]
                        )
                    ],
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
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        payslip.compute_sheet()

        employee_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employee"
        )
        employer_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employer"
        )
        self.assertEqual(len(employee_line), 1)
        self.assertEqual(len(employer_line), 1)
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)
        net_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == net_rule
        )
        self.assertEqual(net_line.total, 9_900_000)
        for line in employee_line | employer_line:
            self.assertEqual(line.employee_id, employee)
            self.assertEqual(line.l10n_id_bpjs_kes_company_id, company)
            self.assertEqual(
                line.l10n_id_bpjs_kes_contribution_month, date(2026, 12, 1)
            )

    def test_signed_share_adjustments_are_traced_on_a_regular_payslip(self):
        case = self._make_case("Signed Contribution Adjustments", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("employee", "employer"))

        with Form(payslip) as payslip_form:
            with payslip_form.l10n_id_bpjs_kes_adjustment_ids.new() as adjustment:
                adjustment.share = "employee"
                adjustment.amount = 10_000
                adjustment.contribution_month = date(2026, 11, 1)
                adjustment.reason = "Correct the November BPJS employee bill."
            with payslip_form.l10n_id_bpjs_kes_adjustment_ids.new() as adjustment:
                adjustment.share = "employer"
                adjustment.amount = -5_000
                adjustment.contribution_month = date(2026, 11, 1)
                adjustment.reason = "Credit the November BPJS employer overcharge."

        payslip.action_payslip_done()

        lines = {
            line.l10n_id_bpjs_kes_result_kind: line
            for line in payslip.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }
        self.assertEqual(lines["standard_employee"].total, -80_000)
        self.assertEqual(lines["standard_employer"].total, 320_000)
        self.assertEqual(lines["adjustment_employee"].total, -10_000)
        self.assertEqual(lines["adjustment_employer"].total, -5_000)
        self.assertEqual(
            -lines["standard_employee"].total
            - lines["adjustment_employee"].total
            + lines["standard_employer"].total
            + lines["adjustment_employer"].total,
            405_000,
        )
        self.assertEqual(
            payslip.l10n_id_bpjs_kes_adjustment_ids.mapped("contribution_month"),
            [
                date(2026, 11, 1),
                date(2026, 11, 1),
            ],
        )
        self.assertEqual(
            payslip.l10n_id_bpjs_kes_adjustment_ids.mapped("reason"),
            [
                "Correct the November BPJS employee bill.",
                "Credit the November BPJS employer overcharge.",
            ],
        )
        self.assertEqual(
            lines["adjustment_employee"].l10n_id_bpjs_kes_contribution_month,
            date(2026, 12, 1),
        )
        self.assertEqual(
            lines["adjustment_employer"].l10n_id_bpjs_kes_company_id, case["company"]
        )
        self.assertFalse(
            self.env["payroll.payslip"].search_count(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("date_from", "=", date(2026, 11, 1)),
                ]
            )
        )

    def test_negative_employee_and_family_and_positive_employer_adjustments(self):
        case = self._make_case("Signed Adjustments Each Share", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(
            payslip, ("employee", "employer", "additional_family_employee")
        )
        self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            [
                {
                    "payslip_id": payslip.id,
                    "share": "employee",
                    "amount": -100_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the employee overcharge from the November bill.",
                },
                {
                    "payslip_id": payslip.id,
                    "share": "employer",
                    "amount": 20_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Add the employer amount omitted from November.",
                },
                {
                    "payslip_id": payslip.id,
                    "share": "additional_family_employee",
                    "amount": -40_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the additional-family overcharge from November.",
                },
            ]
        )

        payslip.action_payslip_done()

        lines = {
            line.l10n_id_bpjs_kes_result_kind: line
            for line in payslip.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }
        self.assertEqual(lines["adjustment_employee"].total, 100_000)
        self.assertEqual(lines["adjustment_employer"].total, 20_000)
        self.assertEqual(lines["adjustment_additional_family_employee"].total, 40_000)
        self.assertEqual(payslip.l10n_id_bpjs_kes_net_contribution_amount, 280_000)
        self.assertFalse(payslip.l10n_id_bpjs_kes_contribution_is_credit)

    def test_positive_additional_family_adjustment_requires_recorded_authorization(
        self,
    ):
        case = self._make_case("Authorized Family Adjustment", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("additional_family_employee",))
        coverage = (
            self.env["l10n.id.bpjs.kes.additional.family"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": 1,
                    "written_authorization_on_file": False,
                    "date_start": date(2026, 11, 1),
                    "date_end": date(2026, 11, 30),
                }
            )
        )
        adjustment_values = {
            "payslip_id": payslip.id,
            "share": "additional_family_employee",
            "amount": 25_000,
            "contribution_month": date(2026, 11, 1),
            "reason": "Add the authorized November family contribution.",
        }

        with (
            self.assertRaisesRegex(ValidationError, "requires written authorization"),
            self.cr.savepoint(),
        ):
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
                adjustment_values
            )

        coverage.write({"written_authorization_on_file": True})
        adjustment = self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            adjustment_values
        )
        payslip.action_payslip_done()

        family_line = payslip.line_ids.filtered(
            lambda line: (
                line.l10n_id_bpjs_kes_result_kind
                == "adjustment_additional_family_employee"
            )
        )
        self.assertEqual(adjustment.authorization_id, coverage)
        self.assertEqual(family_line.total, -25_000)

    def test_adjustment_reason_and_original_month_are_required(self):
        case = self._make_case("Required Adjustment Context", 8_000_000)
        model = self.env["l10n.id.bpjs.kes.contribution.adjustment"]
        values = {
            "payslip_id": case["payslip"].id,
            "share": "employee",
            "amount": 10_000,
            "contribution_month": date(2026, 11, 1),
            "reason": "A reason is required.",
        }

        with (
            self.assertRaisesRegex(ValidationError, "Enter a reason"),
            self.cr.savepoint(),
        ):
            model.create({**values, "reason": "  "})
        with (
            self.assertRaisesRegex(
                ValidationError, "first day of the original contribution month"
            ),
            self.cr.savepoint(),
        ):
            model.create({**values, "contribution_month": date(2026, 11, 2)})
        with (
            self.assertRaisesRegex(
                ValidationError, "first day of the original contribution month"
            ),
            self.cr.savepoint(),
        ):
            model.create({**values, "contribution_month": False})

    def test_adjustment_must_reference_a_month_before_its_payslip(self):
        case = self._make_case("Adjustment Period Order", 8_000_000)
        values = {
            "payslip_id": case["payslip"].id,
            "share": "employee",
            "amount": 10_000,
            "contribution_month": date(2026, 12, 1),
            "reason": "A correction must refer to an earlier month.",
        }

        with (
            self.assertRaisesRegex(
                ValidationError, "must be earlier than the regular payslip month"
            ),
            self.cr.savepoint(),
        ):
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(values)

    def test_adjustment_is_rejected_without_its_salary_result_rule(self):
        case = self._make_case("Adjustment Rule Required", 8_000_000)
        values = {
            "payslip_id": case["payslip"].id,
            "share": "employee",
            "amount": 10_000,
            "contribution_month": date(2026, 11, 1),
            "reason": "A contribution adjustment requires a payroll result rule.",
        }

        with (
            self.assertRaisesRegex(
                ValidationError, "Include its BPJS adjustment salary rule"
            ),
            self.cr.savepoint(),
        ):
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(values)

    def test_adjustment_recalculation_requires_its_salary_result_rule(self):
        case = self._make_case("Adjustment Rule Removed", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("employee",))
        self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            {
                "payslip_id": payslip.id,
                "share": "employee",
                "amount": 10_000,
                "contribution_month": date(2026, 11, 1),
                "reason": "Keep an adjustment from silently disappearing.",
            }
        )

        rule = self.env.ref("l10n_id_payroll.salary_rule_adjustment_employee")
        payslip.struct_id.write({"rule_ids": [Command.unlink(rule.id)]})
        with (
            self.assertRaisesRegex(
                ValidationError, "Include its BPJS adjustment salary rule"
            ),
            self.cr.savepoint(),
        ):
            payslip.compute_sheet()

    def test_adjustment_salary_rule_is_zero_without_adjustments(self):
        case = self._make_case("Adjustment Rule Without Rows", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("employee",))

        payslip.action_payslip_done()

        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_bpjs_kes_result_kind == "adjustment_employee"
            )
        )

    def test_negative_net_contribution_is_visible_as_a_credit(self):
        case = self._make_case("Negative Contribution Credit", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("employee", "employer"))
        self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            [
                {
                    "payslip_id": payslip.id,
                    "share": "employee",
                    "amount": -500_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the prior employee overpayment.",
                },
                {
                    "payslip_id": payslip.id,
                    "share": "employer",
                    "amount": -500_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the prior employer overpayment.",
                },
            ]
        )

        payslip.action_payslip_done()

        self.assertEqual(payslip.l10n_id_bpjs_kes_net_contribution_amount, -600_000)
        self.assertTrue(payslip.l10n_id_bpjs_kes_contribution_is_credit)
        self.assertFalse(payslip.credit_note)
        self.assertFalse(payslip.refunded_id)

    def test_full_refund_copies_signed_adjustments_and_their_periods(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case("Adjustment Refund", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(
            payslip, ("employee", "employer", "additional_family_employee")
        )
        authorization = (
            self.env["l10n.id.bpjs.kes.additional.family"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": 1,
                    "written_authorization_on_file": True,
                    "date_start": date(2026, 11, 1),
                    "date_end": date(2026, 11, 30),
                }
            )
        )
        self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            [
                {
                    "payslip_id": payslip.id,
                    "share": "employee",
                    "amount": 15_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Correct the original employee share.",
                },
                {
                    "payslip_id": payslip.id,
                    "share": "employer",
                    "amount": -5_000,
                    "contribution_month": date(2026, 10, 1),
                    "reason": "Credit the original employer share.",
                },
                {
                    "payslip_id": payslip.id,
                    "share": "additional_family_employee",
                    "amount": 25_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Correct the authorized family share.",
                },
            ]
        )
        payslip.action_payslip_done()
        original_adjustments = payslip.l10n_id_bpjs_kes_adjustment_ids
        original_lines = {
            line.l10n_id_bpjs_kes_result_kind: line.total
            for line in payslip.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }

        authorization.write({"written_authorization_on_file": False})
        payslip.refund_sheet()

        refund = payslip.refunded_id
        self.assertEqual(refund.state, "done")
        self.assertTrue(refund.credit_note)
        self.assertEqual(
            {
                line.l10n_id_bpjs_kes_result_kind: line.total
                for line in refund.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
            },
            original_lines,
        )
        refund_adjustments = refund.l10n_id_bpjs_kes_adjustment_ids
        self.assertEqual(len(refund_adjustments), len(original_adjustments))
        self.assertCountEqual(
            refund_adjustments.mapped("reversal_of_id").ids, original_adjustments.ids
        )
        self.assertEqual(
            sorted(
                (
                    adjustment.share,
                    adjustment.amount,
                    adjustment.contribution_month,
                    adjustment.reason,
                )
                for adjustment in refund_adjustments
            ),
            sorted(
                (
                    adjustment.share,
                    adjustment.amount,
                    adjustment.contribution_month,
                    adjustment.reason,
                )
                for adjustment in original_adjustments
            ),
        )
        self.assertTrue(
            all(
                adjustment.authorization_id == authorization
                for adjustment in refund_adjustments.filtered(
                    lambda record: record.share == "additional_family_employee"
                )
            )
        )

    def test_payroll_user_can_adjust_only_accessible_payslips(self):
        case = self._make_case("Adjustment Access", 8_000_000)
        payslip = case["payslip"]
        self._add_adjustment_rules(payslip, ("employee",))
        department = (
            self.env["hr.department"]
            .with_company(case["company"])
            .create(
                {
                    "name": "Restricted Adjustment Department",
                    "company_id": case["company"].id,
                }
            )
        )
        other_employee = (
            self.env["hr.employee"]
            .with_company(case["company"])
            .create(
                {
                    "name": "Restricted Adjustment Employee",
                    "company_id": case["company"].id,
                    "department_id": department.id,
                }
            )
        )
        other_payslip = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": other_employee.id,
                    "contract_id": other_employee.version_id.id,
                    "struct_id": payslip.struct_id.id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        user = new_test_user(
            self.env,
            login="bpjs_adjustment_access_user",
            groups="payroll.group_payroll_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()
        adjustment_model = (
            self.env["l10n.id.bpjs.kes.contribution.adjustment"]
            .with_user(user)
            .with_context(allowed_company_ids=[case["company"].id])
            .with_company(case["company"])
        )
        values = {
            "share": "employee",
            "amount": 10_000,
            "contribution_month": date(2026, 11, 1),
            "reason": "Correct the accessible November contribution.",
        }

        adjustment = adjustment_model.create({**values, "payslip_id": payslip.id})
        self.assertEqual(adjustment.payslip_id, payslip)
        with self.assertRaises(AccessError), self.cr.savepoint():
            adjustment_model.create({**values, "payslip_id": other_payslip.id})

    def test_participation_periods_reject_inclusive_overlap_and_allow_adjacent_month(
        self,
    ):
        case = self._make_case("Participation Periods", 10_000_000)
        participation_model = self.env["l10n.id.bpjs.kes.participation"].with_company(
            case["company"]
        )

        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            participation_model.create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "status": "not_applicable",
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2027, 1, 31),
                }
            )

        adjacent = participation_model.create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "status": "not_applicable",
                "date_start": date(2027, 1, 1),
                "date_end": date(2027, 1, 31),
            }
        )
        self.assertEqual(adjacent.date_start, date(2027, 1, 1))
        self.assertEqual(adjacent.date_end, date(2027, 1, 31))

    def test_wage_floor_ceiling_and_half_up_rounding(self):
        examples = [
            (15_000_000, -120_000, 480_000),
            (3_000_000, -50_000, 200_000),
            (5_000_010, -50_000, 200_001),
        ]
        for index, (wage, expected_employee, expected_employer) in enumerate(examples):
            with self.subTest(wage=wage):
                case = self._make_case(f"Limits {index}", wage)
                payslip = case["payslip"]
                payslip.compute_sheet()
                employee_line, employer_line = self._bpjs_lines(payslip)
                self.assertEqual(employee_line.total, expected_employee)
                self.assertEqual(employer_line.total, expected_employer)

    def test_not_applicable_participation_creates_no_bpjs_lines(self):
        case = self._make_case(
            "Not Applicable",
            10_000_000,
            status="not_applicable",
            configure_floor=False,
        )
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertFalse(employee_line)
        self.assertFalse(employer_line)

    def test_confirmed_zero_floor_is_distinct_from_missing_floor_policy(self):
        zero_floor = self._make_case(
            "Zero Floor",
            1_000_000,
            floor_type="micro_small",
            floor=0,
        )
        zero_floor["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(zero_floor["payslip"])
        self.assertEqual(employee_line.total, -10_000)
        self.assertEqual(employer_line.total, 40_000)

        missing_floor = self._make_case(
            "Missing Floor",
            1_000_000,
            configure_floor=False,
        )
        with (
            self.assertRaisesRegex(UserError, "wage floor policy"),
            self.cr.savepoint(),
        ):
            missing_floor["payslip"].compute_sheet()

    def test_explicitly_reviewed_no_fixed_allowances_is_eligible(self):
        case = self._make_case("Reviewed Without Allowances", 10_000_000)
        self.assertFalse(case["version"].l10n_id_fixed_allowance_ids)
        self.assertTrue(case["version"].l10n_id_bpjs_kes_wage_reviewed)
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)

    def test_fixed_allowances_and_full_month_basis_ignore_prorated_and_attendance_lines(
        self,
    ):
        case = self._make_case(
            "Full Month Allowances",
            10_000_000,
            fixed_allowances=[
                ("Housing", "percentage", 10),
                ("Transport", "fixed", 200_000),
            ],
            add_prorated_lines=True,
        )
        self.assertEqual(case["version"].l10n_id_fixed_allowance_total, 1_200_000)
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, -112_000)
        self.assertEqual(employer_line.total, 448_000)
        self.assertEqual(
            case["payslip"]
            .line_ids.filtered(
                lambda line: line.salary_rule_id == case["prorated_rule"]
            )
            .total,
            5_000_000,
        )
        self.assertEqual(
            case["payslip"]
            .line_ids.filtered(
                lambda line: line.salary_rule_id == case["attendance_rule"]
            )
            .total,
            700_000,
        )

    def test_hourly_worker_uses_confirmed_monthly_basic_wage(self):
        for frequency in ("hourly", "daily"):
            case = self._make_case(
                f"{frequency.title()} Wage",
                75_000,
                frequency=frequency,
                monthly_basic_wage=8_000_000,
                monthly_wage_confirmed=True,
            )
            case["payslip"].compute_sheet()
            employee_line, employer_line = self._bpjs_lines(case["payslip"])
            self.assertEqual(employee_line.total, -80_000)
            self.assertEqual(employer_line.total, 320_000)

    def test_non_monthly_percentage_allowance_uses_reviewed_monthly_basic_wage(self):
        for frequency in ("hourly", "daily"):
            case = self._make_case(
                f"{frequency.title()} Percentage Allowance",
                75_000,
                frequency=frequency,
                monthly_basic_wage=8_000_000,
                monthly_wage_confirmed=True,
                fixed_allowances=[("Housing", "percentage", 10)],
            )
            allowance = case["version"].l10n_id_fixed_allowance_ids
            self.assertEqual(allowance.monthly_amount, 800_000)
            self.assertEqual(case["version"].l10n_id_fixed_allowance_total, 800_000)
            case["payslip"].compute_sheet()
            employee_line, employer_line = self._bpjs_lines(case["payslip"])
            self.assertEqual(employee_line.total, -88_000)
            self.assertEqual(employer_line.total, 352_000)

    def test_sequential_same_value_contracts_create_one_result_per_share(self):
        case = self._make_case("Sequential Contracts", 10_000_000)
        first_version = case["version"]
        first_version.write(
            {
                "date_version": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 14),
            }
        )
        second_version = case["employee"].create_version(
            {
                "date_version": date(2026, 12, 15),
                "contract_date_start": date(2026, 12, 15),
                "contract_date_end": date(2026, 12, 31),
                "work_location_id": case["location"].id,
                "wage": 10_000_000,
            }
        )
        second_version.l10n_id_bpjs_kes_wage_reviewed = True
        case["payslip"].contract_id = False

        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(len(employee_line), 1)
        self.assertEqual(len(employer_line), 1)
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)

    def test_payroll_user_cannot_access_another_company_participation(self):
        own = self._make_case("Access Own", 10_000_000)
        other = self._make_case("Access Other", 10_000_000)
        user = new_test_user(
            self.env,
            login="bpjs_standard_company_user",
            groups="payroll.group_payroll_user",
            company_id=own["company"].id,
            company_ids=[Command.set([own["company"].id])],
        )
        self.env.invalidate_all()
        restricted = (
            self.env["l10n.id.bpjs.kes.participation"]
            .with_user(user)
            .with_context(allowed_company_ids=[own["company"].id])
        )
        records = own["participation"] | other["participation"]
        self.assertEqual(
            restricted.search([("id", "in", records.ids)]).ids, own["participation"].ids
        )
        self.assertEqual(
            restricted.browse(own["participation"].id).status, "applicable"
        )
        with self.assertRaises(AccessError):
            restricted.browse(other["participation"].id).read(["status"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(other["participation"].id).write(
                {"status": "not_applicable"}
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(other["participation"].id).unlink()
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                {
                    "employee_id": other["employee"].id,
                    "company_id": other["company"].id,
                    "status": "applicable",
                    "date_start": date(2027, 1, 1),
                    "date_end": date(2027, 1, 31),
                }
            )

    def test_midmonth_wage_workplace_policy_and_regional_floor_changes_stop(self):
        wage_case = self._make_case("Midmonth Wage", 10_000_000)
        wage_case["version"].write({"date_version": date(2026, 12, 1)})
        wage_version = wage_case["employee"].create_version(
            {
                "date_version": date(2026, 12, 15),
                "wage": 11_000_000,
            }
        )
        wage_version.l10n_id_bpjs_kes_wage_reviewed = True
        with (
            self.assertRaisesRegex(UserError, "eligible wage or workplace changes"),
            self.cr.savepoint(),
        ):
            wage_case["payslip"].compute_sheet()

        workplace_case = self._make_case("Midmonth Workplace", 10_000_000)
        new_location = (
            self.env["hr.work.location"]
            .with_company(workplace_case["company"])
            .create(
                {
                    "name": "Second Midmonth Workplace",
                    "company_id": workplace_case["company"].id,
                }
            )
        )
        workplace_case["version"].write({"date_version": date(2026, 12, 1)})
        workplace_version = workplace_case["employee"].create_version(
            {
                "date_version": date(2026, 12, 15),
                "work_location_id": new_location.id,
            }
        )
        workplace_version.l10n_id_bpjs_kes_wage_reviewed = True
        with (
            self.assertRaisesRegex(UserError, "eligible wage or workplace changes"),
            self.cr.savepoint(),
        ):
            workplace_case["payslip"].compute_sheet()

        policy_case = self._make_case("Midmonth Policy", 10_000_000)
        policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", policy_case["company"].id),
            ]
        )
        policy.write({"date_end": date(2026, 12, 15)})
        self.env.invalidate_all()
        self.assertEqual(policy.date_end, date(2026, 12, 15))
        self.env["l10n.id.bpjs.kes.floor.policy"].create(
            {
                "company_id": policy_case["company"].id,
                "floor_type": "regional",
                "date_start": date(2026, 12, 16),
                "date_end": date(2026, 12, 31),
            }
        )
        with (
            self.assertRaisesRegex(UserError, "Payroll Manager must review"),
            self.cr.savepoint(),
        ):
            policy_case["payslip"].compute_sheet()

        floor_case = self._make_case("Midmonth Regional Floor", 10_000_000)
        old_floor = self.env["l10n.id.payroll.minimum.wage"].search(
            [
                ("company_id", "=", floor_case["company"].id),
                ("work_location_id", "=", floor_case["location"].id),
            ]
        )
        self.assertEqual(len(old_floor), 1)
        old_floor.write({"date_end": date(2026, 12, 15)})
        self.env.invalidate_all()
        self.assertEqual(old_floor.date_end, date(2026, 12, 15))
        self.env["l10n.id.payroll.minimum.wage"].create(
            {
                "company_id": floor_case["company"].id,
                "work_location_id": floor_case["location"].id,
                "reference_type": "ump",
                "amount": 5_500_000,
                "date_start": date(2026, 12, 16),
                "date_end": date(2026, 12, 31),
            }
        )
        with (
            self.assertRaisesRegex(UserError, "selected UMP or UMK changes"),
            self.cr.savepoint(),
        ):
            floor_case["payslip"].compute_sheet()

    def test_midmonth_statutory_parameter_change_stops_and_is_audited(self):
        case = self._make_case("Midmonth Parameters", 10_000_000)
        parameter = self.env.ref("l10n_id_payroll.bpjs_parameters_2026_12")
        parameter.write(
            {
                "date_end": date(2026, 12, 15),
                "cha"
                "nge"
                "_re"
                "aso"
                "n": "Preparing a statutory change in the middle of this test month.",
            }
        )
        self.env.invalidate_all()
        self.assertEqual(parameter.date_end, date(2026, 12, 15))
        next_parameter = self.env["l10n.id.bpjs.kes.parameter"].create(
            {
                "date_start": date(2026, 12, 16),
                "employee_rate": 2.0,
                "employer_rate": 4.0,
                "additional_family_rate": 1.0,
                "wage_ceiling": 12_000_000,
                "change_reason": "Test statutory values effective after midmonth.",
            }
        )
        audit = self.env["l10n.id.bpjs.kes.parameter.audit"].search(
            [
                ("parameter_id", "=", parameter.id),
            ]
        )
        self.assertTrue(audit)
        self.assertEqual(audit[0].changed_by_id, self.env.user)
        self.assertTrue(audit[0].changed_at)
        self.assertEqual(
            audit[0].change_reason,
            "Preparing a statutory change in the middle of this test month.",
        )
        self.assertEqual(next_parameter.employee_rate, 2.0)
        with (
            self.assertRaisesRegex(UserError, "Payroll Manager must review"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

    def test_floor_above_ceiling_and_negative_settings_are_rejected(self):
        case = self._make_case("Floor Above Ceiling", 14_000_000, floor=13_000_000)
        with (
            self.assertRaisesRegex(
                UserError, "no greater than the statutory wage ceiling"
            ),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

        policy_case = self._make_case(
            "Negative Floor", 10_000_000, floor_type="micro_small", floor=0
        )
        policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", policy_case["company"].id),
            ]
        )
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            policy.write({"micro_small_floor_amount": -1})

        parameter = self.env.ref("l10n_id_payroll.bpjs_parameters_2026_12")
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            parameter.write(
                {"employee_rate": -1, "change_reason": "Invalid negative test rate."}
            )

    def test_non_calendar_month_payslip_is_rejected(self):
        case = self._make_case("Non Calendar", 10_000_000)
        case["payslip"].write({"date_to": date(2026, 12, 30)})
        with (
            self.assertRaisesRegex(UserError, "calendar-month payslip"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

    def test_parameter_edit_does_not_change_finalized_result_snapshot(self):
        case = self._make_case("Finalized Snapshot", 10_000_000)
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        employee_total = employee_line.total
        employer_total = employer_line.total
        employee_result_id = employee_line.l10n_id_bpjs_kes_result_kind
        employer_result_id = employer_line.l10n_id_bpjs_kes_result_kind
        case["payslip"].action_payslip_done()

        parameter = self.env.ref("l10n_id_payroll.bpjs_parameters_2026_12")
        parameter.write(
            {
                "employee_rate": 2.0,
                "employer_rate": 5.0,
                "change_reason": (
                    "Verify finalized payslip snapshots remain stable after "
                    "a setting edit."
                ),
            }
        )
        self.env.invalidate_all()
        self.assertEqual(case["payslip"].state, "done")
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, employee_total)
        self.assertEqual(employer_line.total, employer_total)
        self.assertEqual(employee_line.l10n_id_bpjs_kes_result_kind, employee_result_id)
        self.assertEqual(employer_line.l10n_id_bpjs_kes_result_kind, employer_result_id)
        self.assertEqual(employee_line.l10n_id_bpjs_kes_company_id, case["company"])
        self.assertEqual(
            employee_line.l10n_id_bpjs_kes_contribution_month, date(2026, 12, 1)
        )

    def test_get_lines_dict_handles_multiple_payslips(self):
        cases = [
            self._make_case("Multi Result Company A", 10_000_000),
            self._make_case("Multi Result Company B", 12_000_000),
        ]
        payslips = (cases[0]["payslip"] | cases[1]["payslip"]).with_context(
            allowed_company_ids=[case["company"].id for case in cases]
        )

        lines = payslips.get_lines_dict()

        for case in cases:
            employee_line = lines[f"BPJS_STANDARD_EMPLOYEE-{case['version'].id}"]
            employer_line = lines[f"BPJS_STANDARD_EMPLOYER-{case['version'].id}"]
            for line, result_kind in (
                (employee_line, "standard_employee"),
                (employer_line, "standard_employer"),
            ):
                self.assertEqual(line["l10n_id_bpjs_kes_result_kind"], result_kind)
                self.assertEqual(
                    line["l10n_id_bpjs_kes_company_id"], case["company"].id
                )
                self.assertEqual(
                    line["l10n_id_bpjs_kes_contribution_month"], date(2026, 12, 1)
                )

    def test_missing_participation_unreviewed_wage_earlier_parameters_and_non_idr(self):
        cases = [
            (
                "Unset Participation",
                {"configure_participation": False},
                "participation status",
            ),
            (
                "Unreviewed Wage",
                {"reviewed": False},
                "Review the BPJS monthly basic wage",
            ),
            (
                "Earlier Period",
                {"month_start": date(2026, 1, 1), "month_end": date(2026, 1, 31)},
                "rates and ceiling",
            ),
            (
                "Non IDR",
                {"currency": self.env.ref("base.USD")},
                "only be calculated for an IDR company",
            ),
        ]
        for name, options, message in cases:
            with self.subTest(name=name):
                case = self._make_case(name, 10_000_000, **options)
                with self.assertRaisesRegex(UserError, message), self.cr.savepoint():
                    case["payslip"].compute_sheet()

    def test_2027_selects_the_new_bpjs_kesehatan_parameter_period(self):
        december_2026 = self.env["l10n.id.bpjs.kes.parameter"]._get_for_period(
            date(2026, 12, 1), date(2026, 12, 31)
        )
        self.assertEqual(december_2026.employee_rate, 1.0)
        self.assertEqual(december_2026.employer_rate, 4.0)
        self.assertEqual(december_2026.wage_ceiling, 12_000_000)

        parameter = self.env["l10n.id.bpjs.kes.parameter"]._get_for_period(
            date(2027, 1, 1), date(2027, 1, 31)
        )

        self.assertEqual(parameter.employee_rate, 1.0)
        self.assertEqual(parameter.employer_rate, 4.0)
        self.assertEqual(parameter.additional_family_rate, 1.0)
        self.assertEqual(parameter.wage_ceiling, 12_000_000)
        self.assertIn("Perpres 117/2026", parameter.change_reason)

        with self.assertRaisesRegex(UserError, "Configure BPJS Kesehatan rates"):
            self.env["l10n.id.bpjs.kes.parameter"]._get_for_period(
                date(2028, 1, 1), date(2028, 1, 31)
            )
