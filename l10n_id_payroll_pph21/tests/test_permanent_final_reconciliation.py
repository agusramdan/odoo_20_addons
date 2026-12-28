from datetime import date

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21PermanentFinalReconciliation(BaseCommon):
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
        self,
        *,
        wage=10_000_000,
        contract_date_end=False,
        tax_subject_start_date=date(2026, 1, 1),
        tax_subject_end_date=date(2026, 12, 31),
    ):
        company = self.env.company
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Final Reconciliation Employee",
                    "company_id": company.id,
                }
            )
        )
        contract = employee.version_id
        contract.write(
            {
                "date_version": date(2026, 1, 1),
                "contract_date_start": date(2026, 1, 1),
                "contract_date_end": contract_date_end,
                "wage": wage,
            }
        )
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "employee_category": "permanent",
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "0000000000000000",
                "tax_subject_start_date": tax_subject_start_date,
                "tax_subject_end_date": tax_subject_end_date,
            }
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 Final Reconciliation Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        mapping = self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )

        category_values = self.env["payroll.salary.rule.category"].with_company(company)
        categories = {
            "taxable": category_values.create(
                {"name": "PPh 21 Final Taxable", "code": "PPH21_FINAL_TAXABLE"}
            ),
            "deduction": category_values.create(
                {
                    "name": "PPh 21 Final Permitted Deduction",
                    "code": "PPH21_FINAL_DEDUCTION",
                }
            ),
            "non_taxable": category_values.create(
                {
                    "name": "PPh 21 Final Non-Taxable",
                    "code": "PPH21_FINAL_NON_TAXABLE",
                }
            ),
            "outside": category_values.create(
                {"name": "PPh 21 Final Outside", "code": "PPH21_FINAL_OUTSIDE"}
            ),
            "net": category_values.create(
                {"name": "PPh 21 Final Net", "code": "PPH21_FINAL_NET"}
            ),
        }
        rule_model = self.env["payroll.salary.rule"].with_company(company)
        income_rule = rule_model.create(
            {
                "name": "PPh 21 Final Taxable Salary",
                "code": "PPH21_FINAL_TAXABLE_PAY",
                "sequence": 10,
                "category_id": categories["taxable"].id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = contract.wage",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        deduction_rule = rule_model.create(
            {
                "name": "PPh 21 Final Permitted Deduction",
                "code": "PPH21_FINAL_DEDUCTION_PAY",
                "sequence": 20,
                "category_id": categories["deduction"].id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = -100000",
                "l10n_id_pph21_classification": "permitted_deduction",
            }
        )
        non_taxable_rule = rule_model.create(
            {
                "name": "PPh 21 Final Non-Taxable Payment",
                "code": "PPH21_FINAL_NON_TAXABLE_PAY",
                "sequence": 30,
                "category_id": categories["non_taxable"].id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 900000",
                "l10n_id_pph21_classification": "non_taxable_income",
            }
        )
        outside_rule = rule_model.create(
            {
                "name": "PPh 21 Final Outside Result",
                "code": "PPH21_FINAL_OUTSIDE_PAY",
                "sequence": 40,
                "category_id": categories["outside"].id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = -250000",
                "l10n_id_pph21_classification": "outside_pph21",
            }
        )
        withholding_rule = self.env.ref(
            "l10n_id_payroll_pph21.salary_rule_pph21_withholding"
        )
        net_rule = rule_model.create(
            {
                "name": "PPh 21 Final Net Pay",
                "code": "PPH21_FINAL_NET_PAY",
                "sequence": 1000,
                "category_id": categories["net"].id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": (
                    "result = categories.PPH21_FINAL_TAXABLE + "
                    "categories.PPH21_FINAL_DEDUCTION "
                    "+ categories.PPH21_FINAL_NON_TAXABLE + "
                    "categories.PPH21_FINAL_OUTSIDE + categories.DED"
                ),
                "l10n_id_pph21_classification": "outside_pph21",
            }
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh 21 Final Reconciliation Test Structure",
                    "rule_ids": [
                        Command.set(
                            [
                                income_rule.id,
                                deduction_rule.id,
                                non_taxable_rule.id,
                                outside_rule.id,
                                withholding_rule.id,
                                net_rule.id,
                            ]
                        )
                    ],
                }
            )
        )
        return {
            "company": company,
            "employee": employee,
            "contract": contract,
            "profile": profile,
            "employer": employer,
            "mapping": mapping,
            "income_rule": income_rule,
            "deduction_rule": deduction_rule,
            "non_taxable_rule": non_taxable_rule,
            "outside_rule": outside_rule,
            "net_rule": net_rule,
            "structure": structure,
        }

    def _make_payslip(self, case, payment_date, wage=None):
        if wage is not None:
            case["contract"].write({"wage": wage})
        period_start = payment_date.replace(day=1)
        if payment_date.month == 12:
            period_end = date(payment_date.year, 12, 31)
        else:
            period_end = (
                date(payment_date.year, payment_date.month + 1, 1).replace(day=1)
                - date.resolution
            )
        return (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["contract"].id,
                    "struct_id": case["structure"].id,
                    "company_id": case["company"].id,
                    "date_from": period_start,
                    "date_to": period_end,
                    "l10n_id_pph21_payment_date": payment_date,
                    "l10n_id_pph21_payment_method": "monthly",
                }
            )
        )

    def _confirm(self, payslip):
        payslip.action_payslip_done()
        return payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph21_result_kind == "withholding"
        )

    def _create_prior_certificate(self, case, **overrides):
        values = {
            "employee_profile_id": case["profile"].id,
            "certificate_type": "bpa2",
            "certificate_number": "BPA2-2026-EMP-002",
            "prior_employer_npwp": "987654321098765",
            "tax_year": 2026,
            "net_income_amount": 60_000_000,
            "pph21_withheld_amount": 400_000,
            "combine_choice": "exclude",
        }
        values.update(overrides)
        return self.env["l10n.id.payroll.pph21.prior.employer.certificate"].create(
            values
        )

    def test_december_final_reconciliation_credits_history_and_refunds_overpayment(
        self,
    ):
        case = self._make_case()
        january = self._make_payslip(case, date(2026, 1, 31))
        january_withholding = self._confirm(january)
        december = self._make_payslip(case, date(2026, 12, 31))

        december_withholding = self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(snapshot.employee_category, "permanent")
        self.assertEqual(snapshot.payment_method, "monthly")
        self.assertEqual(snapshot.employer_id, case["employer"])
        self.assertEqual(snapshot.tax_subject_start_date, date(2026, 1, 1))
        self.assertEqual(snapshot.tax_subject_end_date, date(2026, 12, 31))
        self.assertEqual(snapshot.tax_subject_months, 12)
        self.assertEqual(snapshot.annualization_factor, 1.0)
        self.assertEqual(snapshot.annual_taxable_gross, 20_000_000)
        self.assertEqual(snapshot.annual_permitted_deduction, -200_000)
        self.assertEqual(snapshot.annual_net_income, 19_800_000)
        self.assertEqual(snapshot.taxable_base, 0)
        self.assertEqual(snapshot.tax_amount_before_multiplier, 0)
        self.assertEqual(
            snapshot.prior_withholding_amount,
            january.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(
            snapshot.withholding_amount,
            -january.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(
            snapshot.result_amount,
            january.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(december_withholding.total, 200_000)
        net_line = december.line_ids.filtered(
            lambda line: line.salary_rule_id == case["net_rule"]
        )
        self.assertEqual(net_line.total, 10_750_000)
        self.assertEqual(january_withholding.total, -200_000)

        source_lines = snapshot.source_line_ids
        self.assertEqual(
            sum(
                source_lines.filtered(
                    lambda line: line.classification == "taxable_income"
                ).mapped("amount")
            ),
            10_000_000,
        )
        self.assertEqual(
            sum(
                source_lines.filtered(
                    lambda line: line.classification == "permitted_deduction"
                ).mapped("amount")
            ),
            -100_000,
        )
        self.assertEqual(
            len(
                source_lines.filtered(
                    lambda line: line.salary_rule_id == case["outside_rule"]
                )
            ),
            1,
        )

    def test_final_reconciliation_does_not_credit_withholding_from_a_refunded_payslip(
        self,
    ):
        case = self._make_case(wage=50_000_000)
        january = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(january)
        self.assertGreater(january.l10n_id_pph21_snapshot_ids.withholding_amount, 0)

        january.refund_sheet()
        self.assertEqual(january.refunded_id.state, "done")
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.prior_withholding_amount, 0)
        self.assertEqual(snapshot.annual_taxable_gross, 50_000_000)
        self.assertEqual(snapshot.withholding_amount, 0)

    def test_final_reconciliation_keeps_history_while_refund_is_draft(self):
        case = self._make_case(wage=50_000_000)
        january = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(january)
        january.refund_sheet()
        january.refunded_id.action_payslip_draft()
        self.assertEqual(january.refunded_id.state, "draft")
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(
            snapshot.prior_withholding_amount,
            january.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(snapshot.annual_taxable_gross, 100_000_000)

    def test_final_reconciliation_keeps_history_after_refund_is_canceled(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case(wage=50_000_000)
        january = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(january)
        january.refund_sheet()
        january.refunded_id.action_payslip_cancel()
        self.assertEqual(january.refunded_id.state, "cancel")
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(
            snapshot.prior_withholding_amount,
            january.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(snapshot.annual_taxable_gross, 100_000_000)

    def test_replacement_of_final_payslip_remains_the_final_reconciliation(self):
        case = self._make_case(wage=50_000_000)
        original = self._make_payslip(case, date(2026, 12, 31))
        self._confirm(original)
        original_snapshot = original.l10n_id_pph21_snapshot_ids

        original.refund_sheet()
        action = original.action_l10n_id_pph21_create_replacement()
        replacement = self.env["payroll.payslip"].browse(action["res_id"])
        replacement.write(
            {
                "l10n_id_pph21_payment_date": original.l10n_id_pph21_payment_date,
                "l10n_id_pph21_payment_method": "monthly",
                "l10n_id_pph21_recalculation_re"
                "ason": "Correct final-period payroll inputs."
            }
        )
        self._confirm(replacement)

        self.assertFalse(replacement.refunded_id)
        replacement_snapshot = replacement.l10n_id_pph21_snapshot_ids
        self.assertEqual(
            replacement_snapshot.calculation_method, "final_reconciliation"
        )
        self.assertEqual(
            replacement_snapshot.recalculation_of_snapshot_id, original_snapshot
        )
        with self.assertRaisesRegex(
            UserError, "existing PPh 21 replacement before creating another"
        ):
            original.action_l10n_id_pph21_create_replacement()
        later_final = self._make_payslip(case, date(2026, 12, 31))
        with self.assertRaisesRegex(
            UserError, "A final PPh 21 reconciliation is already confirmed"
        ):
            later_final.action_payslip_done()

    def test_part_year_tax_subject_obligation_annualizes_then_prorates_article17_tax(
        self,
    ):
        case = self._make_case(
            wage=50_000_000,
            tax_subject_start_date=date(2026, 6, 1),
        )
        with Form(case["profile"]) as form:
            form.tax_subject_start_date = date(2026, 6, 1)
            form.tax_subject_end_date = date(2026, 12, 31)
        case["profile"] = form.record
        november = self._make_payslip(case, date(2026, 11, 30))
        self._confirm(november)
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.tax_subject_start_date, date(2026, 6, 1))
        self.assertEqual(snapshot.tax_subject_end_date, date(2026, 12, 31))
        self.assertEqual(snapshot.tax_subject_months, 7)
        self.assertAlmostEqual(snapshot.annualization_factor, 12 / 7)
        self.assertEqual(snapshot.annual_taxable_gross, 100_000_000)
        self.assertEqual(snapshot.annual_permitted_deduction, -200_000)
        self.assertEqual(snapshot.annual_net_income, 99_800_000)
        self.assertEqual(snapshot.taxable_base, 117_085_000)
        self.assertEqual(snapshot.tax_amount_before_multiplier, 6_744_938)
        self.assertEqual(
            snapshot.prior_withholding_amount,
            november.l10n_id_pph21_snapshot_ids.withholding_amount,
        )
        self.assertEqual(
            snapshot.withholding_amount,
            6_744_938 - november.l10n_id_pph21_snapshot_ids.withholding_amount,
        )

    def test_full_year_tax_subject_period_does_not_annualize_midyear_employment_end(
        self,
    ):
        case = self._make_case(wage=50_000_000, contract_date_end=date(2026, 6, 30))
        january = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(january)
        june = self._make_payslip(case, date(2026, 6, 30))

        self._confirm(june)

        snapshot = june.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(snapshot.tax_subject_months, 12)
        self.assertEqual(snapshot.annualization_factor, 1.0)
        self.assertEqual(snapshot.annual_taxable_gross, 100_000_000)
        self.assertEqual(snapshot.annual_permitted_deduction, -200_000)
        self.assertEqual(snapshot.annual_net_income, 99_800_000)
        self.assertEqual(snapshot.taxable_base, 45_800_000)
        self.assertEqual(snapshot.tax_amount_before_multiplier, 2_290_000)

    def test_same_employer_nitku_move_with_continuing_contract_uses_monthly_ter(self):
        case = self._make_case(contract_date_end=date(2026, 6, 30))
        prior = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(prior)

        case["mapping"].write({"date_end": date(2026, 6, 30)})
        case["mapping"].flush_recordset(["date_start", "date_end"])
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": case["employer"].id,
                "company_id": case["company"].id,
                "nitku": "9876543210987654321098",
                "date_start": date(2026, 7, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        continuation = case["employee"].version_ids.create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "date_version": date(2026, 7, 1),
                "contract_date_start": date(2026, 7, 1),
                "wage": 10_000_000,
            }
        )
        case["contract"] = continuation
        july = self._make_payslip(case, date(2026, 7, 31))

        self._confirm(july)

        snapshot = july.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.calculation_method, "monthly_ter")
        self.assertEqual(snapshot.employer_id, case["employer"])
        self.assertEqual(snapshot.nitku, "9876543210987654321098")
        self.assertEqual(snapshot.taxable_gross, 10_000_000)

    def test_final_history_ignores_other_employer_and_other_employee_snapshots(self):
        case = self._make_case()
        case["mapping"].write({"date_start": date(2026, 7, 1)})
        case["mapping"].flush_recordset(["date_start", "date_end"])
        prior_employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 Previous NPWP Employer",
                "npwp": "987654321098765",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": prior_employer.id,
                "company_id": case["company"].id,
                "nitku": "9876543210987654321098",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 6, 30),
            }
        )
        prior_employer_slip = self._make_payslip(
            case, date(2026, 1, 31), wage=10_000_000
        )
        self._confirm(prior_employer_slip)

        other_employee = (
            self.env["hr.employee"]
            .with_company(case["company"])
            .create(
                {
                    "name": "PPh 21 Separate Employee in Same Employer",
                    "company_id": case["company"].id,
                }
            )
        )
        other_contract = other_employee.version_id
        other_contract.write(
            {
                "date_version": date(2026, 1, 1),
                "contract_date_start": date(2026, 1, 1),
                "wage": 50_000_000,
            }
        )
        self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": other_employee.id,
                "tax_year": 2026,
                "employee_category": "permanent",
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "1111111111111111",
            }
        )
        other_case = dict(case, employee=other_employee, contract=other_contract)
        other_employee_slip = self._make_payslip(other_case, date(2026, 7, 31))
        self._confirm(other_employee_slip)

        december = self._make_payslip(case, date(2026, 12, 31), wage=10_000_000)
        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.employer_id, case["employer"])
        self.assertEqual(snapshot.annual_taxable_gross, 10_000_000)
        self.assertEqual(snapshot.annual_permitted_deduction, -100_000)
        self.assertEqual(snapshot.prior_withholding_amount, 0)
        self.assertEqual(snapshot.withholding_amount, 0)

    def test_tax_subject_period_must_stay_within_its_tax_year(self):
        case = self._make_case()

        with self.assertRaises(ValidationError), self.cr.savepoint():
            case["profile"].write({"tax_subject_end_date": date(2027, 1, 1)})

        self.assertEqual(case["profile"].tax_subject_end_date, date(2026, 12, 31))

    def test_included_prior_employer_certificate_changes_final_tax_and_is_snapshotted(
        self,
    ):
        case = self._make_case()
        january = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(january)
        with Form(self.env["l10n.id.payroll.pph21.prior.employer.certificate"]) as form:
            form.employee_profile_id = case["profile"]
            form.certificate_type = "bpa1"
            form.certificate_number = "BPA1-2026-EMP-001"
            form.prior_employer_npwp = "987654321098765"
            form.tax_year = 2026
            form.net_income_amount = 60_000_000
            form.pph21_withheld_amount = 400_000
            form.combine_choice = "include"
        certificate = form.record
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.annual_taxable_gross, 80_000_000)
        self.assertEqual(snapshot.annual_net_income, 79_800_000)
        self.assertEqual(snapshot.taxable_base, 25_800_000)
        self.assertEqual(snapshot.prior_employer_net_income_amount, 60_000_000)
        self.assertEqual(snapshot.prior_employer_withholding_amount, 400_000)
        self.assertEqual(
            snapshot.prior_withholding_amount,
            january.l10n_id_pph21_snapshot_ids.withholding_amount + 400_000,
        )
        self.assertEqual(snapshot.withholding_amount, 690_000)

        certificate_snapshot = snapshot.prior_employer_certificate_ids
        self.assertEqual(len(certificate_snapshot), 1)
        self.assertEqual(certificate_snapshot.source_certificate_id, certificate)
        self.assertEqual(certificate_snapshot.certificate_type, "bpa1")
        self.assertEqual(certificate_snapshot.certificate_number, "BPA1-2026-EMP-001")
        self.assertEqual(certificate_snapshot.prior_employer_npwp, "0987654321098765")
        self.assertEqual(certificate_snapshot.tax_year, 2026)
        self.assertEqual(certificate_snapshot.net_income_amount, 60_000_000)
        self.assertEqual(certificate_snapshot.pph21_withheld_amount, 400_000)
        self.assertEqual(certificate_snapshot.combine_choice, "include")
        self.assertFalse(certificate_snapshot.special_facility_manual_review)

        certificate.write(
            {
                "certificate_number": "BPA1-2026-EDITED",
                "net_income_amount": 1_000_000,
                "pph21_withheld_amount": 1_000,
                "combine_choice": "exclude",
            }
        )
        self.assertEqual(certificate_snapshot.certificate_number, "BPA1-2026-EMP-001")
        self.assertEqual(certificate_snapshot.net_income_amount, 60_000_000)
        self.assertEqual(certificate_snapshot.pph21_withheld_amount, 400_000)
        self.assertEqual(certificate_snapshot.combine_choice, "include")
        self.assertEqual(snapshot.prior_employer_net_income_amount, 60_000_000)

    def test_excluded_prior_employer_certificate_is_snapshotted_without_affecting_final_tax(  # noqa: E501
        self,
    ):
        case = self._make_case()
        self._create_prior_certificate(case, special_facility_manual_review=True)
        december = self._make_payslip(case, date(2026, 12, 31))

        self._confirm(december)

        snapshot = december.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.annual_taxable_gross, 10_000_000)
        self.assertEqual(snapshot.annual_net_income, 9_900_000)
        self.assertEqual(snapshot.prior_employer_net_income_amount, 0)
        self.assertEqual(snapshot.prior_employer_withholding_amount, 0)
        self.assertEqual(snapshot.prior_withholding_amount, 0)
        self.assertEqual(snapshot.withholding_amount, 0)
        certificate_snapshot = snapshot.prior_employer_certificate_ids
        self.assertEqual(certificate_snapshot.combine_choice, "exclude")
        self.assertTrue(certificate_snapshot.special_facility_manual_review)
        self.assertEqual(certificate_snapshot.net_income_amount, 60_000_000)
        self.assertEqual(certificate_snapshot.pph21_withheld_amount, 400_000)

    def test_pending_choice_blocks_final_reconciliation(self):
        case = self._make_case()
        self._create_prior_certificate(case, combine_choice="pending")
        december = self._make_payslip(case, date(2026, 12, 31))

        with self.assertRaises(UserError):
            self._confirm(december)

    def test_certificate_year_npwp_and_domestic_scope_are_validated(self):
        case = self._make_case()

        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._create_prior_certificate(case, tax_year=2025)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._create_prior_certificate(case, prior_employer_npwp="not-an-npwp")

        case["profile"].write({"residency_scope": "non_resident"})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self._create_prior_certificate(case)

    def test_current_employer_certificate_npwp_is_rejected_during_final_reconciliation(
        self,
    ):
        case = self._make_case()
        self._create_prior_certificate(
            case,
            prior_employer_npwp="0123456789012345",
            combine_choice="include",
        )
        december = self._make_payslip(case, date(2026, 12, 31))

        with self.assertRaises(UserError):
            self._confirm(december)

    def test_employer_npwp_identity_is_locked_after_confirmation(self):
        case = self._make_case()
        december = self._make_payslip(case, date(2026, 12, 31))
        self._confirm(december)

        case["employer"].write({"npwp": "0123456789012345"})
        self.assertEqual(case["employer"].npwp, "0123456789012345")

        with self.assertRaises(UserError):
            case["employer"].write({"npwp": "987654321098765"})

    def test_included_special_facility_certificate_requires_manual_review(self):
        case = self._make_case()
        self._create_prior_certificate(
            case,
            combine_choice="include",
            special_facility_manual_review=True,
        )
        december = self._make_payslip(case, date(2026, 12, 31))

        with self.assertRaises(UserError):
            self._confirm(december)
