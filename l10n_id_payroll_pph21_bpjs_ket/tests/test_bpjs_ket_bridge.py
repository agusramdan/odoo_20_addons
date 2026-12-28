from datetime import date
from uuid import uuid4

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon

_PERMANENT_CLASSIFICATIONS = {
    "jht_employee": "permitted_deduction",
    "jht_employer": "non_taxable_income",
    "jkk_employer": "taxable_income",
    "jkm_employer": "taxable_income",
    "jp_employee": "permitted_deduction",
    "jp_employer": "non_taxable_income",
    "jht_employee_adjustment": "permitted_deduction",
    "jht_employer_adjustment": "non_taxable_income",
    "jkk_employer_adjustment": "taxable_income",
    "jkm_employer_adjustment": "taxable_income",
    "jp_employee_adjustment": "permitted_deduction",
    "jp_employer_adjustment": "non_taxable_income",
}

_RESULT_IDENTITIES = {
    "jht_employee": ("jht", "employee"),
    "jht_employer": ("jht", "employer"),
    "jkk_employer": ("jkk", "employer"),
    "jkm_employer": ("jkm", "employer"),
    "jp_employee": ("jp", "employee"),
    "jp_employer": ("jp", "employer"),
    "jht_employee_adjustment": ("jht", "employee"),
    "jht_employer_adjustment": ("jht", "employer"),
    "jkk_employer_adjustment": ("jkk", "employer"),
    "jkm_employer_adjustment": ("jkm", "employer"),
    "jp_employee_adjustment": ("jp", "employee"),
    "jp_employer_adjustment": ("jp", "employer"),
}


@tagged("-at_install", "post_install")
class TestPph21BpjsKetBridge(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_user",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def _make_bpjs_case(self, month_start):
        month_end = month_start + relativedelta(months=1, days=-1)
        company = (
            self.env["res.company"]
            .sudo()
            .create(
                {
                    "name": f"PPh BPJS Ketenagakerjaan Company {uuid4().hex}",
                    "currency_id": self.env.ref("base.IDR").id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write({"contract_date_start": month_start, "wage": 10_000_000})
        self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "PPh BPJS Ketenagakerjaan Fixed Allowance",
                "version_id": version.id,
                "amount_type": "fixed",
                "amount": 1_200_000,
            }
        )
        version.l10n_id_bpjs_ket_wage_reviewed = True
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(company)
        Participation.create(
            [
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "program": program,
                    "status": status,
                    "date_start": month_start,
                    "date_end": month_end,
                }
                for program, status in (
                    ("jht", "applicable"),
                    ("jkk", "applicable"),
                    ("jkm", "applicable"),
                    ("jp", "applicable"),
                    ("jkp", "not_applicable"),
                )
            ]
        )
        self.env["l10n.id.bpjs.ket.risk.class"].with_company(company).create(
            {
                "company_id": company.id,
                "risk_class": "2",
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        standard_rules = [
            self.env.ref(f"l10n_id_payroll_bpjs_ket.salary_rule_{kind}")
            for kind in (
                "jht_employee",
                "jht_employer",
                "jkk_employer",
                "jkm_employer",
                "jp_employee",
                "jp_employer",
            )
        ]
        gross_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Gross",
                    "code": "PPH_KET_GROSS",
                }
            )
        )
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Net",
                    "code": "PPH_KET_NET",
                }
            )
        )
        gross_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Gross",
                    "code": "PPH_KET_GROSS",
                    "category_id": gross_category.id,
                    "sequence": 10,
                    "condition_select": "none",
                    "amount_select": "fix",
                    "amount_fix": 5_600_000,
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Net",
                    "code": "PPH_KET_NET",
                    "category_id": net_category.id,
                    "sequence": 1000,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": (
                        "result = categories.PPH_KET_GROSS + "
                        "categories.BPJS_KET_EMPLOYEE + categories.DED"
                    ),
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh BPJS Ketenagakerjaan Structure",
                    "rule_ids": [
                        Command.set(
                            [
                                *(rule.id for rule in standard_rules),
                                gross_rule.id,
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
                    "company_id": company.id,
                    "date_from": month_start,
                    "date_to": month_end,
                }
            )
        )
        return {
            "company": company,
            "employee": employee,
            "version": version,
            "payslip": payslip,
            "gross_rule": gross_rule,
            "net_rule": net_rule,
        }

    def _make_pph_case(
        self,
        *,
        employee_category="permanent",
        payment_date=date(2026, 3, 5),
        payment_method="monthly",
        reporting_month=None,
    ):
        case = self._make_bpjs_case(payment_date.replace(day=1))
        employee = case["employee"]
        company = case["company"]
        payslip = case["payslip"]
        case["gross_rule"].l10n_id_pph21_classification = "taxable_income"
        profile_values = {
            "employee_id": employee.id,
            "tax_year": payment_date.year,
            "employee_category": employee_category,
            "ptkp_code": "TK/0",
            "ptkp_review_state": "reviewed",
            "residency_scope": "domestic_resident",
            "tax_id_state": "valid",
            "tax_id_type": "nik",
            "tax_id_number": "3174010101900001",
        }
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create(
            profile_values
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 BPJS Ketenagakerjaan Bridge Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(payment_date.year, 1, 1),
                "date_end": date(payment_date.year, 12, 31),
            }
        )
        pph_rule = self.env.ref("l10n_id_payroll_pph21.salary_rule_pph21_withholding")
        payslip.struct_id.write({"rule_ids": [Command.link(pph_rule.id)]})
        payslip.write(
            {
                "l10n_id_pph21_payment_date": payment_date,
                "l10n_id_pph21_payment_method": payment_method,
                "l10n_id_bpjs_ket_reporting_month": reporting_month
                or payment_date.replace(day=1),
            }
        )
        case.update({"profile": profile, "employer": employer, "pph_rule": pph_rule})
        return case

    def _create_nonpermanent_mappings(self, payment_method="monthly"):
        Mapping = self.env["l10n.id.payroll.pph21.bpjs.ket.mapping"]
        mappings = Mapping
        for result_kind, (program, share) in _RESULT_IDENTITIES.items():
            mapping = Mapping.create(
                {
                    "employee_category": "non_permanent",
                    "payment_method": payment_method,
                    "result_kind": result_kind,
                    "program": program,
                    "share": share,
                    "classification": _PERMANENT_CLASSIFICATIONS[result_kind],
                }
            )
            mapping.action_review()
            mappings |= mapping
        return mappings

    def test_bridge_declares_only_independent_bpjs_dependencies(self):
        Module = self.env["ir.module.module"]
        bridge = Module.search(
            [("name", "=", "l10n_id_payroll_pph21_bpjs_ket")], limit=1
        )

        self.assertEqual(bridge.state, "installed")
        self.assertEqual(
            set(bridge.dependencies_id.mapped("name")),
            {"l10n_id_payroll_pph21", "l10n_id_payroll_bpjs_ket"},
        )

    def test_permanent_bpjs_results_are_classified_by_semantic_identity_and_snapshotted(
        self,
    ):
        case = self._make_pph_case(
            payment_date=date(2026, 12, 15),
            reporting_month=date(2027, 1, 1),
        )
        payslip = case["payslip"]
        jht_employee_rule = self.env.ref(
            "l10n_id_payroll_bpjs_ket.salary_rule_jht_employee"
        )
        jht_employee_rule.code = "CUSTOM_CHANGED_JHT_EMPLOYEE"

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(payslip.l10n_id_pph21_tax_period, date(2026, 12, 1))
        self.assertEqual(snapshot.tax_period, date(2026, 12, 1))
        self.assertEqual(snapshot.annual_taxable_gross, 5_694_080)
        self.assertEqual(snapshot.annual_permitted_deduction, -334_863)
        self.assertEqual(snapshot.annual_net_income, 5_359_217)
        result_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in payslip.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
        }
        snapshot_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in snapshot.source_line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        standard_classifications = {
            kind: classification
            for kind, classification in _PERMANENT_CLASSIFICATIONS.items()
            if not kind.endswith("_adjustment")
        }
        self.assertEqual(
            {
                kind: result_lines[kind].l10n_id_pph21_classification
                for kind in standard_classifications
            },
            standard_classifications,
        )
        self.assertEqual(
            snapshot_lines["jht_employee"].rule_code, "CUSTOM_CHANGED_JHT_EMPLOYEE"
        )
        self.assertEqual(
            snapshot_lines["jht_employee"].classification, "permitted_deduction"
        )
        self.assertEqual(snapshot_lines["jht_employee"].amount, -224_000)
        self.assertEqual(
            snapshot_lines["jht_employee"].l10n_id_bpjs_ket_employee_id,
            case["employee"],
        )
        self.assertEqual(snapshot_lines["jht_employee"].l10n_id_bpjs_ket_program, "jht")
        self.assertEqual(
            snapshot_lines["jht_employee"].l10n_id_bpjs_ket_share, "employee"
        )
        self.assertEqual(
            snapshot_lines["jht_employee"].l10n_id_bpjs_ket_company_id, case["company"]
        )
        self.assertEqual(
            snapshot_lines["jht_employee"].l10n_id_bpjs_ket_contribution_month,
            date(2026, 12, 1),
        )
        self.assertEqual(
            snapshot_lines["jht_employee"].l10n_id_bpjs_ket_reporting_month,
            date(2027, 1, 1),
        )
        self.assertEqual(
            snapshot_lines["jht_employer"].classification, "non_taxable_income"
        )
        self.assertEqual(
            snapshot_lines["jp_employer"].classification, "non_taxable_income"
        )
        self.assertEqual(
            snapshot_lines["jkk_employer"].classification, "taxable_income"
        )
        self.assertEqual(
            snapshot_lines["jkm_employer"].classification, "taxable_income"
        )

    def test_nonpermanent_results_require_reviewed_category_and_method_mappings(self):
        case = self._make_pph_case(employee_category="non_permanent")
        payslip = case["payslip"]

        with (
            self.assertRaisesRegex(
                UserError, "review the BPJS Ketenagakerjaan tax mapping"
            ),
            self.cr.savepoint(),
        ):
            payslip.action_payslip_done()

        self._create_nonpermanent_mappings()
        payslip.action_payslip_done()

        snapshot_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in payslip.l10n_id_pph21_snapshot_ids.source_line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        self.assertEqual(
            snapshot_lines["jht_employee"].classification, "permitted_deduction"
        )
        self.assertEqual(
            snapshot_lines["jkk_employer"].classification, "taxable_income"
        )

    def test_adjustment_and_refund_reversal_keep_tax_and_bpjs_period_provenance(self):
        case = self._make_pph_case(
            payment_date=date(2026, 4, 5),
            reporting_month=date(2026, 5, 1),
        )
        payslip = case["payslip"]
        adjustment_rules = [
            self.env.ref(
                "l10n_id_payroll_bpjs_ket.salary_rule_jht_employee_adjustment"
            ),
            self.env.ref(
                "l10n_id_payroll_bpjs_ket.salary_rule_jkk_employer_adjustment"
            ),
        ]
        payslip.struct_id.write(
            {"rule_ids": [Command.link(rule.id) for rule in adjustment_rules]}
        )
        adjustments = (
            self.env["l10n.id.bpjs.ket.contribution.adjustment"]
            .with_company(case["company"])
            .create(
                [
                    {
                        "payslip_id": payslip.id,
                        "program": "jht",
                        "share": "employee",
                        "amount": 10_000,
                        "contribution_month": date(2026, 3, 1),
                        "reason": "Correct the prior employee JHT contribution.",
                    },
                    {
                        "payslip_id": payslip.id,
                        "program": "jkk",
                        "share": "employer",
                        "amount": -3_000,
                        "contribution_month": date(2026, 3, 1),
                        "reason": "Credit the prior employer JKK overcharge.",
                    },
                ]
            )
        )

        payslip.action_payslip_done()

        pph_snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(pph_snapshot.tax_period, date(2026, 4, 1))
        source_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in pph_snapshot.source_line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        adjustment_line = source_lines["jht_employee_adjustment"]
        self.assertEqual(adjustment_line.classification, "permitted_deduction")
        self.assertEqual(adjustment_line.amount, -10_000)
        self.assertEqual(
            adjustment_line.l10n_id_bpjs_ket_contribution_month, date(2026, 4, 1)
        )
        self.assertEqual(
            adjustment_line.l10n_id_bpjs_ket_reporting_month, date(2026, 5, 1)
        )
        self.assertEqual(
            adjustment_line.l10n_id_bpjs_ket_adjustment_ids, adjustments[:1]
        )
        self.assertEqual(
            adjustment_line.l10n_id_bpjs_ket_adjustment_ids.contribution_month,
            date(2026, 3, 1),
        )
        self.assertEqual(
            source_lines["jkk_employer_adjustment"].classification, "taxable_income"
        )
        self.assertEqual(source_lines["jkk_employer_adjustment"].amount, -3_000)

        payslip.contract_id.write({"wage": 12_000_000})
        self.assertFalse(payslip.contract_id.l10n_id_bpjs_ket_wage_reviewed)

        payslip.refund_sheet()
        refund = payslip.refunded_id
        self.assertEqual(refund.l10n_id_pph21_reversal_snapshot_id, pph_snapshot)
        self.assertEqual(refund.l10n_id_pph21_tax_period, pph_snapshot.tax_period)
        refund_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in refund.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
        }
        reversed_line = refund_lines["jht_employee_adjustment"]
        self.assertEqual(
            reversed_line.total,
            payslip.line_ids.filtered(
                lambda line: (
                    line.l10n_id_bpjs_ket_result_kind == "jht_employee_adjustment"
                )
            ).total,
        )
        self.assertEqual(
            reversed_line.l10n_id_pph21_classification, "permitted_deduction"
        )
        self.assertEqual(reversed_line.l10n_id_bpjs_ket_program, "jht")
        self.assertEqual(reversed_line.l10n_id_bpjs_ket_share, "employee")
        self.assertEqual(reversed_line.l10n_id_bpjs_ket_company_id, case["company"])
        self.assertEqual(
            reversed_line.l10n_id_bpjs_ket_contribution_month, date(2026, 4, 1)
        )
        self.assertEqual(
            reversed_line.l10n_id_bpjs_ket_adjustment_ids.mapped("reversal_of_id"),
            adjustments[:1],
        )
        self.assertEqual(
            refund.l10n_id_pph21_snapshot_ids,
            self.env["l10n.id.payroll.pph21.calculation.snapshot"],
        )
        self.assertEqual(
            source_lines["jkk_employer"].amount,
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
            ).total,
        )

    def test_both_optional_bpjs_bridges_keep_their_source_results(self):
        if (
            "l10n_id_bpjs_kes_result_kind"
            not in self.env["payroll.salary.rule"]._fields
        ):
            self.skipTest(
                "BPJS Kesehatan is not installed in this isolated bridge test database."
            )
        case = self._make_pph_case(
            payment_date=date(2026, 12, 15),
            reporting_month=date(2027, 1, 1),
        )
        payslip = case["payslip"]
        month_start = payslip.date_from
        month_end = payslip.date_to
        case["version"].l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.bpjs.kes.participation"].with_company(case["company"]).create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "status": "applicable",
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        self.env["l10n.id.bpjs.kes.floor.policy"].with_company(case["company"]).create(
            {
                "company_id": case["company"].id,
                "floor_type": "micro_small",
                "micro_small_floor_amount": 5_000_000,
                "micro_small_floor_confirmed": True,
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        kes_rules = [
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"),
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"),
        ]
        payslip.struct_id.write(
            {"rule_ids": [Command.link(rule.id) for rule in kes_rules]}
        )

        payslip.action_payslip_done()

        source_lines = payslip.l10n_id_pph21_snapshot_ids.source_line_ids
        ket_jkk = source_lines.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
        )
        kes_employer = source_lines.filtered(
            lambda line: line.bpjs_result_kind == "standard_employer"
        )
        self.assertEqual(ket_jkk.classification, "taxable_income")
        self.assertEqual(ket_jkk.l10n_id_bpjs_ket_program, "jkk")
        self.assertEqual(kes_employer.classification, "taxable_income")
        self.assertEqual(kes_employer.amount, 448_000)
        self.assertEqual(
            payslip.l10n_id_pph21_snapshot_ids.annual_taxable_gross, 6_142_080
        )
