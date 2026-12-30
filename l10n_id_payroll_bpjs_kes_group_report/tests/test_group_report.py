from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestBpjsKesGroupReport(BaseCommon):
    _test_user_groups = (
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _company(self, name, currency=None):
        currency = currency or self.env.ref("base.IDR")
        currency.sudo().write({"active": True})
        return self.env["res.company"].create(
            {"name": name, "currency_id": currency.id}
        )

    def _verified_scope(self, companies, account="JKN-14-001", branch_references=None):
        Employer = self.env["l10n.id.statutory.employer"].sudo()
        Mapping = self.env["l10n.id.statutory.employer.company"].sudo()
        Scope = self.env["l10n.id.statutory.employer.scope"].sudo()
        employer = Employer.create(
            {
                "name": "Verified JKN Employer",
                "legal_reference": "Employer register 14",
                "verification_evidence": "Employer register 14",
            }
        )
        employer.action_verify()
        mappings = Mapping
        branch_references = branch_references or [
            f"BPJS branch {index}" for index, _company in enumerate(companies, start=1)
        ]
        for index, (company, branch_reference) in enumerate(
            zip(companies, branch_references), start=1
        ):
            mapping = Mapping.create(
                {
                    "employer_id": employer.id,
                    "company_id": company.id,
                    "branch_reference": branch_reference,
                    "verification_evidence": f"Employment agreement {index}",
                }
            )
            mapping.action_verify()
            mappings |= mapping
        scope = Scope.create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "Confirmed JKN account",
                "bpjs_kesehatan_account": account,
                "company_mapping_ids": [Command.set(mappings.ids)],
                "verification_evidence": "Written e-Dabu confirmation",
            }
        )
        scope.action_verify()
        return scope

    def _assigned_reporter(self, scope, company=None, login="jkn_reporter_14"):
        company = company or self.env.company
        user = new_test_user(
            self.env,
            login=login,
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env["l10n.id.statutory.employer.assignment"].sudo().create(
            {
                "scope_id": scope.id,
                "user_id": user.id,
                "evidence": "Controller assignment for BPJS account 14",
            }
        )
        return user

    def _confirmed_payslip(
        self, company, name, *, family_count=0, adjustments=(), confirm=True
    ):
        period_start = date(2026, 12, 1)
        period_end = period_start + relativedelta(months=1, days=-1)
        location = self.env["hr.work.location"].with_company(company).create(
            {"name": f"{name} Workplace", "company_id": company.id}
        )
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": f"{name} Employee", "company_id": company.id}
        )
        employee.version_id.write(
            {
                "contract_date_start": period_start,
                "wage": 8_000_000,
                "work_location_id": location.id,
            }
        )
        employee.version_id.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        self.env["l10n.id.bpjs.kes.participation"].with_company(company).create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "status": "applicable",
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        if family_count:
            self.env["l10n.id.bpjs.kes.additional.family"].with_company(
                company
            ).create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "additional_family_count": family_count,
                    "written_authorization_on_file": True,
                    "date_start": period_start,
                    "date_end": period_end,
                }
            )
        self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company).create(
            {
                "company_id": company.id,
                "floor_type": "regional",
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        adjustment_rules = {
            "employee": "salary_rule_adjustment_employee",
            "employer": "salary_rule_adjustment_employer",
            "additional_family_employee": (
                "salary_rule_adjustment_additional_family_employee"
            ),
        }
        rules = [
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"),
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"),
        ]
        if family_count:
            rules.append(
                self.env.ref(
                    "l10n_id_payroll_bpjs_kes.salary_rule_additional_family_employee"
                )
            )
        rules.extend(
            self.env.ref(f"l10n_id_payroll_bpjs_kes.{adjustment_rules[item['share']]}")
            for item in adjustments
        )
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": f"{name} Structure",
                "rule_ids": [Command.set([rule.id for rule in rules])],
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": employee.version_id.id,
                "struct_id": structure.id,
                "date_from": period_start,
                "date_to": period_end,
            }
        )
        if adjustments:
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
                [{**item, "payslip_id": payslip.id} for item in adjustments]
            )
        payslip.compute_sheet()
        if confirm:
            payslip.action_payslip_done()
        return employee, payslip

    def test_assigned_statutory_role_opens_partial_report_without_payroll_access(self):
        scope = self._verified_scope([self.env.company])
        user = self._assigned_reporter(scope)
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(user).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        action = report.action_generate()

        self.assertEqual(action["res_model"], "l10n.id.bpjs.kes.group.report")
        self.assertEqual(action["res_id"], report.id)
        self.assertTrue(report.is_partial_scope)
        self.assertIn("No finalized BPJS Kesehatan result", report.partial_reason)
        self.assertFalse(user.has_group("payroll.group_payroll_user"))
        self.assertEqual(user.company_ids.ids, [self.env.company.id])

    def test_report_reads_verified_account_companies_and_preserves_components(self):
        head_office = self._company("JKN Group Head Office")
        branch = self._company("JKN Group Branch")
        unrelated = self._company("Separate JKN Employer")
        scope = self._verified_scope([head_office, branch], account="JKN-14-SHARED")
        unrelated_scope = self._verified_scope([unrelated], account="JKN-14-OTHER")
        head_employee, head_slip = self._confirmed_payslip(
            head_office,
            "JKN Group Head",
            family_count=1,
            adjustments=(
                {
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "November employee correction",
                },
                {
                    "share": "employer",
                    "amount": -5_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "November employer credit",
                },
            ),
        )
        branch_employee, branch_slip = self._confirmed_payslip(
            branch, "JKN Group Branch"
        )
        _, outsider_slip = self._confirmed_payslip(unrelated, "Separate JKN")
        reporter = self._assigned_reporter(
            scope, company=head_office, login="jkn_group_reporter_14"
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(reporter).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        report.action_generate()

        rows = report.report_line_ids
        self.assertEqual(len(rows), 7)
        self.assertFalse(report.is_partial_scope, report.partial_reason)
        self.assertEqual(
            {row.source_company_id for row in rows}, {head_office.id, branch.id}
        )
        self.assertEqual(
            {row.source_company_name for row in rows},
            {head_office.name, branch.name},
        )
        self.assertEqual(
            {row.branch_reference for row in rows}, {"BPJS branch 1", "BPJS branch 2"}
        )
        self.assertEqual(
            {row.employee_name for row in rows},
            {head_employee.name, branch_employee.name},
        )
        self.assertEqual({row.reporting_month for row in rows}, {date(2026, 12, 1)})
        self.assertEqual(
            {row.source_payslip_id for row in rows}, {head_slip.id, branch_slip.id}
        )
        self.assertNotIn(outsider_slip.id, {row.source_payslip_id for row in rows})
        self.assertEqual(
            {row.share for row in rows}, {"employee", "employer", "additional_family"}
        )
        self.assertEqual(report.employee_total, 170_000)
        self.assertEqual(report.employer_total, 635_000)
        self.assertEqual(report.additional_family_total, 80_000)
        self.assertEqual(report.net_total, 885_000)
        with self.assertRaises(AccessError):
            rows[0].with_user(reporter).write({"amount": 1})
        self.assertEqual(reporter.company_ids.ids, [head_office.id])
        self.assertFalse(reporter.has_group("payroll.group_payroll_user"))
        with self.assertRaises(AccessError):
            self.env["payroll.payslip"].with_user(reporter).search(
                [("id", "=", branch_slip.id)]
            )
        ordinary_payroll_user = new_test_user(
            self.env,
            login="jkn_company_payroll_user_14",
            groups="base.group_user,payroll.group_payroll_user",
            company_id=head_office.id,
            company_ids=[Command.set([head_office.id])],
        )
        self.env.invalidate_all()
        self.assertFalse(
            self.env["payroll.payslip"].with_user(ordinary_payroll_user).search(
                [("id", "=", branch_slip.id)]
            )
        )
        self.assertEqual(unrelated_scope.bpjs_kesehatan_account, "JKN-14-OTHER")

    def test_unassigned_user_and_ordinary_payroll_user_cannot_run_group_report(self):
        scope = self._verified_scope([self.env.company])
        unassigned = new_test_user(
            self.env,
            login="jkn_unassigned_14",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        self.env.invalidate_all()
        unassigned_report = (
            self.env["l10n.id.bpjs.kes.group.report"]
            .with_user(unassigned)
            .create({"scope_id": scope.id, "reporting_month": date(2026, 12, 1)})
        )
        with self.assertRaises(AccessError):
            unassigned_report.action_generate()

        self.env.invalidate_all()
        payroll_user = new_test_user(
            self.env,
            login="jkn_regular_payroll_14",
            groups="base.group_user,payroll.group_payroll_user",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            self.env["l10n.id.bpjs.kes.group.report"].with_user(payroll_user).create(
                {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
            )

    def test_draft_bpjs_result_marks_a_mapped_source_partial(self):
        complete_company = self._company("Complete JKN Source")
        company = self._company("Incomplete JKN Source")
        scope = self._verified_scope([complete_company, company])
        self._confirmed_payslip(complete_company, "Complete JKN")
        _, draft_slip = self._confirmed_payslip(
            company, "Incomplete JKN", confirm=False
        )
        reporter = self._assigned_reporter(
            scope, company=complete_company, login="jkn_partial_reporter_14"
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(reporter).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        report.action_generate()

        self.assertTrue(report.is_partial_scope)
        self.assertIn("not finalized", report.partial_reason)
        self.assertIn("No finalized BPJS Kesehatan result", report.partial_reason)
        self.assertEqual(len(report.report_line_ids), 2)
        self.assertEqual(report.employee_total, 80_000)
        self.assertEqual(report.employer_total, 320_000)
        self.assertEqual(draft_slip.state, "verify")

    def test_missing_branch_reference_is_visible_as_partial(self):
        company = self._company("JKN Branch Without Agency Reference")
        scope = self._verified_scope([company], branch_references=[""])
        self._confirmed_payslip(company, "JKN Missing Branch Reference")
        reporter = self._assigned_reporter(
            scope, company=company, login="jkn_missing_branch_reporter_14"
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(reporter).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        report.action_generate()

        self.assertTrue(report.is_partial_scope)
        self.assertIn("branch reference is missing", report.partial_reason)
        self.assertTrue(report.report_line_ids)
        self.assertFalse(report.report_line_ids[0].branch_reference)

    def test_mixed_source_currencies_withhold_combined_totals(self):
        idr_company = self._company("JKN IDR Source")
        usd_company = self._company(
            "JKN Non-IDR Source", currency=self.env.ref("base.USD")
        )
        scope = self._verified_scope([idr_company, usd_company])
        self._confirmed_payslip(idr_company, "JKN IDR")
        reporter = self._assigned_reporter(
            scope, company=idr_company, login="jkn_mixed_currency_reporter_14"
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(reporter).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        report.action_generate()

        self.assertTrue(report.is_partial_scope)
        self.assertFalse(report.show_totals)
        self.assertIn("different currencies", report.partial_reason)
        self.assertEqual(len(report.report_line_ids), 2)

    def test_reversal_and_adjustment_reversal_keep_source_and_original_period(self):
        company = self._company("JKN Reversal Source")
        scope = self._verified_scope([company])
        employee, original = self._confirmed_payslip(
            company,
            "JKN Reversal",
            adjustments=(
                {
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "November employee correction",
                },
            ),
        )
        original.refund_sheet()
        refund = original.refunded_id
        reporter = self._assigned_reporter(
            scope, company=company, login="jkn_reversal_reporter_14"
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.kes.group.report"].with_user(reporter).create(
            {"scope_id": scope.id, "reporting_month": date(2026, 12, 1)}
        )

        report.action_generate()

        rows = report.report_line_ids
        reversal_rows = rows.filtered(lambda row: row.transaction_kind == "reversal")
        adjustment_reversals = rows.filtered(
            lambda row: row.transaction_kind == "adjustment_reversal"
        )
        self.assertEqual(len(reversal_rows), 2)
        self.assertEqual(len(adjustment_reversals), 1)
        self.assertEqual(
            {row.source_payslip_id for row in rows}, {original.id, refund.id}
        )
        self.assertEqual({row.employee_name for row in rows}, {employee.name})
        self.assertTrue(
            all(
                row.contribution_month == date(2026, 12, 1)
                for row in reversal_rows
            )
        )
        self.assertEqual(adjustment_reversals.contribution_month, date(2026, 11, 1))
        self.assertEqual(adjustment_reversals.amount, -10_000)
        self.assertEqual(adjustment_reversals.reverses_reference, original.number)
