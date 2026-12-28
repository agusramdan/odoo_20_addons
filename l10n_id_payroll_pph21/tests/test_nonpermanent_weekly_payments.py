from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21NonpermanentWeeklyPayments(BaseCommon):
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

    def _make_case(
        self, payment_method, workdays, gross, tax_id_state="valid", payment_date=None
    ):
        company = self.env.company
        payment_date = payment_date or date(2026, 2, 5)
        if not getattr(self, "employer", False):
            self.employer = self.env["l10n.id.payroll.pph21.employer"].create(
                {
                    "name": "PPh 21 Non-Permanent Payment Employer",
                    "npwp": "123456789012345",
                    "user_ids": [Command.set(self.env.user.ids)],
                }
            )
            self.env["l10n.id.payroll.pph21.employer.mapping"].create(
                {
                    "employer_id": self.employer.id,
                    "company_id": company.id,
                    "nitku": "1234567890123456789012",
                    "date_start": date(2026, 1, 1),
                    "date_end": date(2026, 12, 31),
                }
            )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh 21 {payment_method} Employee {gross} {workdays}",
                    "company_id": company.id,
                }
            )
        )
        contract = employee.version_id
        contract.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "contract_date_end": date(2026, 12, 31)
                if payment_date.month == 12
                else False,
                "wage": 1_000_000,
            }
        )
        profile_values = {
            "employee_id": employee.id,
            "tax_year": payment_date.year,
            "employee_category": "non_permanent",
            "ptkp_code": "TK/0",
            "ptkp_review_state": "reviewed",
            "residency_scope": "domestic_resident",
            "tax_id_state": tax_id_state,
        }
        if tax_id_state == "valid":
            profile_values.update(
                {"tax_id_type": "nik", "tax_id_number": "3174010101900001"}
            )
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            profile_values
        )
        category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "nam"
                    "e": f"PPh 21 {payment_method} Gross Category {gross} {workdays}",
                    "code": f"PPH21_{payment_method.upper()}_{gross}_{workdays}",
                }
            )
        )
        income_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh 21 {payment_method} Gross {gross} {workdays}",
                    "code": f"PPH21_{payment_method.upper()}_GROSS_{gross}_{workdays}",
                    "sequence": 10,
                    "category_id": category.id,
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
                    "name": f"PPh 21 {payment_method} Net Category {gross} {workdays}",
                    "code": f"PPH21_{payment_method.upper()}_NET_{gross}_{workdays}",
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh 21 {payment_method} Net Pay {gross} {workdays}",
                    "cod"
                    "e": f"PPH21_{payment_method.upper()}_NET_PAY_{gross}_{workdays}",
                    "sequence": 1000,
                    "category_id": net_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_p"
                    "ython_co"
                    "mpute": f"result = categories.{category.code} + categories.DED",
                    "l10n_id_pph21_classification": "outside_pph21",
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh 21 {payment_method} Structure {gross} {workdays}",
                    "rule_ids": [
                        Command.set([income_rule.id, pph_rule.id, net_rule.id])
                    ],
                }
            )
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": date(payment_date.year, payment_date.month, 1),
                "date_to": payment_date,
                "l10n_id_pph21_payment_date": payment_date,
                "l10n_id_pph21_payment_method": payment_method,
                "l10n_id_pph21_workdays": workdays,
            }
        )
        return {
            "employee": employee,
            "profile": profile,
            "income_rule": income_rule,
            "payslip": payslip,
        }

    def test_weekly_unit_and_job_completion_payments_use_average_daily_rules(self):
        cases = (
            (2_000_000, 2, 10_000, "daily_ter", 1_000_000, 1.0),
            (4_000_000, 4, 24_000, "daily_ter", 1_000_000, 1.2),
            (5_000_000, 2, 25_000, "daily_ter", 2_500_000, 1.0),
            (400_000_000, 2, 28_800_000, "article17_half", 200_000_000, 1.2),
        )
        for payment_method in ("weekly", "unit", "job_completion"):
            for (
                gross,
                workdays,
                expected_withholding,
                calculation_method,
                taxable_base,
                multiplier,
            ) in cases:
                tax_id_state = "no_valid_tax_id" if multiplier == 1.2 else "valid"
                payment_date = (
                    date(2026, 12, 31)
                    if calculation_method == "article17_half"
                    else date(2026, 2, 5)
                )
                case = self._make_case(
                    payment_method, workdays, gross, tax_id_state, payment_date
                )
                payslip = case["payslip"]

                payslip.compute_sheet()
                payslip.action_payslip_done()

                pph_line = payslip.line_ids.filtered("l10n_id_pph21_result_kind")
                self.assertEqual(payslip.state, "done")
                self.assertEqual(len(pph_line), 1)
                self.assertEqual(pph_line.total, -expected_withholding)
                self.assertEqual(payslip.l10n_id_pph21_taxable_gross, gross)
                self.assertEqual(
                    payslip.l10n_id_pph21_tax_period, payment_date.replace(day=1)
                )

                snapshot = payslip.l10n_id_pph21_snapshot_ids
                self.assertEqual(len(snapshot), 1)
                self.assertEqual(snapshot.employee_category, "non_permanent")
                self.assertEqual(snapshot.payment_method, payment_method)
                self.assertEqual(snapshot.calculation_method, calculation_method)
                self.assertEqual(snapshot.workdays, workdays)
                self.assertEqual(snapshot.average_daily_gross, gross / workdays)
                self.assertEqual(snapshot.taxable_gross, gross)
                self.assertEqual(snapshot.taxable_base, taxable_base)
                self.assertEqual(snapshot.payment_date, payment_date)
                self.assertEqual(
                    snapshot.tax_amount_before_multiplier,
                    expected_withholding / multiplier,
                )
                self.assertEqual(snapshot.ter_category, "daily")
                self.assertEqual(
                    snapshot.ter_rate_percent,
                    0.5 if calculation_method == "daily_ter" else 0,
                )
                self.assertEqual(snapshot.withholding_multiplier, multiplier)
                self.assertEqual(snapshot.withholding_amount, expected_withholding)
                self.assertEqual(snapshot.result_amount, -expected_withholding)
                self.assertTrue(snapshot.statutory_version_id)
                self.assertEqual(snapshot.tax_period, payment_date.replace(day=1))
                source_line = snapshot.source_line_ids.filtered(
                    lambda line, case=case: line.salary_rule_id == case["income_rule"]
                )
                self.assertEqual(len(source_line), 1)
                self.assertEqual(source_line.classification, "taxable_income")
                self.assertEqual(source_line.amount, gross)

                with self.assertRaisesRegex(UserError, "confirmed PPh 21 calculation"):
                    payslip.write({"l10n_id_pph21_workdays": workdays + 1})
                self.assertEqual(snapshot.workdays, workdays)

    def test_weekly_unit_and_job_completion_payments_require_positive_workdays(self):
        for payment_method in ("weekly", "unit", "job_completion"):
            for workdays in (0, -1):
                case = self._make_case(payment_method, workdays, 2_000_000)

                with (
                    self.assertRaisesRegex(UserError, "positive number of workdays"),
                    self.cr.savepoint(),
                ):
                    case["payslip"].compute_sheet()
