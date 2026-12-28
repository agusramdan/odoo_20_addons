from datetime import date
from uuid import uuid4

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from .test_standard_contribution import TestStandardContribution

_ADJUSTMENT_RULES = {
    ("jht", "employee"): "jht_employee_adjustment",
    ("jht", "employer"): "jht_employer_adjustment",
    ("jkk", "employer"): "jkk_employer_adjustment",
    ("jkm", "employer"): "jkm_employer_adjustment",
    ("jp", "employee"): "jp_employee_adjustment",
    ("jp", "employer"): "jp_employer_adjustment",
}


class TestContributionAdjustments(TestStandardContribution):
    def _add_adjustment_rules(self, payslip, keys):
        rules = [
            self.env.ref(
                f"l10n_id_payroll_bpjs_ket.salary_rule_{_ADJUSTMENT_RULES[key]}"
            )
            for key in keys
        ]
        payslip.struct_id.write({"rule_ids": [Command.link(rule.id) for rule in rules]})
        return rules

    def test_positive_and_negative_program_share_adjustments_keep_month_reason_and_line_context(  # noqa: E501
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        all_keys = list(_ADJUSTMENT_RULES)
        self._add_adjustment_rules(payslip, all_keys)
        adjustment_values = [
            ("jht", "employee", 10_000, "Increase the prior employee JHT amount."),
            ("jht", "employer", -2_000, "Credit the prior employer JHT overcharge."),
            ("jkk", "employer", -3_000, "Credit the prior JKK overcharge."),
            ("jkm", "employer", 4_000, "Add the omitted prior JKM amount."),
            ("jp", "employee", -5_000, "Credit the prior employee JP overcharge."),
            ("jp", "employer", 6_000, "Add the omitted prior employer JP amount."),
        ]

        with Form(payslip) as payslip_form:
            for program, share, amount, reason in adjustment_values:
                adjustment_lines = (
                    payslip_form.l10n_id_bpjs_ket_contribution_adjustment_ids
                )
                with adjustment_lines.new() as adjustment:
                    adjustment.program = program
                    adjustment.share = share
                    adjustment.amount = amount
                    adjustment.contribution_month = date(2026, 2, 1)
                    adjustment.reason = reason

        payslip.compute_sheet()
        adjustment_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in payslip.line_ids.filtered(
                lambda line: (
                    line.l10n_id_bpjs_ket_result_kind
                    and line.l10n_id_bpjs_ket_result_kind.endswith("_adjustment")
                )
            )
        }
        self.assertEqual(adjustment_lines["jht_employee_adjustment"].total, -10_000)
        self.assertEqual(adjustment_lines["jht_employer_adjustment"].total, -2_000)
        self.assertEqual(adjustment_lines["jkk_employer_adjustment"].total, -3_000)
        self.assertEqual(adjustment_lines["jkm_employer_adjustment"].total, 4_000)
        self.assertEqual(adjustment_lines["jp_employee_adjustment"].total, 5_000)
        self.assertEqual(adjustment_lines["jp_employer_adjustment"].total, 6_000)
        net_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == case["net_rule"]
        )
        self.assertEqual(net_line.total, 5_295_000)
        self.assertEqual(
            set(
                adjustment_lines[
                    "jht_employee_adjustment"
                ].l10n_id_bpjs_ket_adjustment_ids.mapped("reason")
            ),
            {"Increase the prior employee JHT amount."},
        )
        for line in adjustment_lines.values():
            self.assertEqual(line.l10n_id_bpjs_ket_company_id, case["company"])
            self.assertEqual(line.l10n_id_bpjs_ket_contribution_month, date(2026, 3, 1))
            self.assertTrue(line.l10n_id_bpjs_ket_adjustment_ids)
            self.assertEqual(
                line.l10n_id_bpjs_ket_adjustment_ids.mapped("contribution_month"),
                [date(2026, 2, 1)],
            )
            self.assertEqual(
                line.l10n_id_bpjs_ket_adjustment_ids.mapped("payslip_id"), payslip
            )
            self.assertEqual(
                line.l10n_id_bpjs_ket_adjustment_ids.mapped("employee_id"),
                case["employee"],
            )
            self.assertEqual(
                line.l10n_id_bpjs_ket_adjustment_ids.mapped("company_id"),
                case["company"],
            )

        payslip.compute_sheet()
        recalculated_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in payslip.line_ids.filtered(
                lambda line: (
                    line.l10n_id_bpjs_ket_result_kind
                    and line.l10n_id_bpjs_ket_result_kind.endswith("_adjustment")
                )
            )
        }
        self.assertEqual(recalculated_lines["jht_employee_adjustment"].total, -10_000)
        self.assertEqual(recalculated_lines["jp_employee_adjustment"].total, 5_000)
        self.assertEqual(len(payslip.l10n_id_bpjs_ket_contribution_adjustment_ids), 6)

    def test_employee_jkk_and_jkm_adjustments_are_rejected(self):
        case = self._make_case(fixed_allowance=0)
        self._add_adjustment_rules(
            case["payslip"], [("jkk", "employer"), ("jkm", "employer")]
        )
        Adjustment = self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
            case["company"]
        )
        for program in ("jkk", "jkm"):
            with (
                self.subTest(program=program),
                self.assertRaisesRegex(
                    ValidationError, "Employee adjustments are limited"
                ),
                self.cr.savepoint(),
            ):
                Adjustment.create(
                    {
                        "payslip_id": case["payslip"].id,
                        "program": program,
                        "share": "employee",
                        "amount": 1_000,
                        "contribution_month": date(2026, 2, 1),
                        "reason": "Invalid employee share for this program.",
                    }
                )

    def test_original_month_and_reason_are_required(self):
        case = self._make_case(fixed_allowance=0)
        self._add_adjustment_rules(case["payslip"], [("jht", "employee")])
        Adjustment = self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
            case["company"]
        )
        base_values = {
            "payslip_id": case["payslip"].id,
            "program": "jht",
            "share": "employee",
            "amount": 1_000,
        }
        with (
            self.cr.savepoint(),
            self.assertRaisesRegex(
                ValidationError, "first day of the original contribution month"
            ),
        ):
            Adjustment.create({**base_values, "reason": "Missing original month."})
        with (
            self.assertRaisesRegex(ValidationError, "Enter a reason"),
            self.cr.savepoint(),
        ):
            Adjustment.create(
                {
                    **base_values,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "   ",
                }
            )
        with (
            self.assertRaisesRegex(
                ValidationError, "earlier than the regular payslip month"
            ),
            self.cr.savepoint(),
        ):
            Adjustment.create(
                {
                    **base_values,
                    "contribution_month": date(2026, 3, 1),
                    "reason": "A same-month correction must not be presented as a "
                    "prior-period adjustment.",
                }
            )

    def test_adjustments_require_regular_idr_calendar_month_payslip_and_adjustment_rule(
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        adjustment_rule = self._add_adjustment_rules(payslip, [("jht", "employee")])[0]
        Adjustment = self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
            case["company"]
        )
        valid_values = {
            "payslip_id": payslip.id,
            "program": "jht",
            "share": "employee",
            "amount": 1_000,
            "contribution_month": date(2026, 2, 1),
            "reason": "Correct the prior JHT amount.",
        }

        payslip.struct_id.write(
            {
                "rule_ids": [
                    Command.set(
                        [case["gross_rule"].id, case["net_rule"].id, adjustment_rule.id]
                    )
                ]
            }
        )
        with (
            self.assertRaisesRegex(
                ValidationError, "regular BPJS contribution payslip"
            ),
            self.cr.savepoint(),
        ):
            Adjustment.create(valid_values)

        payslip.struct_id.write(
            {
                "rule_ids": [
                    Command.set(
                        [case["gross_rule"].id, case["net_rule"].id, adjustment_rule.id]
                    )
                ]
            }
        )
        standard_rule = self.env.ref(
            "l10n_id_payroll_bpjs_ket.salary_rule_jht_employee"
        )
        payslip.struct_id.write({"rule_ids": [Command.link(standard_rule.id)]})
        payslip.date_to = date(2026, 3, 30)
        with (
            self.assertRaisesRegex(ValidationError, "calendar-month payslip"),
            self.cr.savepoint(),
        ):
            Adjustment.create(valid_values)
        payslip.date_to = date(2026, 3, 31)
        usd = self.env.ref("base.USD")
        case["company"].currency_id = usd
        with (
            self.assertRaisesRegex(ValidationError, "IDR company"),
            self.cr.savepoint(),
        ):
            Adjustment.create(valid_values)

    def test_recalculation_requires_matching_adjustment_rule(self):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        rule = self._add_adjustment_rules(payslip, [("jht", "employee")])[0]
        adjustment = (
            self.env["l10n.id.bpjs.ket.contribution.adjustment"]
            .with_company(case["company"])
            .create(
                {
                    "payslip_id": payslip.id,
                    "program": "jht",
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "Keep the prior month correction during a payslip "
                    "recalculation.",
                }
            )
        )
        payslip.compute_sheet()
        payslip.struct_id.write({"rule_ids": [Command.unlink(rule.id)]})
        with (
            self.assertRaisesRegex(UserError, "matching BPJS adjustment salary rule"),
            self.cr.savepoint(),
        ):
            payslip.compute_sheet()
        self.assertEqual(adjustment.amount, 10_000)

    def test_adjustments_are_limited_by_employee_company_and_payslip_access(self):
        case = self._make_case(fixed_allowance=0)
        self._add_adjustment_rules(case["payslip"], [("jht", "employee")])
        adjustment = (
            self.env["l10n.id.bpjs.ket.contribution.adjustment"]
            .with_company(case["company"])
            .create(
                {
                    "payslip_id": case["payslip"].id,
                    "program": "jht",
                    "share": "employee",
                    "amount": 1_000,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "Private company adjustment.",
                }
            )
        )
        other_company = (
            self.env["res.company"]
            .sudo()
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Restricted Adjustment Company",
                    "currency_id": self.env.ref("base.IDR").id,
                }
            )
        )
        restricted_user = new_test_user(
            self.env,
            login=f"bpjs-adjustment-{uuid4().hex}",
            groups="payroll.group_payroll_user",
            company_id=other_company.id,
            company_ids=[Command.set([other_company.id])],
        )
        restricted_adjustments = self.env[
            "l10n.id.bpjs.ket.contribution.adjustment"
        ].with_user(restricted_user)
        self.assertFalse(
            restricted_adjustments.search_count([("id", "=", adjustment.id)])
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_adjustments.create(
                {
                    "payslip_id": case["payslip"].id,
                    "program": "jht",
                    "share": "employee",
                    "amount": 1_000,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "Attempted access outside the allowed company.",
                }
            )
