from datetime import date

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
        with Form(
            self.env["l10n.id.payroll.thr.event"].with_company(self.company)
        ) as event_form:
            event_form.name = "THR Test Holiday"
            event_form.event_date = date(2026, 12, 25)
            event = event_form.save()
        self.event = event

        with Form(
            self.env["l10n.id.payroll.thr.wage.review"].with_company(self.company)
        ) as review_form:
            review_form.employee_id = self.employee
            review_form.contract_id = self.contract
            review_form.monthly_wage = 12_000_000
            review = review_form.save()
        review.action_review()
        self.wage_review = review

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

    def _make_payslip(self, event=None, correction_of=None, correction_reason=None):
        event = event or self.event
        values = {
            "name": "THR December 2026",
            "employee_id": self.employee.id,
            "contract_id": self.contract.id,
            "struct_id": self.structure.id,
            "company_id": self.company.id,
            "date_from": date(2026, 12, 1),
            "date_to": date(2026, 12, 31),
            "l10n_id_thr_event_id": event.id,
            "l10n_id_thr_wage_review_id": self.wage_review.id,
        }
        if correction_of:
            values.update(
                {
                    "l10n_id_thr_correction_of_id": correction_of.id,
                    "l10n_id_thr_correction_reason": correction_reason,
                }
            )
        return self.env["payroll.payslip"].with_company(self.company).create(values)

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
        self.assertEqual(snapshot.event_date, self.event.event_date)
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

    def test_confirmed_inputs_and_snapshot_ignore_later_source_edits(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()
        snapshot = payslip.l10n_id_thr_snapshot_ids

        self.event.write(
            {"name": "Changed Holiday Name", "event_date": date(2027, 1, 1)}
        )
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
        self.assertEqual(snapshot.monthly_wage, 12_000_000)
        self.assertEqual(snapshot.result_amount, 12_000_000)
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
