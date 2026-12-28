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
                "wage": 10_000_000,
            }
        )
        with Form(
            self.env["l10n.id.payroll.thr.event"].with_company(self.company)
        ) as event_form:
            event_form.name = "THR Test Holiday"
            event_form.event_date = date(2026, 12, 25)
            event = event_form.save()
        self.event = event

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

    def _make_payslip(self, event=None, wage_review=None):
        event = event or self.event
        wage_review = wage_review or self.wage_review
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
                "l10n_id_thr_wage_review_id": wage_review.id,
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
        self.assertEqual(thr_line.total, 10_000_000)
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
        self.assertEqual(snapshot.monthly_wage, 10_000_000)
        self.assertEqual(snapshot.wage_basis_method, "monthly_without_allowances")
        self.assertEqual(snapshot.wage_source_values["basic_wage"], 10_000_000)
        self.assertEqual(snapshot.policy_id, self.policy)
        self.assertEqual(snapshot.policy_source_type, "statutory_only")
        self.assertEqual(snapshot.policy_version, "1")
        self.assertEqual(snapshot.policy_reviewed_by_id, self.policy.reviewed_by_id)
        self.assertEqual(snapshot.wage_reviewed_by_id, self.wage_review.reviewed_by_id)
        self.assertGreaterEqual(snapshot.completed_service_months, 12)
        self.assertEqual(snapshot.result_amount, 10_000_000)
        self.assertEqual(snapshot.formula_version, "thr-monthly-v2")

        with self.assertRaises(UserError):
            snapshot.write({"result_amount": 1})
        with self.assertRaises(UserError):
            self.policy.write({"monthly_thr_amount": 12_000_000})

    def test_second_active_payslip_for_employee_and_event_is_rejected(self):
        payslip = self._make_payslip()
        payslip.action_payslip_done()

        with self.assertRaises(ValidationError):
            self._make_payslip()

    def test_less_than_twelve_completed_service_months_cannot_be_confirmed(self):
        self.contract.write({"contract_date_start": date(2026, 1, 1)})
        payslip = self._make_payslip()

        with self.assertRaises(UserError):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)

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
            with Form(review_model) as form:
                form.employee_id = self.employee.with_user(user)
                form.contract_id = self.contract.with_user(user)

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

    def test_monthly_basis_includes_only_mapped_fixed_allowances(self):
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
            [included.id],
            mapping_reviewed=True,
        )

        self.assertEqual(review.monthly_wage, 10_500_000)
        source_lines = review.source_values["fixed_allowances"]
        self.assertEqual(
            [line["included"] for line in source_lines], [True, False]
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
        self.structure.write({"rule_ids": [Command.link(bonus_rule.id)]})
        payslip = self._make_payslip(wage_review=review)
        payslip.action_payslip_done()
        thr_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.l10n_id_thr_result_kind == "thr_amount"
        )
        bonus_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == bonus_rule
        )
        self.assertEqual(thr_line.total, 10_500_000)
        self.assertEqual(bonus_line.total, 2_000_000)

    def test_basic_plus_fixed_allowances_requires_reviewed_mapping(self):
        self.env["l10n.id.payroll.fixed.allowance"].with_user(self.hr_user).create(
            {
                "name": "Monthly Fixed Housing",
                "version_id": self.contract.id,
                "amount_type": "fixed",
                "amount": 500_000,
            }
        )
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

    def test_fixed_allowance_mapping_cannot_use_another_contract(self):
        other_employee = self.env["hr.employee"].with_user(self.hr_user).create(
            {
                "name": "Other THR Wage Employee",
                "company_id": self.company.id,
            }
        )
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
