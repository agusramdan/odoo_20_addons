from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21NonPermanentDaily(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def setUp(self):
        super().setUp()
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        self.env.company.sudo().currency_id = idr

    def _make_case(self, gross):
        company = self.env.company
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Non-permanent Daily Test Employee",
                    "company_id": company.id,
                }
            )
        )
        contract = employee.version_id
        contract.write({"contract_date_start": date(2026, 1, 1), "wage": gross})
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "employee_category": "non_permanent",
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "no_valid_tax_id",
            }
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 Non-permanent Daily Test Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )

        income_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Daily Test Taxable Income",
                    "code": "PPH21_DAILY_INCOME",
                }
            )
        )
        income_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Daily Test Payment",
                    "code": "PPH21_DAILY_PAYMENT",
                    "sequence": 10,
                    "category_id": income_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": f"result = {gross}",
                    "l10n_id_pph21_classification": "taxable_income",
                }
            )
        )
        pph_rule = self.env.ref("l10n_id_payroll_pph21.salary_rule_pph21_withholding")
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Daily Test Net",
                    "code": "PPH21_DAILY_NET",
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Daily Test Net Pay",
                    "code": "PPH21_DAILY_NET_PAY",
                    "sequence": 1000,
                    "category_id": net_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount"
                    "_pytho"
                    "n_comp"
                    "ute": "result = categories.PPH21_DAILY_INCOME + categories.DED",
                    "l10n_id_pph21_classification": "outside_pph21",
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Non-permanent Daily Test Structure",
                    "rule_ids": [
                        Command.set([income_rule.id, pph_rule.id, net_rule.id])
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
                    "contract_id": contract.id,
                    "struct_id": structure.id,
                    "company_id": company.id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                    "l10n_id_pph21_payment_date": date(2026, 12, 31),
                    "l10n_id_pph21_payment_method": "daily",
                }
            )
        )
        return {
            "employee": employee,
            "profile": profile,
            "employer": employer,
            "income_rule": income_rule,
            "payslip": payslip,
        }

    def _confirm(self, gross):
        case = self._make_case(gross)
        payslip = case["payslip"]
        payslip.compute_sheet()
        payslip.action_payslip_done()
        pph_line = payslip.line_ids.filtered("l10n_id_pph21_result_kind")
        net_line = payslip.line_ids.filtered(
            lambda line: line.code == "PPH21_DAILY_NET_PAY"
        )
        self.assertEqual(payslip.state, "done")
        self.assertEqual(len(pph_line), 1)
        self.assertEqual(len(net_line), 1)
        self.assertEqual(len(payslip.l10n_id_pph21_snapshot_ids), 1)
        return case, pph_line, net_line, payslip.l10n_id_pph21_snapshot_ids

    def _assert_daily_ter(self, gross, expected_withholding):
        case, pph_line, net_line, snapshot = self._confirm(gross)

        self.assertEqual(pph_line.total, -expected_withholding)
        self.assertEqual(net_line.total, gross - expected_withholding)
        self.assertEqual(snapshot.tax_year, 2026)
        self.assertEqual(snapshot.tax_period, date(2026, 12, 1))
        self.assertEqual(snapshot.payment_date, date(2026, 12, 31))
        self.assertEqual(snapshot.employee_category, "non_permanent")
        self.assertEqual(snapshot.payment_method, "daily")
        self.assertEqual(snapshot.calculation_method, "daily_ter")
        self.assertEqual(snapshot.ter_category, "daily")
        self.assertEqual(snapshot.ter_rate_percent, 0.5)
        self.assertEqual(snapshot.taxable_gross, gross)
        self.assertEqual(snapshot.taxable_base, gross)
        self.assertEqual(snapshot.tax_amount_before_multiplier, gross * 0.005)
        self.assertEqual(snapshot.withholding_multiplier, 1.2)
        self.assertEqual(snapshot.withholding_amount, expected_withholding)
        self.assertTrue(snapshot.statutory_version_id)

        source_line = snapshot.source_line_ids.filtered(
            lambda line: line.salary_rule_id == case["income_rule"]
        )
        self.assertEqual(len(source_line), 1)
        self.assertEqual(source_line.classification, "taxable_income")
        self.assertEqual(source_line.amount, gross)

    def test_daily_ter_applies_below_the_inclusive_threshold(self):
        self._assert_daily_ter(1_000_000, 6_000)

    def test_daily_ter_includes_the_exact_threshold(self):
        self._assert_daily_ter(2_500_000, 15_000)

    def test_daily_payment_above_threshold_uses_article17_on_half_gross(self):
        gross = 121_003_000
        case, pph_line, net_line, snapshot = self._confirm(gross)

        self.assertEqual(pph_line.total, -3_690_180)
        self.assertEqual(net_line.total, gross - 3_690_180)
        self.assertEqual(snapshot.employee_category, "non_permanent")
        self.assertEqual(snapshot.payment_method, "daily")
        self.assertEqual(snapshot.calculation_method, "article17_half")
        self.assertEqual(snapshot.ter_category, "daily")
        self.assertEqual(snapshot.ter_rate_percent, 0)
        self.assertEqual(snapshot.taxable_gross, gross)
        self.assertEqual(snapshot.taxable_base, 60_501_000)
        self.assertEqual(snapshot.tax_amount_before_multiplier, 3_075_150)
        self.assertEqual(snapshot.withholding_multiplier, 1.2)
        self.assertEqual(snapshot.withholding_amount, 3_690_180)
        self.assertEqual(snapshot.result_amount, -3_690_180)
        self.assertEqual(snapshot.statutory_version_id.tax_year, 2026)

        source_line = snapshot.source_line_ids.filtered(
            lambda line: line.salary_rule_id == case["income_rule"]
        )
        self.assertEqual(len(source_line), 1)
        self.assertEqual(source_line.classification, "taxable_income")
        self.assertEqual(source_line.amount, gross)

    def test_daily_method_rejects_permanent_employee_profile(self):
        case = self._make_case(1_000_000)
        case["profile"].write({"employee_category": "permanent"})

        with self.assertRaisesRegex(UserError, "only for non-permanent employees"):
            case["payslip"].compute_sheet()

    def test_daily_method_requires_a_payment_date(self):
        case = self._make_case(1_000_000)
        case["payslip"].write({"l10n_id_pph21_payment_date": False})

        with self.assertRaisesRegex(UserError, "Set the PPh 21 payment or due date"):
            case["payslip"].compute_sheet()
