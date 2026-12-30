from datetime import date, timedelta
from uuid import uuid4

from odoo import Command
from odoo.exceptions import AccessError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestThrGroupReport(BaseCommon):
    _test_user_groups = (
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _company(self, name):
        return self.env["res.company"].sudo().create(
            {
                "name": f"{name} {uuid4().hex}",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )

    def _verified_scope(self, companies, name="Verified THR employer"):
        Employer = self.env["l10n.id.statutory.employer"].sudo()
        Mapping = self.env["l10n.id.statutory.employer.company"].sudo()
        Scope = self.env["l10n.id.statutory.employer.scope"].sudo()
        employer = Employer.create(
            {
                "name": f"{name} {uuid4().hex}",
                "legal_reference": "Reviewed legal employer register",
                "verification_evidence": "Reviewed legal employer register",
            }
        )
        employer.action_verify()
        mappings = Mapping
        for index, company in enumerate(companies, start=1):
            mapping = Mapping.create(
                {
                    "employer_id": employer.id,
                    "company_id": company.id,
                    "branch_reference": f"Reviewed THR branch {index}",
                    "verification_evidence": f"Reviewed employment record {index}",
                }
            )
            mapping.action_verify()
            mappings |= mapping
        scope = Scope.create(
            {
                "employer_id": employer.id,
                "program": "thr",
                "name": f"THR employer relationship {name}",
                "thr_employer_reference": "Reviewed employment relationship register",
                "thr_continuity_evidence": (
                    "HR reviewed employer relationship and continuous-service records."
                ),
                "company_mapping_ids": [Command.set(mappings.ids)],
                "verification_evidence": "Reviewed THR employer and branch records",
            }
        )
        scope.action_verify()
        return employer, scope

    def _assigned_reporter(self, scope, company):
        user = new_test_user(
            self.env,
            login=f"thr_reporter_{uuid4().hex}",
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
                "evidence": "Approved THR statutory report assignment",
            }
        )
        return user

    def _finalized_payslip(self, company, name, event_date, transfer=None):
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": f"{name} Employee", "company_id": company.id}
        )
        contract = employee.version_id
        contract.write(
            {
                "contract_date_start": (
                    transfer["current_contract_start_date"]
                    if transfer
                    else date(2025, 1, 1)
                ),
                "contract_date_end": False,
                "fixed_term": False,
                "wage": 10_000_000,
            }
        )

        with Form(
            self.env["l10n.id.payroll.thr.event"].with_company(company)
        ) as event_form:
            event_form.name = "Religious Holiday"
            event_form.holiday_year = event_date.year
            event_form.event_date = event_date
            event_form.payment_deadline = event_date - timedelta(days=7)
            event_form.review_evidence = (
                "HR verified the applicable holiday occurrence."
            )
            event = event_form.save()
        event.action_review()

        policy = self.env[
            "l10n.id.payroll.thr.employer.policy"
        ].with_company(company).create(
            {
                "name": f"{name} statutory THR policy",
                "company_id": company.id,
                "source_type": "statutory_only",
                "effective_from": date(event_date.year, 1, 1),
                "monthly_thr_amount": 0,
            }
        )
        policy.action_review()

        with Form(
            self.env["l10n.id.payroll.thr.wage.review"].with_company(company)
        ) as wage_form:
            wage_form.employee_id = employee
            wage_form.contract_id = contract
            wage_form.wage_basis_method = "monthly_without_allowances"
            wage_review = wage_form.save()
        wage_review.action_review()

        with Form(
            self.env["l10n.id.payroll.thr.assignment"].with_company(company)
        ) as assignment_form:
            assignment_form.event_id = event
            assignment_form.employee_id = employee
            assignment_form.assignment_evidence = "HR verified this worker assignment."
            if transfer:
                assignment_form.continued_service_transfer = True
                assignment_form.transfer_prior_employer = transfer["prior_employer"]
                assignment_form.transfer_prior_service_start_date = transfer[
                    "service_start_date"
                ]
                assignment_form.transfer_prior_service_end_date = transfer[
                    "service_end_date"
                ]
                assignment_form.transfer_continuity_evidence = transfer[
                    "continuity_evidence"
                ]
                assignment_form.transfer_prior_thr_paid = False
            assignment = assignment_form.save()
        assignment.action_review()

        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": f"{name} THR structure",
                "code": f"THR_{uuid4().hex[:10]}",
                "company_id": company.id,
                "rule_ids": [
                    Command.set(
                        [self.env.ref("l10n_id_payroll_thr.salary_rule_thr").id]
                    )
                ],
            }
        )
        contract.write({"payroll_struct_id": structure.id})
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": structure.id,
                "date_from": date(event_date.year, event_date.month, 1),
                "date_to": event_date,
                "l10n_id_thr_event_id": event.id,
                "l10n_id_thr_assignment_id": assignment.id,
                "l10n_id_thr_wage_review_id": wage_review.id,
            }
        )
        payslip.compute_sheet()
        payslip.action_payslip_done()
        return employee, event, payslip, payslip.l10n_id_thr_snapshot_ids

    def test_report_keeps_each_verified_company_occurrence_and_snapshot(self):
        head_office = self._company("THR head office")
        branch = self._company("THR branch")
        outside_employer_company = self._company("Separate THR employer")
        shared_vat = "123456789012000"
        head_office.partner_id.sudo().vat = shared_vat
        outside_employer_company.partner_id.sudo().vat = shared_vat
        employer, scope = self._verified_scope([head_office, branch])
        _other_employer, _other_scope = self._verified_scope(
            [outside_employer_company], "Separate THR employer"
        )
        head_employee, head_event, head_slip, head_snapshot = self._finalized_payslip(
            head_office, "Head office", date(2026, 12, 25)
        )
        branch_employee, branch_event, branch_slip, branch_snapshot = (
            self._finalized_payslip(
                branch,
                "Branch",
                date(2026, 12, 25),
                transfer={
                    "current_contract_start_date": date(2026, 11, 1),
                    "prior_employer": employer.legal_reference,
                    "service_start_date": date(2025, 1, 1),
                    "service_end_date": date(2026, 10, 31),
                    "continuity_evidence": (
                        "Reviewed transfer and uninterrupted service record."
                    ),
                },
            )
        )
        _other_employee, _other_event, outside_slip, _outside_snapshot = (
            self._finalized_payslip(
                outside_employer_company, "Outside employer", date(2026, 12, 25)
            )
        )
        reporter = self._assigned_reporter(scope, head_office)
        self.env.invalidate_all()
        Report = self.env["l10n.id.thr.group.report"].with_user(reporter)
        with Form(Report) as report_form:
            report_form.scope_id = scope
            report_form.holiday_year = 2026
        report = report_form.save()
        source_states = {
            head_slip.id: head_slip.state,
            branch_slip.id: branch_slip.state,
        }

        report.action_generate()

        rows = report.report_line_ids
        self.assertEqual(len(rows), 2)
        self.assertFalse(report.is_partial_scope, report.partial_reason)
        self.assertEqual(report.thr_employer_reference, scope.thr_employer_reference)
        self.assertEqual(
            {row.source_company_id for row in rows}, {head_office.id, branch.id}
        )
        self.assertEqual(
            {row.source_employee_id for row in rows},
            {head_employee.id, branch_employee.id},
        )
        self.assertEqual(
            {row.source_event_id for row in rows}, {head_event.id, branch_event.id}
        )
        self.assertEqual(
            {row.source_payslip_id for row in rows}, {head_slip.id, branch_slip.id}
        )
        self.assertEqual(
            {row.source_snapshot_id for row in rows},
            {head_snapshot.id, branch_snapshot.id},
        )
        self.assertEqual(
            {row.branch_reference for row in rows},
            {"Reviewed THR branch 1", "Reviewed THR branch 2"},
        )
        transfer_row = rows.filtered("continued_service_transfer")
        self.assertEqual(len(transfer_row), 1)
        self.assertEqual(transfer_row.source_employee_id, branch_employee.id)
        self.assertEqual(transfer_row.service_start_date, date(2025, 1, 1))
        self.assertEqual(
            transfer_row.transfer_continuity_evidence,
            "Reviewed transfer and uninterrupted service record.",
        )
        self.assertNotIn(outside_slip.id, rows.mapped("source_payslip_id"))
        self.assertEqual(report.total_amount, sum(row.amount for row in rows))
        self.assertEqual(
            {head_slip.id: head_slip.state, branch_slip.id: branch_slip.state},
            source_states,
        )
        self.assertFalse(reporter.has_group("payroll.group_payroll_user"))
        with self.assertRaises(AccessError):
            self.env["payroll.payslip"].with_user(reporter).search(
                [("id", "=", branch_slip.id)]
            )
        with self.assertRaises(AccessError):
            rows[:1].with_user(reporter).write({"amount": 1})

        unassigned = new_test_user(
            self.env,
            login=f"thr_unassigned_{uuid4().hex}",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=head_office.id,
            company_ids=[Command.set([head_office.id])],
        )
        self.env.invalidate_all()
        self.assertFalse(
            self.env["l10n.id.thr.group.report"]
            .with_user(unassigned)
            .search([("id", "=", report.id)])
        )
        self.assertFalse(
            self.env["l10n.id.thr.group.report.line"]
            .with_user(unassigned)
            .search([("wizard_id", "=", report.id)])
        )

    def test_missing_finalized_source_company_marks_report_partial(self):
        head_office = self._company("THR complete source")
        branch = self._company("THR incomplete source")
        _employer, scope = self._verified_scope([head_office, branch])
        self._finalized_payslip(head_office, "THR complete", date(2026, 12, 25))
        reporter = self._assigned_reporter(scope, head_office)
        self.env.invalidate_all()
        Report = self.env["l10n.id.thr.group.report"].with_user(reporter)
        with Form(Report) as report_form:
            report_form.scope_id = scope
            report_form.holiday_year = 2026
        report = report_form.save()

        report.action_generate()

        self.assertTrue(report.is_partial_scope)
        self.assertIn("No finalized THR result was found", report.partial_reason)
        self.assertIn(branch.name, report.partial_reason)
        self.assertEqual(len(report.report_line_ids), 1)
