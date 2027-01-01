from datetime import date, timedelta

from dateutil.relativedelta import relativedelta
from psycopg2 import IntegrityError

from odoo import Command, fields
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
        self.hr_user = new_test_user(
            self.env,
            login="thr_wage_review_hr_manager",
            groups="hr.group_hr_manager,payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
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
                "wage": 10_000_000,
            }
        )
        self.event = self._make_event("THR Test Holiday", date(2026, 12, 25))
        self.policy = self.env[
            "l10n.id.payroll.thr.employer.policy"
        ].with_user(self.hr_user).create(
            {
                "name": "THR statutory minimum 2026",
                "company_id": self.company.id,
                "source_type": "statutory_only",
                "effective_from": date(2025, 1, 1),
                "monthly_thr_amount": 0,
            }
        )
        self.policy.action_review()

        with Form(
            self.env["l10n.id.payroll.thr.wage.review"]
            .with_user(self.hr_user)
            .with_company(self.company)
        ) as review_form:
            review_form.employee_id = self.employee
            review_form.contract_id = self.contract
            review_form.wage_basis_method = "monthly_without_allowances"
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
                            [self.env.ref("l10n_id_payroll.salary_rule_thr").id]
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
        transfer_values=None,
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
            if transfer_values:
                assignment_form.continued_service_transfer = True
                assignment_form.transfer_prior_employer = transfer_values[
                    "prior_employer"
                ]
                assignment_form.transfer_prior_service_start_date = transfer_values[
                    "service_start_date"
                ]
                assignment_form.transfer_prior_service_end_date = transfer_values[
                    "service_end_date"
                ]
                assignment_form.transfer_continuity_evidence = transfer_values[
                    "continuity_evidence"
                ]
                assignment_form.transfer_prior_thr_paid = transfer_values.get(
                    "prior_thr_paid", False
                )
                if transfer_values.get("prior_thr_paid"):
                    assignment_form.transfer_prior_thr_payment_date = (
                        transfer_values["prior_thr_payment_date"]
                    )
                    assignment_form.transfer_prior_thr_payment_reference = (
                        transfer_values["prior_thr_payment_reference"]
                    )
                    assignment_form.transfer_prior_thr_payment_evidence = (
                        transfer_values["prior_thr_payment_evidence"]
                    )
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

    def _make_payslip(
        self,
        event=None,
        assignment=None,
        wage_review=None,
        correction_of=None,
        correction_reason=None,
    ):
        event = event or self.event
        if assignment is None and event == self.event:
            assignment = self.assignment
        wage_review = wage_review or self.wage_review
        values = {
            "name": "THR December 2026",
            "employee_id": self.employee.id,
            "contract_id": self.contract.id,
            "struct_id": self.structure.id,
            "company_id": self.company.id,
            "date_from": date(2026, 12, 1),
            "date_to": date(2026, 12, 31),
            "l10n_id_thr_event_id": event.id,
            "l10n_id_thr_assignment_id": assignment.id if assignment else False,
            "l10n_id_thr_wage_review_id": wage_review.id,
        }
        if correction_of:
            values.update(
                {
                    "l10n_id_thr_correction_of_id": correction_of.id,
                    "l10n_id_thr_correction_reason": correction_reason,
                }
            )
        return self.env["payroll.payslip"].with_company(self.company).create(values)

    def _assert_event_reconciliation_matches_snapshot(
        self, event, assignment, payslip
    ):
        event_id = event.id
        assignment_id = assignment.id
        payslip_id = payslip.id
        self.env.invalidate_all()
        event = self.env["l10n.id.payroll.thr.event"].browse(event_id)
        assignment = self.env["l10n.id.payroll.thr.assignment"].browse(
            assignment_id
        )
        payslip = self.env["payroll.payslip"].browse(payslip_id)
        snapshot = payslip.l10n_id_thr_snapshot_ids

        self.assertEqual(assignment.reconciliation_eligibility, "eligible")
        self.assertEqual(assignment.reconciliation_payslip_id, payslip)
        self.assertEqual(assignment.reconciliation_amount, snapshot.result_amount)
        self.assertEqual(
            assignment.reconciliation_wage_basis_method, snapshot.wage_basis_method
        )
        self.assertEqual(
            assignment.reconciliation_service_start_date, snapshot.service_start_date
        )
        self.assertEqual(
            assignment.reconciliation_service_end_date, snapshot.service_end_date
        )
        self.assertEqual(
            assignment.reconciliation_completed_service_months,
            snapshot.completed_service_months,
        )
        self.assertEqual(assignment.reconciliation_due_date, snapshot.payment_deadline)
        self.assertEqual(assignment.reconciliation_payment_status, "unpaid")
        self.assertEqual(event.reconciliation_assigned_count, 1)
        self.assertEqual(event.reconciliation_eligible_count, 1)
        self.assertTrue(event.reconciliation_total_amount_available)
        self.assertEqual(event.reconciliation_total_amount, snapshot.result_amount)

    def test_confirmation_creates_one_thr_payslip_and_frozen_snapshot(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        self.assertEqual(payslip.state, "done")
        self.assertEqual(len(thr_line), 1)
        self.assertEqual(thr_line.total, 10_000_000)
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
        self.assertEqual(snapshot.event_reviewed_by_id, self.event.reviewed_by_id)
        self.assertEqual(snapshot.assignment_id, self.assignment)
        self.assertEqual(
            snapshot.assignment_review_evidence, self.assignment.assignment_evidence
        )
        self.assertEqual(
            snapshot.assignment_reviewed_by_id, self.assignment.reviewed_by_id
        )
        self.assertEqual(
            snapshot.assignment_reviewed_event_revision, self.event.revision
        )
        self.assertEqual(snapshot.employee_id, self.employee)
        self.assertEqual(snapshot.contract_id, self.contract)
        self.assertEqual(snapshot.company_id, self.company)
        self.assertEqual(snapshot.wage_review_id, self.wage_review)
        self.assertEqual(snapshot.monthly_wage, 10_000_000)
        self.assertEqual(snapshot.wage_basis_method, "monthly_without_allowances")
        self.assertEqual(snapshot.wage_source_values["basic_wage"], 10_000_000)
        self.assertEqual(snapshot.policy_id, self.policy)
        self.assertEqual(snapshot.policy_source_type, "statutory_only")
        self.assertEqual(snapshot.policy_version, "1")
        self.assertEqual(
            snapshot.policy_reviewed_by_id, self.policy.reviewed_by_id
        )
        self.assertEqual(
            snapshot.wage_reviewed_by_id, self.wage_review.reviewed_by_id
        )
        self.assertGreaterEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 10_000_000)
        self.assertEqual(snapshot.formula_version, "thr-service-policy-v3")
        self.assertEqual(snapshot.contract_type, "pkwtt")
        self.assertEqual(snapshot.service_start_date, date(2025, 1, 1))
        self.assertEqual(snapshot.service_end_date, self.event.event_date)
        self.assertFalse(snapshot.termination_date)
        self._assert_event_reconciliation_matches_snapshot(
            self.event, self.assignment, payslip
        )

        with self.assertRaises(UserError):
            snapshot.write({"result_amount": 1})

    def test_confirmed_inputs_and_snapshot_ignore_later_source_edits(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids

        with self.assertRaises(UserError):
            self.event.write(
                {"name": "Changed Holiday Name", "event_date": date(2027, 1, 1)}
            )
        with self.assertRaises(UserError):
            self.assignment.write({"assignment_evidence": "Changed after payment."})
        with self.assertRaises(UserError):
            self.wage_review.write({"monthly_wage": 18_000_000})
        with self.assertRaises(UserError):
            self.policy.write({"monthly_thr_amount": 18_000_000})
        self.contract.write(
            {
                "contract_date_start": date(2025, 2, 1),
                "wage": 18_000_000,
            }
        )
        self.company.sudo().currency_id = self.env.ref("base.EUR")

        self.assertEqual(snapshot.event_name, "THR Test Holiday")
        self.assertEqual(snapshot.event_date, date(2026, 12, 25))
        self.assertEqual(snapshot.contract_start_date, date(2025, 1, 1))
        self.assertEqual(snapshot.currency_id, self.env.ref("base.IDR"))
        self.assertEqual(snapshot.assignment_id, self.assignment)
        self.assertEqual(snapshot.monthly_wage, 10_000_000)
        self.assertEqual(snapshot.result_amount, 10_000_000)
        with self.assertRaises(UserError):
            payslip.write({"l10n_id_thr_event_id": self.event.id})

    def test_cancellation_and_replacement_keep_one_active_linked_entitlement(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        original = self._make_payslip()
        original.action_payslip_done()
        original_snapshot = original.l10n_id_thr_snapshot_ids
        with self.assertRaisesRegex(UserError, "Enter a reason before canceling"):
            original.action_payslip_cancel()
        self.assertEqual(original.state, "done")
        original.l10n_id_thr_correction_reason = "Correct the reviewed wage basis."

        original.action_payslip_cancel()

        self.assertEqual(original.state, "cancel")
        self.assertEqual(original.l10n_id_thr_correction_type, "cancellation")
        self.assertEqual(original.l10n_id_thr_correction_reviewed_by_id, self.env.user)
        with (
            self.assertRaisesRegex(
                ValidationError, "must link to its original payslip and snapshot"
            ),
            self.cr.savepoint(),
        ):
            self._make_payslip()

        replacement = self._make_payslip(
            correction_of=original,
            correction_reason="Correct the reviewed wage basis.",
        )
        replacement.action_payslip_done()

        self.assertEqual(replacement.l10n_id_thr_correction_type, "replacement")
        self.assertEqual(replacement.l10n_id_thr_correction_of_id, original)
        self.assertEqual(
            replacement.l10n_id_thr_correction_snapshot_id, original_snapshot
        )
        self._assert_event_reconciliation_matches_snapshot(
            self.event, self.assignment, replacement
        )
        self.assertEqual(
            replacement.l10n_id_thr_correction_reviewed_by_id, self.env.user
        )
        cancellation_history = original.l10n_id_thr_correction_ids.filtered(
            lambda correction: correction.correction_type == "cancellation"
        )
        replacement_history = original.l10n_id_thr_correction_ids.filtered(
            lambda correction: correction.correction_type == "replacement"
        )
        self.assertEqual(
            cancellation_history.reason, "Correct the reviewed wage basis."
        )
        self.assertEqual(replacement_history.correction_payslip_id, replacement)
        with self.assertRaises(UserError):
            replacement_history.write({"reason": "Changed later."})
        self.assertEqual(
            self.env["payroll.payslip"].search_count(
                [
                    ("l10n_id_thr_event_id", "=", self.event.id),
                    ("employee_id", "=", self.employee.id),
                    ("state", "!=", "cancel"),
                    ("credit_note", "=", False),
                    ("refunded_id", "=", False),
                ]
            ),
            1,
        )

    def test_refund_uses_original_snapshot_and_does_not_create_another_snapshot(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        original = self._make_payslip()
        original.action_payslip_done()
        original_snapshot = original.l10n_id_thr_snapshot_ids
        original_result = original_snapshot.result_amount
        original.l10n_id_thr_correction_reason = "Reverse the original THR payment."

        with self.assertRaises(UserError):
            self.event.write({"name": "Changed Holiday Name"})
        self.contract.write({"wage": 20_000_000})
        original.refund_sheet()

        refund = original.refunded_id
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.state, "done")
        self.assertEqual(refund.l10n_id_thr_correction_of_id, original)
        self.assertEqual(refund.l10n_id_thr_correction_snapshot_id, original_snapshot)
        self.assertEqual(refund.l10n_id_thr_correction_type, "refund")
        self.assertEqual(refund.l10n_id_thr_correction_reviewed_by_id, self.env.user)
        self.assertEqual(
            refund.l10n_id_thr_snapshot_ids,
            self.env["l10n.id.payroll.thr.calculation.snapshot"],
        )
        refund_line = refund.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        self.assertEqual(refund_line.total, original_result)
        self.assertEqual(original_snapshot.result_amount, original_result)
        self.assertEqual(
            original.l10n_id_thr_correction_ids.filtered(
                lambda correction: correction.correction_type == "refund"
            ).correction_payslip_id,
            refund,
        )
        with self.assertRaisesRegex(UserError, "only once"):
            original.refund_sheet()
        self.assertEqual(
            self.env["payroll.payslip"].search_count(
                [
                    ("l10n_id_thr_event_id", "=", self.event.id),
                    ("employee_id", "=", self.employee.id),
                    ("state", "!=", "cancel"),
                    ("credit_note", "=", False),
                    ("refunded_id", "=", False),
                ]
            ),
            0,
        )
        with (
            self.assertRaisesRegex(
                ValidationError, "must link to its original payslip and snapshot"
            ),
            self.cr.savepoint(),
        ):
            self._make_payslip()
        replacement = self._make_payslip(
            correction_of=original,
            correction_reason="Replace the refunded THR payslip.",
        )
        replacement.action_payslip_done()
        self.assertEqual(replacement.l10n_id_thr_correction_of_id, original)
        self.assertEqual(
            self.env["payroll.payslip"].search_count(
                [
                    ("l10n_id_thr_event_id", "=", self.event.id),
                    ("employee_id", "=", self.employee.id),
                    ("state", "!=", "cancel"),
                    ("credit_note", "=", False),
                    ("refunded_id", "=", False),
                ]
            ),
            1,
        )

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
        self.env.invalidate_all()
        assignment = self.env["l10n.id.payroll.thr.assignment"].browse(
            self.assignment.id
        )
        self.assertEqual(assignment.reconciliation_paid_date, date(2026, 12, 18))
        self.assertEqual(assignment.reconciliation_payment_status, "paid_on_time")

    def test_full_payment_date_sets_late_status_for_its_event(self):
        event = self._make_event("THR Late Payment Holiday", date(2026, 12, 26))
        assignment = self._make_assignment(self.employee, event)
        payslip = self._make_payslip(event=event, assignment=assignment)
        payslip.action_payslip_done()

        self.assertEqual(payslip.l10n_id_thr_payment_deadline, date(2026, 12, 19))
        payslip.write({"l10n_id_thr_paid_date": date(2026, 12, 20)})

        self.assertEqual(payslip.l10n_id_thr_payment_status, "paid_late")
        self.env.invalidate_all()
        assignment = self.env["l10n.id.payroll.thr.assignment"].browse(assignment.id)
        self.assertEqual(assignment.reconciliation_paid_date, date(2026, 12, 20))
        self.assertEqual(assignment.reconciliation_payment_status, "paid_late")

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

    def test_direct_state_write_cannot_skip_thr_confirmation_snapshot(self):
        payslip = self._make_payslip()

        with self.assertRaisesRegex(UserError, "regular payroll workflow"):
            payslip.write({"state": "done"})

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

    def test_write_cannot_move_a_payslip_to_an_existing_event(self):
        other_event = self._make_event(
            "THR Second Occurrence", date(2026, 12, 26)
        )
        other_assignment = self._make_assignment(self.employee, other_event)
        self._make_payslip()
        payslip = self._make_payslip(event=other_event, assignment=other_assignment)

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
        self.assertEqual(result_line.total, 833_333)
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
        self.assertEqual(result_line.total, 8_333_333)

    def test_twelve_completed_months_receive_one_month_wage(self):
        self._set_contract_dates(date(2025, 12, 25))
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        result_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.completed_service_months, 12)
        self.assertEqual(result_line.total, 10_000_000)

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
        # Odoo HR departure sets the active version end date to the departure date.
        self.assertEqual(self.contract.contract_date_end, date(2026, 12, 5))
        payslip = self._make_payslip()

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.contract_type, "pkwtt")
        self.assertEqual(snapshot.service_start_date, date(2025, 12, 5))
        self.assertEqual(snapshot.service_end_date, date(2026, 12, 5))
        self.assertEqual(snapshot.termination_date, date(2026, 12, 5))
        self.assertEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 10_000_000)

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
        self.assertEqual(snapshot.result_amount, 10_000_000)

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
            form.wage_basis_method = "monthly_without_allowances"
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
                    "wage_basis_method": "monthly_without_allowances",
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
                "wage_basis_method": "monthly_without_allowances",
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

    def test_assignment_duplicate_precheck_covers_create_and_write(self):
        assignment_model = self.env["l10n.id.payroll.thr.assignment"]
        with self.assertRaisesRegex(
            ValidationError,
            "A worker can only have one assignment for a holiday occurrence",
        ):
            assignment_model.create(
                {
                    "event_id": self.event.id,
                    "employee_id": self.employee.id,
                    "company_id": self.company.id,
                    "assignment_evidence": "Duplicate assignment attempt.",
                }
            )

        other_event = self._make_event(
            "THR Duplicate Assignment Target", date(2026, 12, 27), reviewed=False
        )
        assignment = self._make_assignment(
            self.employee, other_event, reviewed=False
        )
        with self.assertRaisesRegex(
            ValidationError,
            "A worker can only have one assignment for a holiday occurrence",
        ):
            assignment.write({"event_id": self.event.id})
        self.assertEqual(assignment.event_id, other_event)

    def test_alternate_date_requires_agreement_and_reviewer_evidence(self):
        event = self._make_event(
            "THR Alternate Date Occurrence", date(2026, 12, 26)
        )
        assignment = self._make_assignment(
            self.employee,
            event,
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

        payslip = self._make_payslip(event=event, assignment=assignment)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids

        self.assertEqual(assignment.state, "reviewed")
        self.assertEqual(assignment.reviewed_by_id, self.env.user)
        self.assertEqual(assignment.alternate_date, date(2026, 12, 20))
        self.assertTrue(assignment.assignment_evidence)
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
        event = self._make_event(
            "THR Unreviewed Assignment Occurrence", date(2026, 12, 26)
        )
        unreviewed_assignment = self._make_assignment(
            self.employee, event, reviewed=False
        )
        unreviewed_payslip = self._make_payslip(
            event=event, assignment=unreviewed_assignment
        )

        with self.assertRaises(UserError):
            unreviewed_payslip.action_payslip_done()
        self.assertEqual(unreviewed_payslip.state, "draft")
        self.assertFalse(unreviewed_payslip.l10n_id_thr_snapshot_ids)

        missing_assignment_payslip = self._make_payslip(assignment=False)
        with self.assertRaises(UserError):
            missing_assignment_payslip.action_payslip_done()
        self.assertEqual(missing_assignment_payslip.state, "draft")
        self.assertFalse(missing_assignment_payslip.l10n_id_thr_snapshot_ids)

    def test_event_reconciliation_shows_missing_inputs_as_actionable_exception(self):
        event = self._make_event(
            "THR Reconciliation Missing Wage Basis", date(2026, 12, 26)
        )
        employee = self.env["hr.employee"].create(
            {
                "name": "THR Reconciliation Missing Wage Worker",
                "company_id": self.company.id,
            }
        )
        employee.version_id.write(
            {
                "contract_date_start": date(2025, 1, 1),
                "contract_date_end": False,
                "fixed_term": False,
            }
        )
        assignment = self._make_assignment(employee, event)
        self.env.invalidate_all()

        assignment = self.env["l10n.id.payroll.thr.assignment"].browse(assignment.id)
        event = self.env["l10n.id.payroll.thr.event"].browse(event.id)
        self.assertEqual(assignment.reconciliation_eligibility, "blocked")
        self.assertIn("Review a THR wage basis", assignment.reconciliation_exception)
        self.assertFalse(assignment.reconciliation_amount_available)
        self.assertEqual(event.reconciliation_assigned_count, 1)
        self.assertEqual(event.reconciliation_eligible_count, 0)
        self.assertFalse(event.reconciliation_total_amount_available)
        self.assertEqual(event.reconciliation_total_amount, 0)

    def test_continued_service_transfer_uses_prior_service_and_snapshots_evidence(self):
        self._set_contract_dates(date(2026, 7, 1))
        event = self._make_event("THR Transfer Continuity", date(2026, 12, 25))
        assignment = self._make_assignment(
            self.employee,
            event,
            transfer_values={
                "prior_employer": "Former Employer Ltd.",
                "service_start_date": date(2026, 1, 1),
                "service_end_date": date(2026, 6, 30),
                "continuity_evidence": "Transfer certificate HR-THR-2026-014.",
            },
        )
        payslip = self._make_payslip(event=event, assignment=assignment)

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.service_start_date, date(2026, 1, 1))
        self.assertEqual(snapshot.service_end_date, date(2026, 12, 25))
        self.assertEqual(snapshot.completed_service_months, 11)
        self.assertEqual(snapshot.result_amount, 9_166_667)
        self.assertEqual(snapshot.formula_version, "thr-service-policy-v4")
        self.assertEqual(
            snapshot.transfer_service_values,
            {
                "continued_service_transfer": True,
                "assignment_id": assignment.id,
                "event_id": event.id,
                "event_revision": event.revision,
                "receiving_company_id": self.company.id,
                "receiving_company_name": self.company.name,
                "current_contract_start_date": "2026-07-01",
                "prior_employer": "Former Employer Ltd.",
                "prior_service_start_date": "2026-01-01",
                "prior_service_end_date": "2026-06-30",
                "continuity_evidence": "Transfer certificate HR-THR-2026-014.",
                "prior_thr_paid": False,
                "prior_thr_payment_date": False,
                "prior_thr_payment_reference": False,
                "prior_thr_payment_evidence": False,
                "reviewed_by_id": assignment.reviewed_by_id.id,
                "reviewed_at": fields.Datetime.to_string(assignment.reviewed_at),
            },
        )

    def test_continued_service_transfer_below_one_month_is_ineligible(self):
        self._set_contract_dates(date(2026, 12, 1))
        event = self._make_event("THR Short Transfer Service", date(2026, 12, 25))
        assignment = self._make_assignment(
            self.employee,
            event,
            transfer_values={
                "prior_employer": "Former Employer Ltd.",
                "service_start_date": date(2026, 11, 26),
                "service_end_date": date(2026, 11, 30),
                "continuity_evidence": "Transfer certificate HR-THR-2026-015.",
            },
        )
        payslip = self._make_payslip(event=event, assignment=assignment)

        with self.assertRaisesRegex(UserError, "complete at least one month"):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

    def test_prior_thr_payment_evidence_prevents_duplicate_entitlement(self):
        event = self._make_event("THR Already Paid Transfer", date(2026, 12, 25))
        assignment = self._make_assignment(
            self.employee,
            event,
            transfer_values={
                "prior_employer": "Former Employer Ltd.",
                "service_start_date": date(2026, 1, 1),
                "service_end_date": date(2026, 6, 30),
                "continuity_evidence": "Transfer certificate HR-THR-2026-016.",
                "prior_thr_paid": True,
                "prior_thr_payment_date": date(2026, 12, 10),
                "prior_thr_payment_reference": "Bukti THR 2026-044.",
                "prior_thr_payment_evidence": (
                    "Former employer payment receipt HR-THR-2026-016."
                ),
            },
        )

        with self.assertRaisesRegex(
            ValidationError, "prior employer already paid THR"
        ):
            self._make_payslip(event=event, assignment=assignment)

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
            other_employee,
            other_event,
            company=other_company,
            transfer_values={
                "prior_employer": "Former Employer in Other Company Ltd.",
                "service_start_date": date(2026, 1, 1),
                "service_end_date": date(2026, 6, 30),
                "continuity_evidence": "Transfer certificate HR-THR-OTHER-017.",
            },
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
            single_company_model.browse(other_assignment.id).read(
                ["transfer_prior_employer"]
            )
        with self.assertRaises(AccessError):
            self.env["l10n.id.payroll.thr.event"].with_user(
                single_company_user
            ).browse(other_event.id).read(["reconciliation_total_amount"])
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
            event_model.create(
                {
                    "name": "Unreviewed Calendar Entry",
                    "holiday_year": 2026,
                    "event_date": date(2026, 11, 20),
                    "payment_deadline": date(2026, 11, 13),
                    "review_evidence": "Calendar evidence entered.",
                }
            )

        assignment_model = (
            self.env["l10n.id.payroll.thr.assignment"]
            .with_user(user)
            .with_company(self.company)
            .with_context(default_state="reviewed")
        )
        with self.assertRaises(UserError), self.cr.savepoint():
            assignment_model.create(
                {
                    "event_id": self.event.id,
                    "employee_id": self.employee.id,
                    "company_id": self.company.id,
                    "assignment_evidence": "Assignment evidence entered.",
                }
            )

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

    def _make_wage_review(self, method, allowance_ids=(), mapping_reviewed=False):
        review_model = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        )
        review = review_model.create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "wage_basis_method": method,
                "included_fixed_allowance_ids": [Command.set(list(allowance_ids))],
                "fixed_allowance_mapping_reviewed": mapping_reviewed,
            }
        )
        review.action_review()
        return review

    def _make_daily_wage_rule(self):
        category = self.env["payroll.salary.rule.category"].with_company(
            self.company
        ).create(
            {
                "name": "Daily Wage History Test",
                "code": "THR_DAILY_HISTORY_TEST",
            }
        )
        values = {
            "name": "Daily Wage History",
            "code": "THR_DAILY_HISTORY_TEST",
            "category_id": category.id,
            "condition_select": "none",
            "amount_select": "code",
            "amount_python_compute": "result = payslip.date_from.month * 100000",
        }
        if "l10n_id_pph21_classification" in self.env[
            "payroll.salary.rule"
        ]._fields:
            values["l10n_id_pph21_classification"] = "taxable_income"
        return self.env["payroll.salary.rule"].with_company(self.company).create(
            values
        )

    def _make_daily_wage_history(self, rule, periods):
        structure = self.env["payroll.structure"].with_company(self.company).create(
            {
                "name": "Daily Wage History Test Structure",
                "code": "THR_DAILY_HISTORY_TEST",
                "company_id": self.company.id,
                "rule_ids": [Command.set([rule.id])],
            }
        )
        payslip_model = self.env["payroll.payslip"].with_company(self.company)
        payslips = self.env["payroll.payslip"]
        for index, (period_start, period_end) in enumerate(periods, start=1):
            payslip = payslip_model.create(
                {
                    "name": f"Daily Wage History {index}",
                    "employee_id": self.employee.id,
                    "contract_id": self.contract.id,
                    "struct_id": structure.id,
                    "company_id": self.company.id,
                    "date_from": period_start,
                    "date_to": period_end,
                }
            )
            payslip.sudo().action_payslip_done()
            payslips |= payslip
        return payslips

    def _make_daily_wage_review(
        self,
        event,
        *,
        source="confirmed_payslips",
        rules=(),
        manual_monthly_wage=0,
        manual_period_start=False,
        manual_period_end=False,
        manual_reason="",
        manual_evidence="",
        do_review=True,
    ):
        review = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        ).create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "event_id": event.id,
                "wage_basis_method": "daily_average",
                "daily_history_source": source,
                "daily_wage_rule_ids": [Command.set([rule.id for rule in rules])],
                "manual_monthly_wage": manual_monthly_wage,
                "manual_period_start": manual_period_start,
                "manual_period_end": manual_period_end,
                "manual_reason": manual_reason,
                "manual_evidence": manual_evidence,
            }
        )
        if do_review:
            review.action_review()
        return review

    def _make_hourly_wage_review(
        self, *, part_time_status="part_time", hourly_rate=25_000, do_review=True
    ):
        review = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        ).create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "wage_basis_method": "hourly_part_time",
                "part_time_status": part_time_status,
                "hourly_rate": hourly_rate,
            }
        )
        if do_review:
            review.action_review()
        return review

    def _make_unit_result_rule(self):
        category = self.env["payroll.salary.rule.category"].with_company(
            self.company
        ).create(
            {
                "name": "Unit Result History Test",
                "code": "THR_UNIT_HISTORY_TEST",
            }
        )
        values = {
            "name": "Unit Result History",
            "code": "THR_UNIT_HISTORY_TEST",
            "category_id": category.id,
            "condition_select": "none",
            "amount_select": "code",
            "amount_python_compute": "result = payslip.date_from.month * 100000",
        }
        if "l10n_id_pph21_classification" in self.env[
            "payroll.salary.rule"
        ]._fields:
            values["l10n_id_pph21_classification"] = "taxable_income"
        return self.env["payroll.salary.rule"].with_company(self.company).create(
            values
        )

    def _make_unit_result_wage_review(
        self,
        event,
        *,
        source="confirmed_payslips",
        rules=(),
        manual_monthly_wage=0,
        manual_period_start=False,
        manual_period_end=False,
        manual_reason="",
        manual_evidence="",
        legal_review_reference="",
        legal_reviewer=False,
        do_review=True,
    ):
        review = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        ).create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "event_id": event.id,
                "wage_basis_method": "unit_result_average",
                "unit_result_history_source": source,
                "unit_result_wage_rule_ids": [
                    Command.set([rule.id for rule in rules])
                ],
                "manual_monthly_wage": manual_monthly_wage,
                "manual_period_start": manual_period_start,
                "manual_period_end": manual_period_end,
                "manual_reason": manual_reason,
                "manual_evidence": manual_evidence,
                "unit_result_legal_review_reference": legal_review_reference,
                "unit_result_legal_reviewer_id": (
                    legal_reviewer.id if legal_reviewer else False
                ),
            }
        )
        if do_review:
            review.action_review()
        return review

    def _daily_wage_periods(self, start_date, count):
        periods = []
        period_start = start_date
        for _index in range(count):
            next_start = period_start + relativedelta(months=1)
            periods.append((period_start, next_start - timedelta(days=1)))
            period_start = next_start
        return periods

    def test_daily_wage_basis_averages_twelve_months_and_snapshots_sources(self):
        rule = self._make_daily_wage_rule()
        source_payslips = self._make_daily_wage_history(
            rule, self._daily_wage_periods(date(2025, 12, 1), 12)
        )
        review = self._make_daily_wage_review(
            self.event, rules=[rule]
        )

        self.assertEqual(review.monthly_wage, 650_000)
        self.assertEqual(review.source_values["observation_months"], 12)
        self.assertEqual(
            review.source_values["legal_service_period_start"], "2025-12-25"
        )
        self.assertEqual(
            review.source_values["legal_service_period_end"], "2026-12-24"
        )
        self.assertEqual(review.source_values["source_period_start"], "2025-12-01")
        self.assertEqual(review.source_values["source_period_end"], "2026-11-30")
        self.assertEqual(len(review.source_values["source_payslips"]), 12)
        self.assertEqual(
            review.source_values["source_payslips"][0]["payslip_id"],
            source_payslips[0].id,
        )
        self.assertEqual(
            review.source_values["source_payslips"][0]["wage_lines"][0][
                "salary_rule_id"
            ],
            rule.id,
        )

        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids
        source_values = snapshot.wage_source_values
        self.assertEqual(snapshot.monthly_wage, 650_000)
        self.assertEqual(source_values, review.source_values)
        self._assert_event_reconciliation_matches_snapshot(
            self.event, self.assignment, payslip
        )

        rule.write({"name": "Renamed Daily Wage History"})
        self.assertEqual(snapshot.wage_source_values, source_values)
        self.assertEqual(
            snapshot.wage_source_values["source_payslips"][0]["wage_lines"][0][
                "salary_rule_name"
            ],
            "Daily Wage History",
        )

    def test_daily_wage_basis_averages_the_shorter_service_period(self):
        self._set_contract_dates(date(2026, 1, 31))
        rule = self._make_daily_wage_rule()
        self._make_daily_wage_history(
            rule, self._daily_wage_periods(date(2026, 1, 1), 11)
        )

        review = self._make_daily_wage_review(self.event, rules=[rule])

        self.assertEqual(review.monthly_wage, 600_000)
        self.assertEqual(review.source_values["observation_months"], 11)
        self.assertEqual(review.source_values["completed_service_months"], 10)
        self.assertEqual(
            review.source_values["legal_service_period_start"], "2026-01-31"
        )
        self.assertEqual(
            review.source_values["legal_service_period_end"], "2026-12-24"
        )
        self.assertEqual(review.source_values["source_period_start"], "2026-01-01")
        self.assertEqual(review.source_values["source_period_end"], "2026-11-30")

        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        self.assertEqual(payslip.l10n_id_thr_snapshot_ids.completed_service_months, 10)
        self.assertEqual(payslip.l10n_id_thr_snapshot_ids.result_amount, 500_000)

    def test_manual_daily_wage_history_requires_evidence_and_is_snapshotted(self):
        review = self._make_daily_wage_review(
            self.event,
            source="manual",
            manual_monthly_wage=725_000,
            manual_period_start=date(2025, 12, 1),
            manual_period_end=date(2026, 11, 30),
            manual_reason="Source payslips are unavailable for the old payroll system.",
            manual_evidence="HR case THR-HISTORY-2026-11.",
        )

        self.assertEqual(review.monthly_wage, 725_000)
        self.assertEqual(review.source_values["source"], "manual")
        self.assertEqual(review.source_values["reason"], review.manual_reason)
        self.assertEqual(review.source_values["evidence"], review.manual_evidence)
        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.wage_source_values, review.source_values)
        self.assertEqual(
            snapshot.wage_source_values["source_period_start"], "2025-12-01"
        )

    def test_daily_wage_review_blocks_incomplete_confirmed_history(self):
        rule = self._make_daily_wage_rule()
        periods = self._daily_wage_periods(date(2025, 12, 1), 12)
        del periods[5]
        self._make_daily_wage_history(rule, periods)
        review = self._make_daily_wage_review(
            self.event, rules=[rule], do_review=False
        )

        with self.assertRaisesRegex(UserError, "missing period"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_daily_wage_review_blocks_overlapping_confirmed_history(self):
        rule = self._make_daily_wage_rule()
        periods = self._daily_wage_periods(date(2025, 12, 1), 12)
        periods[1] = (periods[0][1], periods[1][1])
        self._make_daily_wage_history(rule, periods)
        review = self._make_daily_wage_review(
            self.event, rules=[rule], do_review=False
        )

        with self.assertRaisesRegex(UserError, "overlapping payslip periods"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_non_hr_user_cannot_review_daily_wage_history(self):
        review = self._make_daily_wage_review(
            self.event,
            source="manual",
            manual_monthly_wage=725_000,
            manual_period_start=date(2025, 12, 1),
            manual_period_end=date(2026, 11, 30),
            manual_reason="Legacy payslips are unavailable.",
            manual_evidence="HR case THR-HISTORY-2026-13.",
            do_review=False,
        )
        user = new_test_user(
            self.env,
            login="thr_daily_review_non_hr_user",
            groups="base.group_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.assertFalse(user.has_group("hr.group_hr_manager"))
        self.env.invalidate_all()

        with self.assertRaisesRegex(UserError, "HR Manager must review daily wage"):
            review.with_user(user).sudo().action_review()

        self.assertEqual(review.state, "draft")

    def test_manual_daily_wage_review_requires_complete_period_and_reason(self):
        review = self._make_daily_wage_review(
            self.event,
            source="manual",
            manual_monthly_wage=725_000,
            manual_period_start=date(2025, 12, 1),
            manual_period_end=date(2026, 11, 30),
            manual_reason="",
            manual_evidence="HR case THR-HISTORY-2026-12.",
            do_review=False,
        )

        with self.assertRaisesRegex(ValidationError, "period, a reason, and evidence"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_hourly_wage_basis_uses_rate_times_126_and_snapshots_review(self):
        review = self._make_hourly_wage_review(do_review=False)

        self.assertEqual(review.state, "draft")
        review.action_review()

        self.assertEqual(review.state, "reviewed")
        self.assertEqual(review.reviewed_by_id, self.hr_user)
        self.assertEqual(review.monthly_wage, 3_150_000)
        self.assertEqual(review.source_values["part_time_status"], "part_time")
        self.assertEqual(review.source_values["hourly_rate"], 25_000)
        self.assertEqual(review.source_values["monthly_equivalent_multiplier"], 126)
        self.assertEqual(review.source_values["rate_period_start"], "2025-01-01")
        self.assertFalse(review.source_values["rate_period_end"])
        self.assertEqual(review.source_values["monthly_equivalent_wage"], 3_150_000)

        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.wage_reviewed_by_id, self.hr_user)
        self.assertEqual(snapshot.wage_source_values, review.source_values)
        self.assertEqual(snapshot.monthly_wage, 3_150_000)
        self.assertEqual(snapshot.result_amount, 3_150_000)
        self._assert_event_reconciliation_matches_snapshot(
            self.event, self.assignment, payslip
        )

        with self.assertRaises(UserError):
            review.write({"hourly_rate": 30_000})

    def test_hourly_wage_basis_requires_reviewed_part_time_status(self):
        review = self._make_hourly_wage_review(
            part_time_status="unreviewed", do_review=False
        )

        with self.assertRaisesRegex(UserError, "Review and confirm.*part-time status"):
            review.action_review()

        self.assertEqual(review.state, "draft")

    def test_hourly_wage_basis_rejects_a_reviewed_non_part_time_contract(self):
        review = self._make_hourly_wage_review(
            part_time_status="not_part_time", do_review=False
        )

        with self.assertRaisesRegex(UserError, "only to a reviewed part-time"):
            review.action_review()

        self.assertEqual(review.state, "draft")

    def test_hourly_wage_basis_requires_a_positive_rate_and_contract_period(self):
        review_without_rate = self._make_hourly_wage_review(
            hourly_rate=0, do_review=False
        )
        with self.assertRaisesRegex(ValidationError, "positive hourly rate"):
            review_without_rate.action_review()
        self.assertEqual(review_without_rate.state, "draft")

        self._set_contract_dates(False)
        review_without_period = self._make_hourly_wage_review(do_review=False)
        with self.assertRaisesRegex(UserError, "contract start date"):
            review_without_period.action_review()
        self.assertEqual(review_without_period.state, "draft")

    def test_hourly_wage_review_blocks_confirmation_after_contract_period_changes(self):
        review = self._make_hourly_wage_review()
        self._set_contract_dates(date(2025, 1, 2))
        payslip = self._make_payslip(wage_review=review)

        with self.assertRaisesRegex(UserError, "contract period changed"):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")

    def test_unit_result_average_uses_all_twelve_months_and_snapshots_sources(self):
        rule = self._make_unit_result_rule()
        source_payslips = self._make_daily_wage_history(
            rule, self._daily_wage_periods(date(2025, 12, 1), 12)
        )
        review = self._make_unit_result_wage_review(
            self.event, rules=[rule], do_review=False
        )

        self.assertEqual(review.state, "draft")
        review.action_review()

        self.assertEqual(review.state, "reviewed")
        self.assertEqual(review.monthly_wage, 650_000)
        source_values = review.source_values
        self.assertEqual(source_values["observation_months"], 12)
        self.assertEqual(source_values["required_period_start"], "2025-12-01")
        self.assertEqual(source_values["required_period_end"], "2026-11-30")
        self.assertEqual(source_values["source_total"], 7_800_000)
        self.assertEqual(len(source_values["source_payslips"]), 12)
        self.assertEqual(source_values["mapped_salary_rules"][0]["id"], rule.id)
        self.assertEqual(
            source_values["source_payslips"][0]["payslip_id"], source_payslips[0].id
        )
        self.assertEqual(
            source_values["source_payslips"][0]["wage_lines"][0]["salary_rule_id"],
            rule.id,
        )

        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.monthly_wage, 650_000)
        self.assertEqual(snapshot.result_amount, 650_000)
        self.assertEqual(snapshot.wage_source_values, source_values)
        self._assert_event_reconciliation_matches_snapshot(
            self.event, self.assignment, payslip
        )

        rule.write({"name": "Renamed Unit Result History"})
        self.assertEqual(snapshot.wage_source_values, source_values)
        self.assertEqual(
            snapshot.wage_source_values["source_payslips"][0]["wage_lines"][0][
                "salary_rule_name"
            ],
            "Unit Result History",
        )

    def test_unit_result_average_blocks_short_contract_history(self):
        self._set_contract_dates(date(2026, 3, 1))
        rule = self._make_unit_result_rule()
        self._make_daily_wage_history(
            rule, self._daily_wage_periods(date(2026, 3, 1), 9)
        )
        review = self._make_unit_result_wage_review(
            self.event, rules=[rule], do_review=False
        )

        with self.assertRaisesRegex(UserError, "full 12 months are required"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_unit_result_average_blocks_absent_history(self):
        rule = self._make_unit_result_rule()
        review = self._make_unit_result_wage_review(
            self.event, rules=[rule], do_review=False
        )

        with self.assertRaisesRegex(UserError, "does not cover all 12 months"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_unit_result_average_blocks_missing_history_period(self):
        rule = self._make_unit_result_rule()
        periods = self._daily_wage_periods(date(2025, 12, 1), 12)
        del periods[5]
        self._make_daily_wage_history(rule, periods)
        review = self._make_unit_result_wage_review(
            self.event, rules=[rule], do_review=False
        )

        with self.assertRaisesRegex(UserError, "has a missing period"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_unit_result_manual_exception_requires_legal_review_provenance(self):
        review = self._make_unit_result_wage_review(
            self.event,
            source="manual",
            manual_monthly_wage=725_000,
            manual_period_start=date(2026, 3, 1),
            manual_period_end=date(2026, 11, 30),
            manual_reason=(
                "Only nine months of confirmed service history are available."
            ),
            manual_evidence="HR case THR-UNIT-2026-04.",
            legal_review_reference="Legal memo THR-UNIT-2026-04, section 2.",
            legal_reviewer=self.hr_user,
        )

        self.assertEqual(review.monthly_wage, 725_000)
        source_values = review.source_values
        self.assertEqual(source_values["source"], "manual_legal_exception")
        self.assertEqual(source_values["required_period_start"], "2025-12-01")
        self.assertEqual(source_values["required_period_end"], "2026-11-30")
        self.assertEqual(source_values["observed_period_start"], "2026-03-01")
        self.assertEqual(source_values["observed_period_end"], "2026-11-30")
        self.assertEqual(
            source_values["legal_review_reviewer_id"], self.hr_user.id
        )
        self.assertEqual(
            source_values["legal_review_reference"],
            "Legal memo THR-UNIT-2026-04, section 2.",
        )

        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(snapshot.wage_source_values, source_values)
        self.assertEqual(snapshot.wage_reviewed_by_id, self.hr_user)
        self.assertEqual(snapshot.result_amount, 725_000)

    def test_unit_result_manual_exception_blocks_without_legal_review(self):
        review = self._make_unit_result_wage_review(
            self.event,
            source="manual",
            manual_monthly_wage=725_000,
            manual_period_start=date(2026, 3, 1),
            manual_period_end=date(2026, 11, 30),
            manual_reason="Legacy payslips are unavailable.",
            manual_evidence="HR case THR-UNIT-2026-05.",
            legal_review_reference="",
            legal_reviewer=False,
            do_review=False,
        )

        with self.assertRaisesRegex(
            ValidationError, "legal review reference, and a named legal reviewer"
        ):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def _make_policy(
        self,
        name,
        source_type,
        monthly_thr_amount,
        *,
        contract=None,
        effective_from=date(2026, 1, 1),
        effective_to=False,
        state="reviewed",
        source_reference="",
    ):
        policy = self.env["l10n.id.payroll.thr.employer.policy"].with_user(
            self.hr_user
        ).create(
            {
                "name": name,
                "company_id": self.company.id,
                "contract_id": contract.id if contract else False,
                "source_type": source_type,
                "source_reference": source_reference,
                "effective_from": effective_from,
                "effective_to": effective_to,
                "monthly_thr_amount": monthly_thr_amount,
                "state": "draft",
            }
        )
        if state == "reviewed":
            policy.action_review()
        return policy

    def test_monthly_basis_excludes_allowances_when_method_says_without(self):
        self.env["l10n.id.payroll.fixed.allowance"].with_user(self.hr_user).create(
            {
                "name": "Monthly Fixed Transport",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 200_000,
            }
        )
        review = self._make_wage_review("monthly_without_allowances")

        self.assertEqual(review.monthly_wage, 10_000_000)
        self.assertFalse(review.source_values["fixed_allowances"])
        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        self.assertEqual(thr_line.total, 10_000_000)

    def test_monthly_basis_includes_reviewed_fixed_allowances(self):
        self.env.invalidate_all()
        Allowance = self.env["l10n.id.payroll.fixed.allowance"].with_user(self.hr_user)
        included = Allowance.create(
            {
                "name": "Monthly Fixed Housing",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 500_000,
            }
        )
        excluded = Allowance.create(
            {
                "name": "Optional Commuter Allowance",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 300_000,
            }
        )
        review = self._make_wage_review(
            "basic_plus_fixed_allowances",
            [included.id, excluded.id],
            mapping_reviewed=True,
        )

        self.assertEqual(review.monthly_wage, 10_800_000)
        source_lines = review.source_values["fixed_allowances"]
        self.assertEqual(
            [line["included"] for line in source_lines], [True, True]
        )
        self.assertEqual(source_lines[1]["id"], excluded.id)
        bonus_category = self.env["payroll.salary.rule.category"].with_company(
            self.company
        ).create(
            {"name": "THR Test Variable Bonus", "code": "THR_VARIABLE_BONUS"}
        )
        bonus_rule = self.env["payroll.salary.rule"].with_company(self.company).create(
            {
                "name": "Variable Bonus",
                "code": "THR_VARIABLE_BONUS",
                "category_id": bonus_category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 2000000",
            }
        )
        if "l10n_id_pph21_classification" in bonus_rule._fields:
            bonus_rule.l10n_id_pph21_classification = "taxable_income"
        self.structure.write({"rule_ids": [Command.link(bonus_rule.id)]})
        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        bonus_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == bonus_rule
        )
        self.assertEqual(thr_line.total, 10_800_000)
        self.assertEqual(bonus_line.total, 2_000_000)

    def test_basic_plus_fixed_allowances_requires_reviewed_mapping(self):
        self.env.invalidate_all()
        self.env["l10n.id.payroll.fixed.allowance"].with_user(self.hr_user).create(
            {
                "name": "Monthly Fixed Housing",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 500_000,
            }
        )
        self.env.invalidate_all()
        review = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        ).create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "wage_basis_method": "basic_plus_fixed_allowances",
            }
        )

        with self.assertRaises(UserError):
            review.action_review()

    def test_basic_plus_fixed_allowances_requires_complete_contract_mapping(self):
        self.env.invalidate_all()
        Allowance = self.env["l10n.id.payroll.fixed.allowance"].with_user(
            self.hr_user
        )
        included = Allowance.create(
            {
                "name": "Mapped Monthly Fixed Housing",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 500_000,
            }
        )
        Allowance.create(
            {
                "name": "Unmapped Monthly Fixed Transport",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 300_000,
            }
        )
        self.env.invalidate_all()
        review = self.env["l10n.id.payroll.thr.wage.review"].with_user(
            self.hr_user
        ).create(
            {
                "employee_id": self.employee.id,
                "contract_id": self.contract.id,
                "company_id": self.company.id,
                "wage_basis_method": "basic_plus_fixed_allowances",
                "included_fixed_allowance_ids": [Command.set([included.id])],
                "fixed_allowance_mapping_reviewed": True,
            }
        )

        with self.assertRaisesRegex(UserError, "Include every fixed allowance"):
            review.action_review()

        self.assertEqual(review.state, "draft")
        self.assertFalse(review.monthly_wage)

    def test_fixed_allowance_mapping_cannot_use_another_contract(self):
        self.env.invalidate_all()
        other_employee = self.env["hr.employee"].with_user(self.hr_user).create(
            {
                "name": "Other THR Wage Employee",
                "company_id": self.company.id,
            }
        )
        self.env.invalidate_all()
        allowance = self.env["l10n.id.payroll.fixed.allowance"].with_user(
            self.hr_user
        ).create(
            {
                "name": "Other Contract Housing",
                "version_id": other_employee.version_id.id,
                "amount_type": "fixed",
                "amount": 500_000,
            }
        )

        with self.assertRaises(ValidationError):
            self.env.invalidate_all()
            self.env["l10n.id.payroll.thr.wage.review"].with_user(
                self.hr_user
            ).create(
                {
                    "employee_id": self.employee.id,
                    "contract_id": self.contract.id,
                    "company_id": self.company.id,
                    "wage_basis_method": "basic_plus_fixed_allowances",
                    "included_fixed_allowance_ids": [Command.set([allowance.id])],
                    "fixed_allowance_mapping_reviewed": True,
                }
            )

    def test_effective_contract_policy_raises_amount_and_is_snapshotted(self):
        policy = self._make_policy(
            "Collective agreement THR floor",
            "collective_agreement",
            12_000_000,
            contract=self.contract,
            effective_from=date(2026, 12, 1),
            effective_to=date(2026, 12, 31),
            source_reference="PKB 2026 clause 18",
        )
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        snapshot = payslip.l10n_id_thr_snapshot_ids
        self.assertEqual(thr_line.total, 12_000_000)
        self.assertEqual(snapshot.policy_id, policy)
        self.assertEqual(snapshot.policy_source_reference, "PKB 2026 clause 18")
        self.assertEqual(snapshot.policy_version, "1")
        self.assertEqual(snapshot.policy_monthly_thr_amount, 12_000_000)
        self.assertEqual(snapshot.policy_reviewed_by_id, policy.reviewed_by_id)
        self.assertEqual(snapshot.policy_effective_to, date(2026, 12, 31))
        self.assertEqual(snapshot.result_amount, 12_000_000)

    def test_expired_effective_policy_is_not_applied(self):
        self._make_policy(
            "Expired employer policy",
            "company_regulation",
            12_000_000,
            effective_from=date(2025, 1, 1),
            effective_to=date(2026, 1, 1),
            source_reference="Company regulation 2025 clause 6",
        )

        payslip = self._make_payslip()
        payslip.action_payslip_done()

        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        self.assertEqual(thr_line.total, 10_000_000)
        self.assertEqual(payslip.l10n_id_thr_snapshot_ids.policy_id, self.policy)

    def test_unreviewed_contract_policy_blocks_calculation(self):
        self._make_policy(
            "Unreviewed contract policy",
            "employment_contract",
            12_000_000,
            contract=self.contract,
            source_reference="Contract clause 5",
            state="draft",
        )

        with self.assertRaises(UserError):
            self._make_payslip().action_payslip_done()

    def test_conflicting_effective_policies_block_calculation(self):
        for name in ("Collective agreement A", "Collective agreement B"):
            self._make_policy(
                name,
                "collective_agreement",
                12_000_000,
                contract=self.contract,
                source_reference=f"{name} clause 4",
            )

        with self.assertRaises(UserError):
            self._make_payslip().action_payslip_done()

    def test_no_effective_policy_blocks_calculation(self):
        self.policy.action_archive()

        with self.assertRaises(UserError):
            self._make_payslip().action_payslip_done()

    def test_payroll_user_cannot_read_another_company_policy(self):
        other_company = self.env["res.company"].create(
            {"name": "Other THR Policy Company"}
        )
        other_hr_user = new_test_user(
            self.env,
            login="thr_other_company_hr_manager",
            groups="hr.group_hr_manager,payroll.group_payroll_user",
            company_id=other_company.id,
            company_ids=[Command.set([other_company.id])],
        )
        other_policy = self.env[
            "l10n.id.payroll.thr.employer.policy"
        ].with_user(other_hr_user).create(
            {
                "name": "Other company statutory THR policy",
                "company_id": other_company.id,
                "source_type": "statutory_only",
                "effective_from": date(2026, 1, 1),
            }
        )
        other_policy.action_review()
        user = new_test_user(
            self.env,
            login="thr_single_company_policy_user",
            groups="payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.env.invalidate_all()
        policy_model = self.env["l10n.id.payroll.thr.employer.policy"].with_user(
            user
        ).with_context(allowed_company_ids=[self.company.id])

        self.assertFalse(policy_model.search([("id", "=", other_policy.id)]))
        with self.assertRaises(AccessError):
            policy_model.browse(other_policy.id).read(["monthly_thr_amount"])

    def test_2027_occurrence_requires_reviewed_annual_kemnaker_guidance(self):
        event = self.env["l10n.id.payroll.thr.event"].create(
            {
                "name": "THR 2027 Guidance Gate",
                "holiday_year": 2027,
                "event_date": date(2027, 3, 31),
            }
        )
        event.write({"review_evidence": "Reviewed occurrence date and payment plan."})

        with self.assertRaisesRegex(ValidationError, "current annual THR guidance"):
            event.action_review()

        event.write(
            {
                "annual_guidance_reference": "Unverified example circular",
                "annual_guidance_url": "https://example.com/thr-2027",
                "review_evidence": "Reviewed occurrence date and payment plan.",
            }
        )
        with self.assertRaisesRegex(ValidationError, "current annual THR guidance"):
            event.action_review()

        event.write(
            {
                "annual_guidance_reference": "Synthetic Kemnaker 2027 circular fixture",
                "annual_guidance_url": (
                    "https://jdih.kemnaker.go.id/peraturan/detail/2027-thr-guidance"
                ),
                "review_evidence": "Synthetic fixture for host validation.",
            }
        )
        event.action_review()
        self.assertEqual(event.state, "reviewed")

        revision = event.revision
        event.write({"annual_guidance_reference": "Updated synthetic fixture"})
        self.assertEqual(event.state, "draft")
        self.assertEqual(event.revision, revision + 1)
