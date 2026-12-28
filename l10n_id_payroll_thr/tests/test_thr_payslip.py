from datetime import date, timedelta

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestThrPayslip(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def setUp(self):
        super().setUp()
        self.company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        self.company.sudo().currency_id = idr

        self.employee = self.env["hr.employee"].create(
            {"name": "THR Monthly Employee", "company_id": self.company.id}
        )
        self.contract = self.employee.version_id
        self.contract.write(
            {
                "contract_date_start": date(2025, 1, 1),
                "contract_date_end": False,
                "fixed_term": False,
                "wage": 12_000_000,
            }
        )
        self.event = self._make_event("THR Test Holiday", date(2026, 12, 25))

        with Form(
            self.env["l10n.id.payroll.thr.wage.review"].with_company(self.company)
        ) as review_form:
            review_form.employee_id = self.employee
            review_form.contract_id = self.contract
            review_form.monthly_wage = 12_000_000
            review = review_form.save()
        review.action_review()
        self.wage_review = review
        self.assignment = self._make_assignment(self.employee, self.event)

        self.structure = (
            self.env["payroll.structure"].with_company(self.company).create(
                {
                    "name": "THR Test Structure",
                    "code": "THR_TEST",
                    "company_id": self.company.id,
                    "rule_ids": [
                        Command.set(
                            [self.env.ref("l10n_id_payroll_thr.salary_rule_thr").id]
                        )
                    ],
                }
            )
        )
        self.contract.write({"payroll_struct_id": self.structure.id})

    def _make_event(self, name, event_date, company=None, reviewed=True, user=None):
        company = company or self.company
        event_model = self.env["l10n.id.payroll.thr.event"].with_company(company)
        if user:
            event_model = event_model.with_user(user)
        with Form(event_model) as event_form:
            event_form.name = name
            event_form.holiday_year = event_date.year
            event_form.event_date = event_date
            event_form.payment_deadline = event_date - timedelta(days=7)
            event_form.review_evidence = "HR verified the applicable holiday calendar."
            event = event_form.save()
        if reviewed:
            event.action_review()
        return event

    def _make_assignment(
        self,
        employee,
        event,
        company=None,
        reviewed=True,
        alternate_date=None,
        agreement_evidence=None,
        user=None,
    ):
        company = company or event.company_id
        assignment_model = self.env["l10n.id.payroll.thr.assignment"]
        if user:
            assignment_model = assignment_model.with_user(user)
        assignment_model = assignment_model.with_company(company)
        with Form(assignment_model) as assignment_form:
            assignment_form.event_id = event
            assignment_form.employee_id = employee
            assignment_form.assignment_evidence = "HR verified this assignment."
            if alternate_date:
                assignment_form.alternate_date = alternate_date
            if agreement_evidence:
                assignment_form.agreement_evidence = agreement_evidence
            assignment = assignment_form.save()
        if reviewed:
            assignment.action_review()
        return assignment

    def _set_contract_dates(
        self, start_date, end_date=False, fixed_term=False, departure_date=False
    ):
        contract_values = {
            "date_version": start_date or date(2025, 1, 1),
            "contract_date_start": start_date,
            "contract_date_end": end_date,
            "fixed_term": fixed_term,
            "departure_id": False,
        }
        self.contract.write(contract_values)
        if departure_date:
            departure = self.env["hr.employee.departure"].create(
                {
                    "employee_id": self.employee.id,
                    "departure_reason_id": self.env.ref("hr.departure_resigned").id,
                    "dismissal_date": departure_date,
                }
            )
            self.contract.write({"departure_id": departure.id})

    def _make_payslip(self, event=None, assignment=None):
        event = event or self.event
        if assignment is None:
            assignment = self.assignment
        return self.env["payroll.payslip"].with_company(self.company).create(
            {
                "name": "THR December 2026",
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "struct_id": self.structure.id,
                "company_id": self.company.id,
                "date_from": date(2026, 12, 1),
                "date_to": date(2026, 12, 31),
                "l10n_id_thr_event_id": event.id,
                "l10n_id_thr_assignment_id": assignment.id if assignment else False,
                "l10n_id_thr_wage_review_id": self.wage_review.id,
            }
        )

    def test_confirmation_creates_one_thr_payslip_and_frozen_snapshot(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        self.assertEqual(payslip.state, "done")
        self.assertEqual(len(thr_line), 1)
        self.assertEqual(thr_line.total, 12_000_000)
        self.assertEqual(payslip.company_id.currency_id.name, "IDR")

        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot.event_id, self.event)
        self.assertEqual(snapshot.event_name, self.event.name)
        self.assertEqual(snapshot.holiday_year, self.event.holiday_year)
        self.assertEqual(snapshot.event_date, self.event.event_date)
        self.assertEqual(snapshot.payment_deadline, self.event.payment_deadline)
        self.assertEqual(snapshot.event_revision, self.event.revision)
        self.assertEqual(snapshot.event_review_evidence, self.event.review_evidence)
        self.assertEqual(snapshot.event_reviewed_by_id, self.env.user)
        self.assertEqual(snapshot.assignment_id, self.assignment)
        self.assertEqual(
            snapshot.assignment_review_evidence, self.assignment.assignment_evidence
        )
        self.assertEqual(snapshot.assignment_reviewed_by_id, self.env.user)
        self.assertEqual(
            snapshot.assignment_reviewed_event_revision, self.event.revision
        )
        self.assertEqual(snapshot.employee_id, self.employee)
        self.assertEqual(snapshot.contract_id, self.contract)
        self.assertEqual(snapshot.company_id, self.company)
        self.assertEqual(snapshot.wage_review_id, self.wage_review)
        self.assertEqual(snapshot.monthly_wage, 12_000_000)
        self.assertGreaterEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 12_000_000)
        self.assertEqual(snapshot.formula_version, "thr-service-month-v2")
        self.assertEqual(snapshot.contract_type, "pkwtt")
        self.assertEqual(snapshot.service_start_date, date(2025, 1, 1))
        self.assertEqual(snapshot.service_end_date, self.event.event_date)
        self.assertFalse(snapshot.termination_date)

        with self.assertRaises(UserError):
            snapshot.write({"result_amount": 1})

    def test_event_deadline_defaults_to_seven_days_before_occurrence(self):
        event_date = date(2027, 3, 31)
        with Form(
            self.env["l10n.id.payroll.thr.event"].with_company(self.company)
        ) as event_form:
            event_form.name = "THR Deadline Test Holiday"
            event_form.event_date = event_date
            event = event_form.save()

        self.assertEqual(event.payment_deadline, date(2027, 3, 24))

    def test_event_deadline_cannot_be_later_than_seven_days_before_occurrence(self):
        event_date = date(2027, 3, 31)
        with self.assertRaisesRegex(
            ValidationError, "at least seven days before the holiday"
        ):
            self.env["l10n.id.payroll.thr.event"].create(
                {
                    "name": "THR Invalid Deadline Holiday",
                    "event_date": event_date,
                    "payment_deadline": event_date - timedelta(days=6),
                    "company_id": self.company.id,
                }
            )

    def test_full_payment_date_sets_on_time_status(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        self.assertEqual(payslip.l10n_id_thr_payment_deadline, date(2026, 12, 18))
        self.assertEqual(payslip.l10n_id_thr_payment_status, "unpaid")
        payslip.write({"l10n_id_thr_paid_date": date(2026, 12, 18)})

        self.assertEqual(payslip.l10n_id_thr_payment_status, "paid_on_time")

    def test_full_payment_date_sets_late_status_for_its_event(self):
        event = self._make_event("THR Late Payment Holiday", date(2026, 12, 26))
        assignment = self._make_assignment(self.employee, event)
        payslip = self._make_payslip(event=event, assignment=assignment)
        payslip.action_payslip_done()

        self.assertEqual(payslip.l10n_id_thr_payment_deadline, date(2026, 12, 19))
        payslip.write({"l10n_id_thr_paid_date": date(2026, 12, 20)})

        self.assertEqual(payslip.l10n_id_thr_payment_status, "paid_late")

    def test_missing_full_payment_date_stays_unpaid(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        self.assertFalse(payslip.l10n_id_thr_paid_date)
        self.assertEqual(payslip.l10n_id_thr_payment_status, "unpaid")

    def test_full_payment_date_requires_a_confirmed_thr_payslip(self):
        payslip = self._make_payslip()

        with self.assertRaisesRegex(UserError, "confirmed THR payslip"):
            payslip.write({"l10n_id_thr_paid_date": date(2026, 12, 18)})

    def test_full_payment_can_only_be_recorded_once(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()
        paid_date = date(2026, 12, 18)
        payslip.write({"l10n_id_thr_paid_date": paid_date})

        with self.assertRaisesRegex(UserError, "full THR payment is already recorded"):
            payslip.write({"l10n_id_thr_paid_date": date(2026, 12, 19)})
        with self.assertRaisesRegex(UserError, "full THR payment is already recorded"):
            payslip.write({"l10n_id_thr_paid_date": False})
        with self.assertRaisesRegex(UserError, "cannot change its company, worker"):
            payslip.write({"l10n_id_thr_event_id": False})

        self.assertEqual(payslip.l10n_id_thr_paid_date, paid_date)

    def test_second_active_payslip_for_employee_and_event_is_rejected(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        with self.assertRaisesRegex(
            ValidationError, "already has an active payslip for this THR occurrence"
        ):
            self._make_payslip()

    def test_write_cannot_move_a_payslip_to_an_existing_event(self):
        other_event = self.env["l10n.id.payroll.thr.event"].create(
            {
                "name": "THR Second Occurrence",
                "event_date": date(2026, 12, 26),
                "company_id": self.company.id,
            }
        )
        self._make_payslip()
        payslip = self._make_payslip(event=other_event)

        with self.assertRaisesRegex(
            ValidationError, "already has an active payslip for this THR occurrence"
        ):
            payslip.write({"l10n_id_thr_event_id": self.event.id})

        self.assertEqual(payslip.l10n_id_thr_event_id, other_event)

    def test_service_of_one_completed_month_is_prorated(self):
        self._set_contract_dates(date(2026, 11, 25))
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        result_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(result_line.total, 1_000_000)
        self.assertEqual(snapshot.completed_service_months, 1)
        self.assertEqual(snapshot.service_start_date, date(2026, 11, 25))
        self.assertEqual(snapshot.service_end_date, self.event.event_date)

    def test_residual_days_do_not_create_fractional_service_months(self):
        self._set_contract_dates(date(2026, 1, 26))
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        result_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.completed_service_months, 10)
        self.assertEqual(result_line.total, 10_000_000)

    def test_twelve_completed_months_receive_one_month_wage(self):
        self._set_contract_dates(date(2025, 12, 25))
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        result_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.completed_service_months, 12)
        self.assertEqual(result_line.total, 12_000_000)

    def test_less_than_one_completed_month_is_ineligible(self):
        self._set_contract_dates(date(2026, 12, 1))
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

    def test_pkwtt_termination_within_thirty_days_remains_eligible(self):
        self._set_contract_dates(
            date(2025, 12, 5), departure_date=date(2026, 12, 5)
        )
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.contract_type, "pkwtt")
        self.assertEqual(snapshot.service_start_date, date(2025, 12, 5))
        self.assertEqual(snapshot.service_end_date, date(2026, 12, 5))
        self.assertEqual(snapshot.termination_date, date(2026, 12, 5))
        self.assertEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 12_000_000)

    def test_pkwtt_termination_more_than_thirty_days_before_event_is_ineligible(self):
        self._set_contract_dates(
            date(2025, 11, 24), departure_date=date(2026, 11, 24)
        )
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")

    def test_pkwt_ending_before_event_does_not_get_pkwtt_exception(self):
        self._set_contract_dates(
            date(2025, 12, 15),
            end_date=date(2026, 12, 15),
            fixed_term=True,
        )
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

    def test_pkwt_active_on_event_uses_pkwt_contract_type(self):
        self._set_contract_dates(
            date(2025, 12, 25),
            end_date=date(2026, 12, 30),
            fixed_term=True,
        )
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.contract_type, "pkwt")
        self.assertEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 12_000_000)

    def test_missing_contract_start_date_blocks_calculation(self):
        self._set_contract_dates(False)
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

    def test_missing_pkwt_end_date_blocks_calculation(self):
        self._set_contract_dates(date(2025, 12, 25), fixed_term=True)
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

    def test_pkwtt_with_contract_end_date_is_ambiguous(self):
        self._set_contract_dates(
            date(2025, 12, 25), end_date=date(2026, 12, 30), fixed_term=False
        )
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

    def test_non_idr_company_cannot_confirm_thr(self):
        eur = self.env.ref("base.EUR")
        self.company.sudo().currency_id = eur
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

    def test_payslip_cannot_use_another_companys_holiday(self):
        other_company = self.env["res.company"].create(
            {"name": "Other THR Company", "currency_id": self.env.ref("base.IDR").id}
        )
        other_event = self.env["l10n.id.payroll.thr.event"].sudo().create(
            {
                "name": "Other Company Holiday",
                "event_date": date(2026, 12, 25),
                "company_id": other_company.id,
            }
        )

        with self.assertRaises(ValidationError):
            self._make_payslip(event=other_event)

    def test_payroll_user_can_create_and_review_thr_inputs(self):
        user = new_test_user(
            self.env,
            login="thr_payroll_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        event_model = (
            self.env["l10n.id.payroll.thr.event"]
            .with_user(user)
            .with_company(self.company)
        )
        with Form(event_model) as form:
            form.name = "Payroll User Holiday"
            form.event_date = date(2026, 12, 25)
            event = form.save()

        review_model = (
            self.env["l10n.id.payroll.thr.wage.review"]
            .with_user(user)
            .with_company(self.company)
        )
        with Form(review_model) as form:
            form.employee_id = self.employee.with_user(user)
            form.contract_id = self.contract.with_user(user)
            form.monthly_wage = 10_000_000
            review = form.save()
        review.action_review()

        self.assertEqual(event.company_id, self.company)
        self.assertEqual(review.state, "reviewed")
        self.assertEqual(review.reviewed_by_id, user)

    def test_payroll_user_cannot_create_a_pre_reviewed_wage_basis(self):
        user = new_test_user(
            self.env,
            login="thr_default_review_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        review_model = (
            self.env["l10n.id.payroll.thr.wage.review"]
            .with_user(user)
            .with_company(self.company)
            .with_context(default_state="reviewed")
        )
        with self.assertRaises(UserError), self.cr.savepoint():
            review_model.create(
                {
                    "employee_id": self.employee.id,
                    "contract_id": self.contract.id,
                    "monthly_wage": 10_000_000,
                }
            )

    def test_internal_user_cannot_read_thr_wage_reviews(self):
        user = new_test_user(
            self.env,
            login="thr_unprivileged_user",
            groups="base.group_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.thr.wage.review"].with_user(user).search([])

    def test_payroll_user_cannot_read_another_companys_wage_review(self):
        other_company = self.env["res.company"].create(
            {
                "name": "Other THR Review Company",
                "currency_id": self.company.currency_id.id,
            }
        )
        employee = (
            self.env["hr.employee"]
            .with_company(other_company)
            .create(
                {
                    "name": "Other THR Review Employee",
                    "company_id": other_company.id,
                }
            )
        )
        review = self.env["l10n.id.payroll.thr.wage.review"].create(
            {
                "employee_id": employee.id,
                "contract_id": employee.version_id.id,
                "company_id": other_company.id,
                "monthly_wage": 12_000_000,
            }
        )
        user = new_test_user(
            self.env,
            login="thr_single_company_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        review_model = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            user
        ).with_context(allowed_company_ids=[self.company.id])
        self.assertFalse(review_model.search([("id", "=", review.id)]))
        with self.assertRaises(AccessError):
            review_model.browse(review.id).read(["monthly_wage"])

    def test_repeated_named_holiday_occurrences_have_separate_assignments(self):
        second_event = self._make_event(
            self.event.name, date(2026, 12, 30), company=self.company
        )
        second_assignment = self._make_assignment(self.employee, second_event)

        first_payslip = self._make_payslip()
        second_payslip = self._make_payslip(second_event, second_assignment)
        first_payslip.action_payslip_done()
        second_payslip.action_payslip_done()

        self.assertNotEqual(self.event, second_event)
        self.assertEqual(self.event.name, second_event.name)
        self.assertEqual(self.event.holiday_year, second_event.holiday_year)
        self.assertNotEqual(self.event.event_date, second_event.event_date)
        self.assertEqual(
            first_payslip.l10n_id_thr_snapshot_ids.assignment_id, self.assignment
        )
        self.assertEqual(
            second_payslip.l10n_id_thr_snapshot_ids.assignment_id, second_assignment
        )

    def test_duplicate_named_holiday_occurrence_is_rejected(self):
        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self._make_event(self.event.name, self.event.event_date)

    def test_alternate_date_requires_agreement_and_reviewer_evidence(self):
        assignment = self._make_assignment(
            self.employee,
            self.event,
            reviewed=False,
            alternate_date=date(2026, 12, 20),
        )

        with self.assertRaises(ValidationError):
            assignment.action_review()

        assignment.write(
            {
                "agreement_evidence": "Agreement recorded in HR case THR-2026-17.",
            }
        )
        assignment.action_review()

        payslip = self._make_payslip(assignment=assignment)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids

        self.assertEqual(assignment.state, "reviewed")
        self.assertEqual(assignment.reviewed_by_id, self.env.user)
        self.assertEqual(assignment.alternate_date, date(2026, 12, 20))
        self.assertTrue(assignment.review_evidence)
        self.assertTrue(assignment.agreement_evidence)
        self.assertEqual(snapshot.assignment_alternate_date, date(2026, 12, 20))
        self.assertEqual(
            snapshot.assignment_agreement_evidence, assignment.agreement_evidence
        )
        self.assertEqual(
            snapshot.assignment_review_evidence, assignment.assignment_evidence
        )
        with self.assertRaises(UserError):
            assignment.write({"alternate_date": date(2026, 12, 21)})
        with self.assertRaises(UserError):
            assignment.unlink()

    def test_missing_or_unreviewed_assignment_blocks_confirmation(self):
        unreviewed_assignment = self._make_assignment(
            self.employee, self.event, reviewed=False
        )
        unreviewed_payslip = self._make_payslip(assignment=unreviewed_assignment)

        with self.assertRaises(UserError):
            unreviewed_payslip.action_payslip_done()
        self.assertEqual(unreviewed_payslip.state, "draft")
        self.assertFalse(unreviewed_payslip.l10n_id_thr_snapshot_ids)

        missing_assignment_payslip = self._make_payslip(assignment=False)
        with self.assertRaises(UserError):
            missing_assignment_payslip.action_payslip_done()
        self.assertEqual(missing_assignment_payslip.state, "draft")
        self.assertFalse(missing_assignment_payslip.l10n_id_thr_snapshot_ids)

    def test_event_date_is_editable_before_review_and_frozen_after_confirmation(self):
        event = self.event
        assignment = self.assignment
        original_revision = event.revision
        event.write({"event_date": date(2026, 12, 26)})
        self.assertEqual(event.event_date, date(2026, 12, 26))
        self.assertEqual(event.payment_deadline, date(2026, 12, 19))
        self.assertEqual(event.state, "draft")
        self.assertEqual(event.revision, original_revision + 1)
        self.assertTrue(assignment.needs_review)
        event.write(
            {"review_evidence": "HR reconfirmed the occurrence date in the calendar."}
        )
        event.action_review()
        assignment.action_review()
        self.assertFalse(assignment.needs_review)
        payslip = self._make_payslip(event, assignment)
        payslip.action_payslip_done()
        self.assertTrue(event.is_frozen)

        with self.assertRaises(UserError):
            event.write({"event_date": date(2026, 12, 27)})

    def test_assignment_access_is_limited_by_role_and_company(self):
        other_company = self.env["res.company"].create(
            {
                "name": "Other THR Assignment Company",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )
        other_employee = (
            self.env["hr.employee"]
            .with_company(other_company)
            .create({"name": "Other THR Worker", "company_id": other_company.id})
        )
        other_event = self._make_event(
            "Other Company Holiday", date(2026, 12, 25), company=other_company
        )
        other_assignment = self._make_assignment(
            other_employee, other_event, company=other_company
        )
        single_company_user = new_test_user(
            self.env,
            login="thr_single_company_assignment_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        internal_user = new_test_user(
            self.env,
            login="thr_internal_assignment_user",
            groups="base.group_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        multi_company_user = new_test_user(
            self.env,
            login="thr_multi_company_assignment_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id, other_company.id])],
        )
        self.env.invalidate_all()

        single_company_model = self.env["l10n.id.payroll.thr.assignment"].with_user(
            single_company_user
        ).with_context(allowed_company_ids=[self.company.id])
        self.assertFalse(
            single_company_model.search([("id", "=", other_assignment.id)])
        )
        with self.assertRaises(AccessError):
            single_company_model.browse(other_assignment.id).read(["event_id"])
        with self.assertRaises(AccessError):
            single_company_model.browse(other_assignment.id).write(
                {"assignment_evidence": "Changed by a user outside the company."}
            )

        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.thr.assignment"].with_user(
                internal_user
            ).search([])
        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.thr.assignment"].with_user(
                internal_user
            ).browse(self.assignment.id).write(
                {"assignment_evidence": "Changed by an unprivileged user."}
            )
        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.thr.event"].with_user(internal_user).search(
                []
            )

        multi_company_model = self.env["l10n.id.payroll.thr.assignment"].with_user(
            multi_company_user
        ).with_context(allowed_company_ids=[self.company.id, other_company.id])
        self.assertEqual(
            multi_company_model.search([("id", "=", other_assignment.id)]).ids,
            [other_assignment.id],
        )
        multi_company_event_model = self.env["l10n.id.payroll.thr.event"].with_user(
            multi_company_user
        ).with_context(allowed_company_ids=[self.company.id, other_company.id])
        self.assertEqual(
            multi_company_event_model.search([("id", "=", other_event.id)]).ids,
            [other_event.id],
        )

    def test_event_and_assignment_cannot_be_created_pre_reviewed(self):
        user = new_test_user(
            self.env,
            login="thr_pre_reviewed_event_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        event_model = (
            self.env["l10n.id.payroll.thr.event"]
            .with_user(user)
            .with_company(self.company)
            .with_context(default_state="reviewed")
        )
        with self.assertRaises(UserError), self.cr.savepoint():
            with Form(event_model) as form:
                form.name = "Unreviewed Calendar Entry"
                form.event_date = date(2026, 11, 20)
                form.review_evidence = "Calendar evidence entered."

        assignment_model = (
            self.env["l10n.id.payroll.thr.assignment"]
            .with_user(user)
            .with_company(self.company)
            .with_context(default_state="reviewed")
        )
        with self.assertRaises(UserError), self.cr.savepoint():
            with Form(assignment_model) as form:
                form.event_id = self.event.with_user(user)
                form.employee_id = self.employee.with_user(user)
                form.assignment_evidence = "Assignment evidence entered."

    def test_payroll_user_can_review_event_and_assignment(self):
        user = new_test_user(
            self.env,
            login="thr_payroll_assignment_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        event = self._make_event(
            "Payroll User Holiday",
            date(2026, 11, 20),
            company=self.company,
            user=user,
        )
        assignment = self._make_assignment(
            self.employee.with_user(user), event, company=self.company, user=user
        )

        self.assertEqual(event.state, "reviewed")
        self.assertEqual(event.reviewed_by_id, user)
        self.assertEqual(assignment.state, "reviewed")
        self.assertEqual(assignment.reviewed_by_id, user)
