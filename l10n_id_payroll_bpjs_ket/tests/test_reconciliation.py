from datetime import date
from uuid import uuid4

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from .test_standard_contribution import TestStandardContribution


class TestReconciliation(TestStandardContribution):
    def _report(self, company, reporting_month, user=None):
        if not user:
            user = new_test_user(
                self.env,
                login=f"bpjs_ket_reconciliation_manager_{uuid4().hex}",
                groups="payroll.group_payroll_manager",
                company_id=company.id,
                company_ids=[Command.set([company.id])],
            )
            self.env.invalidate_all()
        context = {"allowed_company_ids": [company.id]}
        wizard_model = (
            self.env["l10n.id.bpjs.ket.reconciliation.wizard"]
            .with_context(**context)
            .with_company(company)
        )
        report_model = (
            self.env["report.l10n_id_payroll_bpjs_ket.bpjs_ket_reconciliation"]
            .with_context(**context)
            .with_company(company)
        )
        report_action = self.env.ref(
            "l10n_id_payroll_bpjs_ket.l10n_id_bpjs_ket_reconciliation_report_action"
        )
        wizard_model = wizard_model.with_user(user)
        report_model = report_model.with_user(user)
        report_action = report_action.with_user(user)
        with Form(wizard_model) as form:
            form.company_id = company
            form.reporting_month = reporting_month
        wizard = form.save()
        self.assertEqual(wizard.action_print()["type"], "ir.actions.report")
        values = report_model._get_report_values(wizard.ids)
        html, _ = (
            self.env["ir.actions.report"]
            .with_context(**context)
            .with_user(user)
            .with_company(company)
            ._render_qweb_html(report_action.report_name, wizard.ids)
        )
        return wizard, values, html.decode()

    def _add_adjustment_rules(self, payslip, kinds):
        rules = [
            self.env.ref(f"l10n_id_payroll_bpjs_ket.salary_rule_{kind}")
            for kind in kinds
        ]
        payslip.struct_id.write({"rule_ids": [Command.link(rule.id) for rule in rules]})

    def test_report_separates_program_shares_and_shows_jkp_status_without_amount(self):
        case = self._make_case(fixed_allowance=0)
        self._activate_jkp(case)
        case["payslip"].action_payslip_done()
        self.assertEqual(
            case["payslip"].l10n_id_bpjs_ket_reporting_month, date(2026, 3, 1)
        )
        non_bpjs_structure = (
            self.env["payroll.structure"]
            .with_company(case["company"])
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Reconciliation Non-BPJS Structure",
                    "rule_ids": [
                        Command.set([case["gross_rule"].id, case["net_rule"].id])
                    ],
                }
            )
        )
        non_bpjs_payslip = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": non_bpjs_structure.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )
        non_bpjs_payslip.action_payslip_done()

        _, values, html = self._report(case["company"], date(2026, 3, 1))

        self.assertEqual(
            values["totals_by_program_share"],
            {
                ("jht", "employee"): 200_000,
                ("jht", "employer"): 370_000,
                ("jkk", "employer"): 40_000,
                ("jkm", "employer"): 20_000,
                ("jp", "employee"): 100_000,
                ("jp", "employer"): 200_000,
            },
        )
        self.assertEqual(len(values["rows"]), 6)
        self.assertEqual(values["jkp_rows"][0]["status"], "Applicable")
        self.assertIn("JKP eligibility", html)
        self.assertIn("Applicable", html)
        self.assertNotIn("JKP payable", html)
        self.assertNotIn(
            "jkp", {program for program, _share in values["totals_by_program_share"]}
        )

    def test_report_includes_adjustment_and_refund_in_reporting_month_with_original_months(  # noqa: E501
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        self._add_adjustment_rules(
            payslip, ["jht_employee_adjustment", "jkk_employer_adjustment"]
        )
        self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
            case["company"]
        ).create(
            [
                {
                    "payslip_id": payslip.id,
                    "program": "jht",
                    "share": "employee",
                    "amount": 12_000,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "Correct the previous employee contribution.",
                },
                {
                    "payslip_id": payslip.id,
                    "program": "jkk",
                    "share": "employer",
                    "amount": -4_000,
                    "contribution_month": date(2026, 2, 1),
                    "reason": "Reverse the prior employer overcharge.",
                },
            ]
        )
        payslip.action_payslip_done()
        payslip.refund_sheet()
        refund = payslip.refunded_id
        refund.write({"l10n_id_bpjs_ket_reporting_month": date(2026, 4, 1)})

        _, values, _ = self._report(case["company"], date(2026, 4, 1))

        reversal_rows = [
            row for row in values["rows"] if row["transaction"] == "Reversal"
        ]
        adjustment_rows = [
            row for row in values["rows"] if row["transaction"] == "Adjustment reversal"
        ]
        self.assertEqual(len(reversal_rows), 6)
        self.assertEqual(len(adjustment_rows), 2)
        self.assertTrue(
            all(row["contribution_month"] == date(2026, 3, 1) for row in reversal_rows)
        )
        self.assertEqual(
            {row["contribution_month"] for row in adjustment_rows},
            {date(2026, 2, 1)},
        )
        self.assertEqual(
            values["totals_by_program_share"][("jht", "employee")], -212_000
        )
        self.assertEqual(
            values["totals_by_program_share"][("jkk", "employer")], -50_000
        )

    def test_report_excludes_draft_and_canceled_payslips(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case(fixed_allowance=0)
        case["payslip"].action_payslip_done()
        case["payslip"].action_payslip_cancel()
        draft = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["payslip"].struct_id.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )

        _, values, _ = self._report(case["company"], date(2026, 3, 1))

        self.assertEqual(draft.state, "draft")
        self.assertFalse(values["rows"])
        self.assertFalse(values["jkp_rows"])

    def test_reporting_month_defaults_tracks_period_and_requires_month_start(self):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        payslip.write(
            {
                "date_from": date(2026, 4, 1),
                "date_to": date(2026, 4, 30),
            }
        )
        self.assertEqual(payslip.l10n_id_bpjs_ket_reporting_month, date(2026, 4, 1))

        payslip.write(
            {
                "date_from": date(2026, 5, 1),
                "date_to": date(2026, 5, 31),
                "l10n_id_bpjs_ket_reporting_month": date(2026, 6, 1),
            }
        )
        self.assertEqual(payslip.l10n_id_bpjs_ket_reporting_month, date(2026, 6, 1))
        with self.assertRaisesRegex(
            ValidationError, "first day of the BPJS reporting month"
        ):
            payslip.write({"l10n_id_bpjs_ket_reporting_month": date(2026, 6, 2)})

        with self.assertRaisesRegex(
            ValidationError, "first day of the BPJS reporting month"
        ):
            self.env["l10n.id.bpjs.ket.reconciliation.wizard"].with_company(
                case["company"]
            ).create(
                {
                    "company_id": case["company"].id,
                    "reporting_month": date(2026, 6, 2),
                }
            )

    def test_report_scope_label_matches_record_rules_and_company_is_restricted(self):
        case = self._make_case(fixed_allowance=0)
        case["payslip"].action_payslip_done()
        payroll_user = new_test_user(
            self.env,
            login=f"bpjs_ket_reconciliation_{uuid4().hex}",
            groups="payroll.group_payroll_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()

        _, values, html = self._report(
            case["company"], date(2026, 3, 1), user=payroll_user
        )

        self.assertEqual(len(values["rows"]), 6)
        self.assertFalse(values["is_partial_scope"])
        self.assertNotIn("Partial employee scope", html)

        self.env["ir.access"].sudo().create(
            {
                "name": f"Hide BPJS report payslip {uuid4().hex}",
                "model_id": self.env["ir.model"]._get("payroll.payslip").id,
                "operation": "r",
                "domain": f"[('id', '!=', {case['payslip'].id})]",
            }
        )
        self.env.invalidate_all()
        _, values, html = self._report(
            case["company"], date(2026, 3, 1), user=payroll_user
        )

        self.assertTrue(values["is_partial_scope"])
        self.assertIn("Partial employee scope", html)
        self.assertFalse(values["rows"])
        other_company = (
            self.env["res.company"]
            .sudo()
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Restricted Report Company",
                    "currency_id": self.env.ref("base.IDR").id,
                }
            )
        )
        wizard_model = (
            self.env["l10n.id.bpjs.ket.reconciliation.wizard"]
            .with_user(payroll_user)
            .with_context(allowed_company_ids=[case["company"].id])
        )
        with self.assertRaises(AccessError):
            wizard_model.create(
                {
                    "company_id": other_company.id,
                    "reporting_month": date(2026, 3, 1),
                }
            )
