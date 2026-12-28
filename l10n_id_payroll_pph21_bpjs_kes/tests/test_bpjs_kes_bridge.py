from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21BpjsKesBridge(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def _make_case(self, employee_category="permanent", payment_method="monthly"):
        idr = self.env.ref("base.IDR")
        idr.active = True
        company = self.env["res.company"].create(
            {
                "name": "PPh BPJS Kesehatan Bridge Company",
                "currency_id": idr.id,
            }
        )
        location = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Kesehatan Bridge Workplace",
                    "company_id": company.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Kesehatan Bridge Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "wage": 10_000_000,
                "work_location_id": location.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True

        with Form(
            self.env["l10n.id.bpjs.kes.participation"].with_company(company)
        ) as form:
            form.employee_id = employee
            form.company_id = company
            form.status = "applicable"
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        with Form(
            self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company)
        ) as form:
            form.company_id = company
            form.floor_type = "regional"
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)
        with Form(
            self.env["l10n.id.bpjs.kes.additional.family"].with_company(company)
        ) as form:
            form.employee_id = employee
            form.company_id = company
            form.additional_family_count = 1
            form.written_authorization_on_file = True
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)

        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": employee.id,
                "tax_year": 2027,
                "employee_category": employee_category,
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "0000000000000000",
            }
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh BPJS Kesehatan Bridge Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2027, 1, 1),
                "date_end": date(2027, 12, 31),
            }
        )

        income_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Bridge Taxable Income",
                    "code": "PPH_BPJS_BRIDGE_INCOME",
                }
            )
        )
        income_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Bridge Monthly Income",
                    "code": "PPH_BPJS_BRIDGE_MONTHLY_INCOME",
                    "sequence": 10,
                    "category_id": income_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = 10000000",
                    "l10n_id_pph21_classification": "taxable_income",
                }
            )
        )
        bpjs_rules = self.env["payroll.salary.rule"].browse(
            [
                self.env.ref(
                    "l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"
                ).id,
                self.env.ref(
                    "l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"
                ).id,
                self.env.ref(
                    "l10n_id_payroll_bpjs_kes.salary_rule_additional_family_employee"
                ).id,
            ]
        )
        withholding_rule = self.env.ref(
            "l10n_id_payroll_pph21.salary_rule_pph21_withholding"
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Kesehatan Bridge Structure",
                    "rule_ids": [
                        Command.set(
                            [income_rule.id, withholding_rule.id, *bpjs_rules.ids]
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
                    "l10n_id_pph21_payment_date": date(2027, 1, 15),
                    "l10n_id_pph21_payment_method": payment_method,
                    "l10n_id_pph21_workdays": 1,
                    "l10n_id_bpjs_kes_reporting_month": date(2027, 1, 1),
                }
            )
        )
        return {
            "company": company,
            "employee": employee,
            "profile": profile,
            "income_rule": income_rule,
            "bpjs_rules": bpjs_rules,
            "structure": structure,
            "payslip": payslip,
        }

    def test_permanent_employee_tax_uses_bpjs_semantic_kinds_and_preserves_periods(
        self,
    ):
        case = self._make_case()
        employer_rule = self.env.ref(
            "l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"
        )
        employer_rule.code = "CUSTOM_HEALTH_COST"
        employee_adjustment_rule = self.env.ref(
            "l10n_id_payroll_bpjs_kes.salary_rule_adjustment_employee"
        )
        employer_adjustment_rule = self.env.ref(
            "l10n_id_payroll_bpjs_kes.salary_rule_adjustment_employer"
        )
        case["structure"].write(
            {
                "rule_ids": [
                    Command.link(employee_adjustment_rule.id),
                    Command.link(employer_adjustment_rule.id),
                ],
            }
        )
        self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
            [
                {
                    "payslip_id": case["payslip"].id,
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Correct the November employee contribution.",
                },
                {
                    "payslip_id": case["payslip"].id,
                    "share": "employer",
                    "amount": -5_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the November employer overcharge.",
                },
            ]
        )
        case["payslip"].action_payslip_done()

        payslip = case["payslip"]
        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(payslip.l10n_id_pph21_tax_period, date(2027, 1, 1))
        self.assertEqual(snapshot.tax_period, date(2027, 1, 1))
        self.assertEqual(snapshot.taxable_gross, 10_395_000)
        employer_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "standard_employer"
        )
        employee_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "standard_employee"
        )
        family_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "additional_family_employee"
        )
        self.assertEqual(len(employer_source), 1)
        self.assertEqual(employer_source.rule_code, "CUSTOM_HEALTH_COST")
        self.assertEqual(employer_source.classification, "taxable_income")
        self.assertEqual(employer_source.amount, 400_000)
        self.assertEqual(employer_source.source_employee_id, case["employee"])
        self.assertEqual(employer_source.source_company_id, case["company"])
        self.assertEqual(employer_source.bpjs_contribution_month, date(2026, 12, 1))
        self.assertEqual(employer_source.bpjs_reporting_month, date(2027, 1, 1))
        self.assertEqual(employee_source.classification, "outside_pph21")
        self.assertEqual(employee_source.amount, -100_000)
        self.assertEqual(family_source.classification, "outside_pph21")
        self.assertEqual(family_source.amount, -100_000)
        employer_adjustment_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "adjustment_employer"
        )
        employee_adjustment_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "adjustment_employee"
        )
        self.assertEqual(employer_adjustment_source.amount, -5_000)
        self.assertEqual(employer_adjustment_source.classification, "taxable_income")
        self.assertEqual(
            employer_adjustment_source.bpjs_adjustment_details,
            [
                {
                    "share": "employer",
                    "amount": -5_000,
                    "contribution_month": "2026-11-01",
                    "reason": "Credit the November employer overcharge.",
                    "reversal_of_id": False,
                }
            ],
        )
        self.assertEqual(employee_adjustment_source.amount, -10_000)
        self.assertEqual(employee_adjustment_source.classification, "outside_pph21")

    def test_nonpermanent_bpjs_treatment_requires_an_exact_category_and_method_mapping(
        self,
    ):
        case = self._make_case(
            employee_category="non_permanent", payment_method="daily"
        )
        payslip = case["payslip"]
        with (
            self.assertRaisesRegex(UserError, "BPJS Kesehatan PPh treatment mapping"),
            self.cr.savepoint(),
        ):
            payslip.action_payslip_done()

        mapping = self.env["l10n.id.payroll.pph21.bpjs.kes.classification"]
        for result_kind, classification in (
            ("standard_employee", "outside_pph21"),
            ("standard_employer", "taxable_income"),
            ("additional_family_employee", "outside_pph21"),
        ):
            mapping.create(
                {
                    "employee_category": "non_permanent",
                    "payment_method": "daily",
                    "bpjs_result_kind": result_kind,
                    "classification": classification,
                }
            )

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(snapshot.employee_category, "non_permanent")
        self.assertEqual(snapshot.payment_method, "daily")
        self.assertEqual(snapshot.taxable_gross, 10_400_000)

    def test_reversal_keeps_signed_bpjs_results_and_does_not_relabel_bpjs_period_as_tax_period(  # noqa: E501
        self,
    ):
        case = self._make_case()
        adjustment_rule = self.env.ref(
            "l10n_id_payroll_bpjs_kes.salary_rule_adjustment_employer"
        )
        case["structure"].write({"rule_ids": [Command.link(adjustment_rule.id)]})
        original_adjustment = self.env[
            "l10n.id.bpjs.kes.contribution.adjustment"
        ].create(
            {
                "payslip_id": case["payslip"].id,
                "share": "employer",
                "amount": 5_000,
                "contribution_month": date(2026, 11, 1),
                "reason": "Record the prior employer contribution correction.",
            }
        )
        case["payslip"].action_payslip_done()
        original = case["payslip"]
        pph_snapshot = original.l10n_id_pph21_snapshot_ids
        employer_source = pph_snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "standard_employer"
        )
        original_employer_amount = employer_source.amount

        original.contract_id.write({"wage": 12_000_000})
        self.assertFalse(original.contract_id.l10n_id_bpjs_kes_wage_reviewed)

        original.refund_sheet()

        reversal = original.refunded_id
        self.assertTrue(reversal.credit_note)
        self.assertEqual(reversal.l10n_id_pph21_reversal_snapshot_id, pph_snapshot)
        self.assertEqual(reversal.l10n_id_pph21_tax_period, date(2027, 1, 1))
        for result_kind in (
            "standard_employee",
            "standard_employer",
            "additional_family_employee",
            "adjustment_employer",
        ):
            original_line = original.line_ids.filtered(
                lambda line, result_kind=result_kind: (
                    line.l10n_id_bpjs_kes_result_kind == result_kind
                )
            )
            reversal_line = reversal.line_ids.filtered(
                lambda line, result_kind=result_kind: (
                    line.l10n_id_bpjs_kes_result_kind == result_kind
                )
            )
            self.assertEqual(reversal_line.l10n_id_bpjs_kes_company_id, case["company"])
            self.assertEqual(
                reversal_line.l10n_id_bpjs_kes_contribution_month, date(2026, 12, 1)
            )
            self.assertEqual(reversal_line.total, original_line.total)
            self.assertEqual(
                reversal_line.l10n_id_pph21_classification,
                original_line.l10n_id_pph21_classification,
            )
        self.assertEqual(employer_source.amount, original_employer_amount)
        self.assertFalse(reversal.l10n_id_pph21_snapshot_ids)
        reversal_adjustment = reversal.l10n_id_bpjs_kes_adjustment_ids.filtered(
            lambda adjustment: adjustment.reversal_of_id == original_adjustment
        )
        self.assertEqual(reversal_adjustment.contribution_month, date(2026, 11, 1))
        self.assertEqual(reversal_adjustment.amount, original_adjustment.amount)

    def test_bridge_installation_does_not_install_bpjs_ketenagakerjaan(self):
        bridge = self.env["ir.module.module"].search(
            [
                ("name", "=", "l10n_id_payroll_pph21_bpjs_kes"),
            ],
            limit=1,
        )
        self.assertTrue(bridge)
        self.assertEqual(
            set(bridge.dependencies_id.mapped("name")),
            {"l10n_id_payroll_pph21", "l10n_id_payroll_bpjs_kes"},
        )
        module = self.env["ir.module.module"].search(
            [
                ("name", "=", "l10n_id_payroll_bpjs_ket"),
            ],
            limit=1,
        )
        self.assertTrue(module)
        self.assertNotEqual(module.state, "installed")
