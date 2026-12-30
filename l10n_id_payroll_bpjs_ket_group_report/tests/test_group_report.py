from datetime import date
from uuid import uuid4

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestBpjsKetGroupReport(BaseCommon):
    _test_user_groups = (
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _company(self, label):
        return self.env["res.company"].sudo().create(
            {
                "name": f"{label} {uuid4().hex}",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )

    def _verified_employer(self):
        employer = self.env["l10n.id.statutory.employer"].sudo().create(
            {
                "name": f"Verified Ketenagakerjaan Employer {uuid4().hex}",
                "legal_reference": "Reviewed legal employer register",
                "verification_evidence": "Reviewed legal employer register",
            }
        )
        employer.action_verify()
        return employer

    def _verified_scope(
        self, employer, companies, npp, division, branch_references=None
    ):
        Mapping = self.env["l10n.id.statutory.employer.company"].sudo()
        mappings = Mapping
        branch_references = branch_references or [
            f"Ketenagakerjaan branch {index}"
            for index, _company in enumerate(companies, start=1)
        ]
        for index, company in enumerate(companies, start=1):
            mapping = Mapping.create(
                {
                    "employer_id": employer.id,
                    "company_id": company.id,
                    "branch_reference": branch_references[index - 1],
                    "verification_evidence": f"Reviewed branch record {index}",
                }
            )
            mapping.action_verify()
            mappings |= mapping
        scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_ket",
                "name": f"NPP {npp} division {division}",
                "bpjs_ketenagakerjaan_npp": npp,
                "bpjs_ketenagakerjaan_division": division,
                "company_mapping_ids": [Command.set(mappings.ids)],
                "verification_evidence": "Reviewed BPJS Ketenagakerjaan account",
            }
        )
        scope.action_verify()
        return scope

    def _assigned_reporter(self, scope, company):
        user = new_test_user(
            self.env,
            login=f"ket_reporter_{uuid4().hex}",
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
                "evidence": "Approved BPJS Ketenagakerjaan report assignment",
            }
        )
        return user

    def _finalized_payslip(
        self, company, label, month_start, *, confirm=True, adjustments=()
    ):
        month_end = month_start + relativedelta(months=1, days=-1)
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": f"{label} Employee", "company_id": company.id}
        )
        version = employee.version_id
        version.write({"contract_date_start": month_start, "wage": 10_000_000})
        version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed = True
        version.l10n_id_bpjs_ket_wage_reviewed = True
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(
            company
        )
        for program, status in (
            ("jht", "applicable"),
            ("jkk", "applicable"),
            ("jkm", "applicable"),
            ("jp", "applicable"),
            ("jkp", "not_applicable"),
        ):
            with Form(Participation) as form:
                form.employee_id = employee
                form.program = program
                form.status = status
                form.date_start = month_start
                form.date_end = month_end
        self.env["l10n.id.bpjs.ket.risk.class"].with_company(company).create(
            {
                "company_id": company.id,
                "risk_class": "2",
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        rule_names = (
            "jht_employee",
            "jht_employer",
            "jkk_employer",
            "jkm_employer",
            "jp_employee",
            "jp_employer",
        )
        rules = [
            self.env.ref(f"l10n_id_payroll_bpjs_ket.salary_rule_{name}")
            for name in rule_names
        ]
        rules.extend(
            self.env.ref(
                "l10n_id_payroll_bpjs_ket.salary_rule_"
                f"{item['program']}_{item['share']}_adjustment"
            )
            for item in adjustments
        )
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": f"{label} Ketenagakerjaan Structure",
                "rule_ids": [Command.set([rule.id for rule in rules])],
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "date_from": month_start,
                "date_to": month_end,
            }
        )
        if adjustments:
            self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
                company
            ).create(
                [{**item, "payslip_id": payslip.id} for item in adjustments]
            )
        payslip.compute_sheet()
        if confirm:
            payslip.action_payslip_done()
        return employee, payslip

    def test_report_groups_only_the_assigned_exact_npp_division_scope(self):
        month = date(2026, 12, 1)
        head_office = self._company("Ketenagakerjaan group head office")
        branch = self._company("Ketenagakerjaan group branch")
        other_division = self._company("Ketenagakerjaan other division")
        other_employer = self._company("Separate Ketenagakerjaan employer")
        employer = self._verified_employer()
        scope = self._verified_scope(employer, [head_office, branch], "000702", "01")
        self._verified_scope(employer, [other_division], "000702", "02")
        outsider_employer = self._verified_employer()
        self._verified_scope(outsider_employer, [other_employer], "000702", "01")
        head_employee, head_slip = self._finalized_payslip(
            head_office, "Ketenagakerjaan head", month
        )
        branch_employee, branch_slip = self._finalized_payslip(
            branch, "Ketenagakerjaan branch", month
        )
        _, other_division_slip = self._finalized_payslip(
            other_division, "Ketenagakerjaan other division", month
        )
        _, outsider_slip = self._finalized_payslip(
            other_employer, "Separate Ketenagakerjaan employer", month
        )
        reporter = self._assigned_reporter(scope, head_office)
        self.env.invalidate_all()
        Report = self.env["l10n.id.bpjs.ket.group.report"].with_user(reporter)
        with Form(Report) as form:
            form.scope_id = scope
            form.reporting_month = month
        report = form.save()
        source_results = {
            slip.id: {
                line.id: line.total
                for line in slip.line_ids.filtered(
                    lambda line: line.l10n_id_bpjs_ket_result_kind
                )
            }
            for slip in (head_slip, branch_slip)
        }

        report.action_generate()

        rows = report.report_line_ids
        self.assertEqual(len(rows), 12)
        self.assertFalse(report.is_partial_scope, report.partial_reason)
        self.assertEqual(report.bpjs_ketenagakerjaan_npp, "000702")
        self.assertEqual(report.bpjs_ketenagakerjaan_division, "01")
        self.assertEqual(
            {row.source_company_id for row in rows}, {head_office.id, branch.id}
        )
        self.assertEqual(
            {row.branch_reference for row in rows},
            {"Ketenagakerjaan branch 1", "Ketenagakerjaan branch 2"},
        )
        self.assertEqual(
            {row.source_employee_id for row in rows},
            {head_employee.id, branch_employee.id},
        )
        self.assertEqual({row.contribution_month for row in rows}, {month})
        self.assertEqual(
            {row.source_payslip_id for row in rows}, {head_slip.id, branch_slip.id}
        )
        self.assertEqual(
            {row.bpjs_ketenagakerjaan_npp for row in rows}, {"000702"}
        )
        self.assertEqual(
            {row.bpjs_ketenagakerjaan_division for row in rows}, {"01"}
        )
        self.assertNotIn(
            other_division_slip.id, {row.source_payslip_id for row in rows}
        )
        self.assertNotIn(outsider_slip.id, {row.source_payslip_id for row in rows})
        self.assertEqual(
            {row.source_result_kind for row in rows},
            {
                "jht_employee",
                "jht_employer",
                "jkk_employer",
                "jkm_employer",
                "jp_employee",
                "jp_employer",
            },
        )
        self.assertEqual(head_slip.state, "done")
        self.assertEqual(branch_slip.state, "done")
        self.assertEqual(
            {
                slip.id: {
                    line.id: line.total
                    for line in slip.line_ids.filtered(
                        lambda line: line.l10n_id_bpjs_ket_result_kind
                    )
                }
                for slip in (head_slip, branch_slip)
            },
            source_results,
        )
        self.assertFalse(reporter.has_group("payroll.group_payroll_user"))
        self.assertEqual(reporter.company_ids, head_office)
        with self.assertRaises(AccessError):
            rows[:1].with_user(reporter).write({"amount": 1})
        with self.assertRaises(AccessError):
            self.env["payroll.payslip"].with_user(reporter).search(
                [("id", "=", branch_slip.id)]
            )
        payroll_user = new_test_user(
            self.env,
            login=f"ket_report_company_user_{uuid4().hex}",
            groups="base.group_user,payroll.group_payroll_user",
            company_id=head_office.id,
            company_ids=[Command.set([head_office.id])],
        )
        self.env.invalidate_all()
        self.assertFalse(
            self.env["payroll.payslip"].with_user(payroll_user).search(
                [("id", "=", branch_slip.id)]
            )
        )
        with self.assertRaises(AccessError):
            self.env["l10n.id.bpjs.ket.group.report"].with_user(payroll_user).create(
                {"scope_id": scope.id, "reporting_month": month}
            )

    def test_incomplete_source_companies_and_missing_branch_are_partial(self):
        month = date(2026, 12, 1)
        complete_company = self._company("Ketenagakerjaan complete source")
        incomplete_company = self._company("Ketenagakerjaan unfinished source")
        employer = self._verified_employer()
        scope = self._verified_scope(
            employer,
            [complete_company, incomplete_company],
            "000703",
            "01",
            branch_references=["", "Ketenagakerjaan branch 2"],
        )
        self._finalized_payslip(complete_company, "Ketenagakerjaan complete", month)
        _employee, draft_slip = self._finalized_payslip(
            incomplete_company,
            "Ketenagakerjaan unfinished",
            month,
            confirm=False,
        )
        reporter = self._assigned_reporter(scope, complete_company)
        self.env.invalidate_all()
        Report = self.env["l10n.id.bpjs.ket.group.report"].with_user(reporter)
        with Form(Report) as form:
            form.scope_id = scope
            form.reporting_month = month
        report = form.save()

        report.action_generate()

        self.assertTrue(report.is_partial_scope)
        self.assertIn("branch reference is missing", report.partial_reason)
        self.assertIn("not finalized", report.partial_reason)
        self.assertIn("No finalized BPJS Ketenagakerjaan result", report.partial_reason)
        self.assertEqual(len(report.report_line_ids), 6)
        self.assertEqual(draft_slip.state, "verify")

    def test_adjustments_keep_the_original_contribution_month_and_source(self):
        reporting_month = date(2026, 12, 1)
        contribution_month = date(2026, 11, 1)
        company = self._company("Ketenagakerjaan adjustment source")
        employer = self._verified_employer()
        scope = self._verified_scope(employer, [company], "000704", "03")
        employee, payslip = self._finalized_payslip(
            company,
            "Ketenagakerjaan adjustment",
            reporting_month,
            adjustments=(
                {
                    "program": "jht",
                    "share": "employee",
                    "amount": 12_000,
                    "contribution_month": contribution_month,
                    "reason": "Correct November employee contribution.",
                },
                {
                    "program": "jkk",
                    "share": "employer",
                    "amount": -4_000,
                    "contribution_month": contribution_month,
                    "reason": "Reverse the prior employer overcharge.",
                },
            ),
        )
        reporter = self._assigned_reporter(scope, company)
        self.env.invalidate_all()
        Report = self.env["l10n.id.bpjs.ket.group.report"].with_user(reporter)
        with Form(Report) as form:
            form.scope_id = scope
            form.reporting_month = reporting_month
        report = form.save()

        report.action_generate()

        adjustment_rows = report.report_line_ids.filtered(
            lambda row: row.source_record_kind == "adjustment"
        )
        self.assertEqual(len(adjustment_rows), 2)
        self.assertEqual(
            {row.source_record_id for row in adjustment_rows},
            set(payslip.l10n_id_bpjs_ket_contribution_adjustment_ids.ids),
        )
        self.assertEqual(
            {row.source_employee_id for row in adjustment_rows}, {employee.id}
        )
        self.assertEqual(
            {row.source_payslip_id for row in adjustment_rows}, {payslip.id}
        )
        self.assertEqual(
            {row.contribution_month for row in adjustment_rows}, {contribution_month}
        )
        self.assertEqual(
            {row.source_result_kind for row in adjustment_rows},
            {"jht_employee_adjustment", "jkk_employer_adjustment"},
        )
        self.assertEqual(
            {row.amount for row in adjustment_rows}, {12_000, -4_000}
        )
        self.assertEqual(
            {row.source_record_reference for row in adjustment_rows},
            {
                "Correct November employee contribution.",
                "Reverse the prior employer overcharge.",
            },
        )

    def test_only_an_assigned_statutory_user_can_generate_the_report(self):
        month = date(2026, 12, 1)
        company = self._company("Ketenagakerjaan assigned user scope")
        employer = self._verified_employer()
        scope = self._verified_scope(employer, [company], "000705", "01")
        unassigned = new_test_user(
            self.env,
            login=f"ket_unassigned_{uuid4().hex}",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.ket.group.report"].sudo().create(
            {"scope_id": scope.id, "reporting_month": month}
        ).with_user(unassigned)

        with self.assertRaises(AccessError):
            report.action_generate()

    def test_unassigned_reporter_cannot_read_related_scope_details(self):
        month = date(2026, 12, 1)
        company = self._company("Ketenagakerjaan unassigned detail scope")
        employer = self._verified_employer()
        scope = self._verified_scope(employer, [company], "000706", "02")
        unassigned = new_test_user(
            self.env,
            login=f"ket_detail_unassigned_{uuid4().hex}",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        report = self.env["l10n.id.bpjs.ket.group.report"].sudo().create({
            "scope_id": scope.id,
            "reporting_month": month,
        }).with_user(unassigned)
        self.env.invalidate_all()

        with self.assertRaises(AccessError):
            report.read([
                "bpjs_ketenagakerjaan_npp",
                "bpjs_ketenagakerjaan_division",
            ])
