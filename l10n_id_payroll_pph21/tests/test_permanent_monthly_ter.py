from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21PermanentMonthlyTer(BaseCommon):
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

    def _make_income_rule(self):
        category = (
            self.env["payroll.salary.rule.category"]
            .with_company(self.env.company)
            .create(
                {
                    "name": "PPh 21 Monthly TER Test Basic",
                    "code": "PPH21_TEST_BASIC",
                }
            )
        )
        return (
            self.env["payroll.salary.rule"]
            .with_company(self.env.company)
            .create(
                {
                    "name": "PPh 21 Monthly TER Test Basic Pay",
                    "code": "PPH21_TEST_BASIC_PAY",
                    "sequence": 10,
                    "category_id": category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = 10000000",
                    "l10n_id_pph21_classification": "taxable_income",
                }
            )
        )

    def _make_case(
        self,
        employee_category="permanent",
        payment_date=date(2026, 2, 5),
        payment_method="monthly",
        tax_id_state="no_valid_tax_id",
        contract_date_end=False,
    ):
        company = self.env.company
        tax_year = payment_date.year
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Permanent Monthly TER Employee",
                    "company_id": company.id,
                }
            )
        )
        contract = employee.version_id
        contract.write(
            {
                "contract_date_start": date(tax_year, 1, 1),
                "contract_date_end": contract_date_end,
                "wage": 10_000_000,
            }
        )
        profile_values = {
            "employee_id": employee.id,
            "tax_year": tax_year,
            "employee_category": employee_category,
            "ptkp_code": "TK/0",
            "ptkp_review_state": "reviewed",
            "residency_scope": "domestic_resident",
            "tax_id_state": tax_id_state,
        }
        if tax_id_state == "valid":
            profile_values.update(
                {"tax_id_type": "nik", "tax_id_number": "0000000000000000"}
            )
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            profile_values
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 Permanent Monthly TER Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(tax_year, 1, 1),
                "date_end": date(tax_year, 12, 31),
            }
        )

        income_rule = self._make_income_rule()
        pph_rule = self.env.ref("l10n_id_payroll_pph21.salary_rule_pph21_withholding")
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Monthly TER Test Net",
                    "code": "PPH21_TEST_NET",
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Monthly TER Test Net Pay",
                    "code": "PPH21_TEST_NET_PAY",
                    "sequence": 1000,
                    "category_id": net_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_p"
                    "ython_co"
                    "mpute": "result = categories.PPH21_TEST_BASIC + categories.DED",
                    "l10n_id_pph21_classification": "outside_pph21",
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Permanent Monthly TER Test Structure",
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
                    "date_from": date(tax_year, 1, 1),
                    "date_to": date(tax_year, 1, 31),
                    "l10n_id_pph21_payment_date": payment_date,
                    "l10n_id_pph21_payment_method": payment_method,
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

    def test_confirmation_withholds_monthly_ter_and_freezes_the_working_paper(self):
        case = self._make_case()
        payslip = case["payslip"]

        payslip.action_payslip_done()

        pph_line = payslip.line_ids.filtered("l10n_id_pph21_result_kind")
        net_line = payslip.line_ids.filtered(
            lambda line: line.code == "PPH21_TEST_NET_PAY"
        )
        self.assertEqual(payslip.state, "done")
        self.assertEqual(len(pph_line), 1)
        self.assertEqual(pph_line.l10n_id_pph21_result_kind, "withholding")
        self.assertEqual(pph_line.total, -240_000)
        self.assertEqual(net_line.total, 9_760_000)
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 10_000_000)
        self.assertEqual(payslip.l10n_id_pph21_tax_period, date(2026, 2, 1))

        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot.tax_year, 2026)
        self.assertEqual(snapshot.tax_period, date(2026, 2, 1))
        self.assertEqual(snapshot.ptkp_code, "TK/0")
        self.assertEqual(snapshot.employee_category, "permanent")
        self.assertEqual(snapshot.payment_method, "monthly")
        self.assertEqual(snapshot.tax_id_state, "no_valid_tax_id")
        self.assertEqual(snapshot.withholding_multiplier, 1.2)
        self.assertEqual(snapshot.ter_category, "a")
        self.assertEqual(snapshot.ter_rate_percent, 2.0)
        self.assertEqual(snapshot.taxable_gross, 10_000_000)
        self.assertEqual(snapshot.tax_amount_before_multiplier, 200_000)
        self.assertEqual(snapshot.withholding_amount, 240_000)
        self.assertEqual(snapshot.employer_id, case["employer"])
        self.assertEqual(snapshot.employer_npwp, "0123456789012345")
        self.assertEqual(snapshot.paying_company_id, self.env.company)
        self.assertEqual(snapshot.nitku, "1234567890123456789012")
        self.assertTrue(snapshot.statutory_version_id)
        source_line = snapshot.source_line_ids.filtered(
            lambda line: line.salary_rule_id == case["income_rule"]
        )
        self.assertEqual(len(source_line), 1)
        self.assertEqual(source_line.classification, "taxable_income")
        self.assertEqual(source_line.amount, 10_000_000)

        case["profile"].write({"ptkp_code": "K/3"})
        case["profile"].write({"employee_category": "non_permanent"})
        case["income_rule"].write({"code": "PPH21_TEST_BASIC_CHANGED"})
        with self.assertRaisesRegex(UserError, "confirmed PPh 21 calculation"):
            payslip.write({"l10n_id_pph21_payment_method": "daily"})
        self.assertEqual(pph_line.total, -240_000)
        self.assertEqual(snapshot.ptkp_code, "TK/0")
        self.assertEqual(snapshot.employee_category, "permanent")
        self.assertEqual(source_line.rule_code, "PPH21_TEST_BASIC_PAY")
        self.assertEqual(source_line.amount, 10_000_000)

    def test_refund_links_original_snapshot_and_keeps_confirmed_pph_result_after_source_edits(  # noqa: E501
        self,
    ):
        case = self._make_case(tax_id_state="valid")
        payslip = case["payslip"]
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_pph21_snapshot_ids
        original_version = snapshot.statutory_version_id
        original_result = payslip.line_ids.filtered("l10n_id_pph21_result_kind")
        original_result_amount = original_result.total

        case["profile"].write({"ptkp_code": "K/3"})
        case["income_rule"].write(
            {
                "code": "PPH21_TEST_BASIC_CHANGED",
                "amount_python_compute": "result = 12000000",
                "l10n_id_pph21_classification": "non_taxable_income",
            }
        )
        mapping = self.env["l10n.id.payroll.pph21.employer.mapping"].search(
            [("employer_id", "=", case["employer"].id)], limit=1
        )
        mapping.write({"nitku": "9876543210987654321098"})
        revised_tables = snapshot.statutory_version_id.copy(
            {"code": "PPH21-2026-refund-test"}
        )
        revised_tables.ter_line_ids[:1].write({"rate_percent": 7})
        revised_tables.action_publish()

        payslip.refund_sheet()

        refund = payslip.refunded_id
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.l10n_id_pph21_reversal_snapshot_id, snapshot)
        self.assertEqual(refund.l10n_id_pph21_tax_period, snapshot.tax_period)
        refund_result = refund.line_ids.filtered("l10n_id_pph21_result_kind")
        self.assertEqual(refund_result.total, original_result_amount)
        self.assertEqual(refund_result.total, snapshot.result_amount)
        self.assertFalse(refund.l10n_id_pph21_snapshot_ids)
        self.assertEqual(snapshot.ptkp_code, "TK/0")
        self.assertEqual(snapshot.nitku, "1234567890123456789012")
        self.assertEqual(snapshot.statutory_version_id, original_version)
        self.assertEqual(revised_tables.year_id.active_version_id, revised_tables)
        self.assertEqual(
            snapshot.source_line_ids.filtered(
                lambda line: line.salary_rule_id == case["income_rule"]
            ).amount,
            10_000_000,
        )

    def test_explicit_replacement_records_changed_calculation_and_preserves_original_snapshot(  # noqa: E501
        self,
    ):
        case = self._make_case(tax_id_state="valid")
        payslip = case["payslip"]
        payslip.action_payslip_done()
        original_snapshot = payslip.l10n_id_pph21_snapshot_ids

        with self.assertRaisesRegex(
            UserError, "must be fully refunded before creating a replacement"
        ):
            payslip.action_l10n_id_pph21_create_replacement()

        payslip.refund_sheet()
        self.assertEqual(payslip.refunded_id.state, "done")

        mapping = self.env["l10n.id.payroll.pph21.employer.mapping"].search(
            [("employer_id", "=", case["employer"].id)], limit=1
        )
        mapping.write({"nitku": "9876543210987654321098"})

        action = payslip.action_l10n_id_pph21_create_replacement()
        replacement = self.env["payroll.payslip"].browse(action["res_id"])
        replacement.write(
            {
                "l10n_id_pph21_payment_date": payslip.l10n_id_pph21_payment_date,
                "l10n_id_pph21_payment_method": "monthly",
            }
        )
        case["profile"].write(
            {"ptkp_code": "K/3", "ptkp_review_state": "reviewed"}
        )
        case["income_rule"].write({"amount_python_compute": "result = 12000000"})
        with self.assertRaisesRegex(
            UserError, "Enter a reason before confirming a PPh 21 replacement"
        ):
            replacement.action_payslip_done()
        replacement.write(
            {"l10n_id_pph21_recalculation_reason": "Corrected taxable salary and PTKP."}
        )

        replacement.action_payslip_done()

        replacement_snapshot = replacement.l10n_id_pph21_snapshot_ids
        self.assertEqual(
            replacement_snapshot.recalculation_of_snapshot_id, original_snapshot
        )
        self.assertEqual(
            replacement_snapshot.recalculation_reason,
            "Corrected taxable salary and PTKP.",
        )
        self.assertEqual(replacement_snapshot.ptkp_code, "K/3")
        self.assertEqual(replacement_snapshot.nitku, "9876543210987654321098")
        self.assertEqual(
            replacement_snapshot.source_line_ids.filtered(
                lambda line: line.salary_rule_id == case["income_rule"]
            ).amount,
            12_000_000,
        )
        self.assertNotEqual(
            replacement_snapshot.result_amount, original_snapshot.result_amount
        )
        self.assertEqual(original_snapshot.ptkp_code, "TK/0")
        self.assertEqual(original_snapshot.nitku, "1234567890123456789012")
        self.assertEqual(original_snapshot.result_amount, -200_000)

    def test_canceled_original_allows_one_replacement_at_a_time(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case(tax_id_state="valid")
        payslip = case["payslip"]
        payslip.action_payslip_done()

        with self.assertRaisesRegex(
            UserError, "must be fully refunded before creating a replacement"
        ):
            payslip.action_l10n_id_pph21_create_replacement()

        payslip.action_payslip_cancel()
        action = payslip.action_l10n_id_pph21_create_replacement()
        replacement = self.env["payroll.payslip"].browse(action["res_id"])

        with self.assertRaisesRegex(
            UserError, "Cancel or fully refund the existing PPh 21 replacement"
        ):
            payslip.action_l10n_id_pph21_create_replacement()

        replacement.action_payslip_cancel()
        next_action = payslip.action_l10n_id_pph21_create_replacement()
        self.assertTrue(self.env["payroll.payslip"].browse(next_action["res_id"]))

    def test_missing_reviewed_profile_stops_confirmation(self):
        case = self._make_case()
        case["profile"].unlink()

        with self.assertRaisesRegex(
            UserError, "Create one PPh 21 employee tax profile"
        ):
            case["payslip"].action_payslip_done()

    def test_nonpermanent_monthly_ter_uses_the_payment_month_and_snapshots_category(
        self,
    ):
        case = self._make_case(
            employee_category="non_permanent",
            tax_id_state="valid",
        )

        case["payslip"].action_payslip_done()

        pph_line = case["payslip"].line_ids.filtered("l10n_id_pph21_result_kind")
        snapshot = case["payslip"].l10n_id_pph21_snapshot_ids
        self.assertEqual(pph_line.total, -200_000)
        self.assertEqual(case["payslip"].l10n_id_pph21_tax_period, date(2026, 2, 1))
        self.assertEqual(snapshot.employee_category, "non_permanent")
        self.assertEqual(snapshot.payment_method, "monthly")
        self.assertEqual(snapshot.payment_date, date(2026, 2, 5))
        self.assertEqual(snapshot.withholding_multiplier, 1.0)

    def test_nonpermanent_monthly_ter_applies_no_valid_tax_id_treatment(self):
        case = self._make_case(employee_category="non_permanent")

        case["payslip"].action_payslip_done()

        pph_line = case["payslip"].line_ids.filtered("l10n_id_pph21_result_kind")
        snapshot = case["payslip"].l10n_id_pph21_snapshot_ids
        self.assertEqual(pph_line.total, -240_000)
        self.assertEqual(snapshot.tax_id_state, "no_valid_tax_id")
        self.assertEqual(snapshot.tax_amount_before_multiplier, 200_000)
        self.assertEqual(snapshot.withholding_multiplier, 1.2)

    def test_nonpermanent_december_payment_after_contract_end_skips_annual_reconciliation(  # noqa: E501
        self,
    ):
        case = self._make_case(
            employee_category="non_permanent",
            payment_date=date(2026, 12, 5),
            contract_date_end=date(2026, 11, 30),
            tax_id_state="valid",
        )

        case["payslip"].action_payslip_done()

        pph_line = case["payslip"].line_ids.filtered("l10n_id_pph21_result_kind")
        snapshot = case["payslip"].l10n_id_pph21_snapshot_ids
        self.assertEqual(pph_line.total, -200_000)
        self.assertEqual(snapshot.tax_period, date(2026, 12, 1))
        self.assertEqual(snapshot.employee_category, "non_permanent")

    def test_missing_employee_category_is_not_inferred_from_contract(self):
        case = self._make_case(employee_category=False)

        self.assertFalse(case["profile"].employee_category)
        with self.assertRaisesRegex(UserError, "Review.*employee category"):
            case["payslip"].action_payslip_done()

    def test_missing_payment_method_is_not_inferred_from_payroll_period(self):
        case = self._make_case(payment_method=False)

        self.assertFalse(case["payslip"].l10n_id_pph21_payment_method)
        with self.assertRaisesRegex(UserError, "Set the PPh 21 payment method"):
            case["payslip"].action_payslip_done()

    def test_permanent_employee_rejects_daily_payment_method(self):
        case = self._make_case(
            employee_category="permanent",
            payment_method="daily",
            tax_id_state="valid",
        )

        with self.assertRaisesRegex(
            UserError, "daily PPh 21 method is only for non-permanent employees"
        ):
            case["payslip"].action_payslip_done()

    def test_permanent_december_routes_to_final_period_reconciliation(self):
        case = self._make_case(
            payment_date=date(2026, 12, 5),
            tax_id_state="valid",
        )

        case["payslip"].action_payslip_done()

        snapshot = case["payslip"].l10n_id_pph21_snapshot_ids
        pph_line = case["payslip"].line_ids.filtered("l10n_id_pph21_result_kind")
        self.assertEqual(snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(snapshot.employee_category, "permanent")
        self.assertEqual(snapshot.payment_method, "monthly")
        self.assertEqual(pph_line.total, 0)

    def test_missing_classification_stops_nonpermanent_confirmation(self):
        case = self._make_case(
            employee_category="non_permanent",
            tax_id_state="valid",
        )
        case["income_rule"].write({"l10n_id_pph21_classification": False})

        with self.assertRaisesRegex(UserError, "Set a PPh 21 classification"):
            case["payslip"].action_payslip_done()

    def test_missing_statutory_monthly_table_stops_nonpermanent_confirmation(self):
        case = self._make_case(
            employee_category="non_permanent",
            payment_date=date(2028, 2, 5),
            tax_id_state="valid",
        )

        with self.assertRaisesRegex(
            UserError, "No complete PPh 21 statutory table version"
        ):
            case["payslip"].action_payslip_done()
