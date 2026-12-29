from datetime import date, timedelta

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21ThrBridge(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def setUp(self):
        super().setUp()
        self.company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        self.company.sudo().currency_id = idr
        self.hr_user = new_test_user(
            self.env,
            login="pph21_thr_bridge_hr_manager",
            groups="hr.group_hr_manager,payroll.group_payroll_user",
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.pph_user = new_test_user(
            self.env,
            login="pph21_thr_bridge_tax_officer",
            groups=(
                "l10n_id_payroll_pph21.group_pph21_user,"
                "payroll.group_payroll_manager,hr.group_hr_manager"
            ),
            company_id=self.company.id,
            company_ids=[Command.set([self.company.id])],
        )
        self.employer = self.env[
            "l10n.id.payroll.pph21.employer"
        ].with_user(self.pph_user).create(
            {
                "name": "PPh 21 THR Bridge Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set([self.pph_user.id])],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].with_user(
            self.pph_user
        ).create(
            {
                "employer_id": self.employer.id,
                "company_id": self.company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        self.pph_rule = self.env.ref(
            "l10n_id_payroll_pph21.salary_rule_pph21_withholding"
        )
        self.thr_rule = self.env.ref("l10n_id_payroll_thr.salary_rule_thr")
        self.case_number = 0
        self.event_number = 0
        self.policy = self.env[
            "l10n.id.payroll.thr.employer.policy"
        ].with_user(self.hr_user).create(
            {
                "name": "THR bridge statutory policy",
                "company_id": self.company.id,
                "source_type": "statutory_only",
                "effective_from": date(2025, 1, 1),
                "monthly_thr_amount": 0,
            }
        )
        self.policy.action_review()

    def _make_event(self, event_date):
        self.event_number += 1
        event_model = self.env["l10n.id.payroll.thr.event"].with_user(self.hr_user)
        with Form(event_model.with_company(self.company)) as event_form:
            event_form.name = f"THR Integration Holiday {self.event_number}"
            event_form.holiday_year = event_date.year
            event_form.event_date = event_date
            event_form.payment_deadline = event_date - timedelta(days=7)
            event_form.review_evidence = "HR verified this holiday occurrence."
            event = event_form.save()
        event.action_review()
        return event

    def _make_case(
        self,
        employee_category="permanent",
        payment_date=date(2026, 2, 28),
        tax_subject_end_date=date(2026, 12, 31),
        contract_end_date=False,
        departure_date=False,
        event_date=date(2026, 3, 1),
    ):
        self.case_number += 1
        case_number = self.case_number
        employee = self.env["hr.employee"].with_company(self.company).create(
            {
                "name": f"THR Bridge Employee {case_number}",
                "company_id": self.company.id,
            }
        )
        contract = employee.version_id
        contract_values = {
            "date_version": date(2025, 1, 1),
            "contract_date_start": date(2025, 1, 1),
            "contract_date_end": contract_end_date,
            "fixed_term": bool(contract_end_date and not departure_date),
            "wage": 10_000_000,
        }
        if departure_date:
            contract.write(
                {
                    "date_version": date(2025, 1, 1),
                    "contract_date_start": date(2025, 1, 1),
                }
            )
            departure = self.env["hr.employee.departure"].create(
                {
                    "employee_id": employee.id,
                    "departure_reason_id": self.env.ref("hr.departure_resigned").id,
                    "dismissal_date": departure_date,
                }
            )
            contract_values["departure_id"] = departure.id
        contract.write(contract_values)
        profile = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ].with_user(self.pph_user).create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "tax_subject_start_date": date(2026, 1, 1),
                "tax_subject_end_date": tax_subject_end_date,
                "employee_category": employee_category,
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": f"000000000000{case_number:04d}",
            }
        )
        event = self._make_event(event_date)
        with Form(
            self.env["l10n.id.payroll.thr.wage.review"]
            .with_user(self.hr_user)
            .with_company(self.company)
        ) as review_form:
            review_form.employee_id = employee
            review_form.contract_id = contract
            review_form.wage_basis_method = "monthly_without_allowances"
            wage_review = review_form.save()
        wage_review.action_review()
        with Form(
            self.env["l10n.id.payroll.thr.assignment"]
            .with_user(self.hr_user)
            .with_company(self.company)
        ) as assignment_form:
            assignment_form.event_id = event
            assignment_form.employee_id = employee
            assignment_form.assignment_evidence = "HR verified the worker assignment."
            assignment = assignment_form.save()
        assignment.action_review()

        category = self.env["payroll.salary.rule.category"].with_user(
            self.pph_user
        ).with_company(self.company).create(
            {
                "name": f"THR Bridge Basic {case_number}",
                "code": f"THRBR{case_number}B",
            }
        )
        income_rule = self.env["payroll.salary.rule"].with_user(
            self.pph_user
        ).with_company(self.company).create(
            {
                "name": f"THR Bridge Basic Pay {case_number}",
                "code": f"THRBR{case_number}PAY",
                "sequence": 10,
                "category_id": category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 10000000",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        regular_structure = self.env["payroll.structure"].with_user(
            self.pph_user
        ).with_company(self.company).create(
            {
                "name": f"THR Bridge Regular Structure {case_number}",
                "code": f"THRBR{case_number}REG",
                "company_id": self.company.id,
                "rule_ids": [Command.set([income_rule.id, self.pph_rule.id])],
            }
        )
        thr_structure = self.env["payroll.structure"].with_user(
            self.pph_user
        ).with_company(self.company).create(
            {
                "name": f"THR Bridge THR Structure {case_number}",
                "code": f"THRBR{case_number}THR",
                "company_id": self.company.id,
                "rule_ids": [Command.set([self.thr_rule.id, self.pph_rule.id])],
            }
        )
        contract.write({"payroll_struct_id": regular_structure.id})
        return {
            "employee": employee,
            "contract": contract,
            "profile": profile,
            "event": event,
            "policy": self.policy,
            "wage_review": wage_review,
            "assignment": assignment,
            "income_rule": income_rule,
            "regular_structure": regular_structure,
            "thr_structure": thr_structure,
            "payment_date": payment_date,
        }

    def _make_payslip(
        self,
        case,
        is_thr=False,
        payment_method="monthly",
        correction_of=None,
        correction_reason=None,
    ):
        payment_date = case["payment_date"]
        period_start = (
            case["event"].event_date.replace(day=1)
            if is_thr
            else payment_date.replace(day=1)
        )
        period_end = period_start + relativedelta(months=1, days=-1)
        values = {
            "name": "THR bridge test payslip",
            "employee_id": case["employee"].id,
            "contract_id": case["contract"].id,
            "struct_id": (
                case["thr_structure"].id
                if is_thr
                else case["regular_structure"].id
            ),
            "company_id": self.company.id,
            "date_from": period_start,
            "date_to": period_end,
            "l10n_id_pph21_payment_date": payment_date,
            "l10n_id_pph21_payment_method": payment_method,
        }
        if is_thr:
            values.update(
                {
                    "l10n_id_thr_event_id": case["event"].id,
                    "l10n_id_thr_assignment_id": case["assignment"].id,
                    "l10n_id_thr_wage_review_id": case["wage_review"].id,
                }
            )
        if correction_of:
            values.update(
                {
                    "l10n_id_thr_correction_of_id": correction_of.id,
                    "l10n_id_thr_correction_reason": correction_reason,
                }
            )
        return self.env["payroll.payslip"].with_user(self.pph_user).with_company(
            self.company
        ).create(values)

    def _confirm(self, payslip):
        payslip.action_payslip_done()
        return payslip.l10n_id_pph21_snapshot_ids

    def _review_monthly_nonpermanent_thr(self, classification="taxable_income"):
        classification = self.env[
            "l10n.id.payroll.pph21.thr.classification"
        ].with_user(self.pph_user).create(
            {
                "employer_id": self.employer.id,
                "classification": classification,
                "effective_from": date(2026, 1, 1),
                "effective_to": date(2026, 12, 31),
                "review_evidence": "Tax officer approved monthly non-permanent THR treatment.",
            }
        )
        classification.action_review()
        return classification

    def _expected_monthly_tax(self, case, taxable_gross):
        version = self.env[
            "l10n.id.payroll.pph21.statutory.year"
        ].with_user(self.pph_user)._get_active_version(2026)
        category = {
            "TK/0": "a",
            "TK/1": "a",
            "K/0": "a",
            "TK/2": "b",
            "TK/3": "b",
            "K/1": "b",
            "K/2": "b",
            "K/3": "c",
        }[case["profile"].ptkp_code]
        rate = version._get_ter_rate("monthly", category, taxable_gross)
        return self.company.currency_id.round(
            taxable_gross * rate / 100 * case["profile"].withholding_multiplier
        )

    def test_bridge_auto_installs_only_with_thr_and_pph21(self):
        module = self.env["ir.module.module"].search(
            [("name", "=", "l10n_id_payroll_pph21_thr")], limit=1
        )
        self.assertEqual(module.state, "installed")
        self.assertTrue(module.auto_install)
        self.assertEqual(
            set(module.dependencies_id.mapped("name")),
            {"l10n_id_payroll_thr", "l10n_id_payroll_pph21"},
        )

    def test_permanent_monthly_delta_is_independent_of_confirmation_order(self):
        self.thr_rule.code = "CUSTOM_THR_RESULT"
        ordinary_first = self._make_case()
        ordinary = self._make_payslip(ordinary_first)
        ordinary_snapshot = self._confirm(ordinary)
        thr = self._make_payslip(ordinary_first, is_thr=True)
        thr_snapshot = self._confirm(thr)

        thr_first = self._make_case()
        first_thr = self._make_payslip(thr_first, is_thr=True)
        first_thr_snapshot = self._confirm(first_thr)
        later_ordinary = self._make_payslip(thr_first)
        later_ordinary_snapshot = self._confirm(later_ordinary)

        expected_total = self._expected_monthly_tax(ordinary_first, 20_000_000)
        self.assertEqual(
            ordinary_snapshot.withholding_amount + thr_snapshot.withholding_amount,
            expected_total,
        )
        self.assertEqual(
            first_thr_snapshot.withholding_amount
            + later_ordinary_snapshot.withholding_amount,
            expected_total,
        )
        self.assertEqual(thr_snapshot.tax_period, date(2026, 2, 1))
        self.assertEqual(thr.l10n_id_pph21_payment_date, date(2026, 2, 28))
        self.assertEqual(ordinary_first["event"].event_date, date(2026, 3, 1))

        thr_source = thr_snapshot.source_line_ids.filtered(
            lambda line: line.source_kind == "thr_result"
        )
        self.assertEqual(len(thr_source), 1)
        self.assertEqual(thr_source.thr_result_kind, "thr_amount")
        self.assertEqual(thr_source.rule_code, "CUSTOM_THR_RESULT")
        self.assertEqual(thr_source.thr_source_company_id, self.company)
        self.assertEqual(thr_source.thr_event_reference, ordinary_first["event"].id)
        self.assertEqual(thr_source.thr_payslip_reference, thr.id)
        self.assertEqual(
            thr_source.thr_snapshot_reference, thr.l10n_id_thr_snapshot_ids.id
        )
        self.assertEqual(thr_source.amount, thr.l10n_id_thr_snapshot_ids.result_amount)
        self.assertEqual(
            first_thr_snapshot.thr_source_values[0]["thr_snapshot_reference"],
            first_thr.l10n_id_thr_snapshot_ids.id,
        )
        self.assertEqual(
            later_ordinary_snapshot.thr_source_values[0]["thr_event_reference"],
            thr_first["event"].id,
        )

    def test_monthly_nonpermanent_thr_requires_reviewed_classification(self):
        case = self._make_case(employee_category="non_permanent")
        payslip = self._make_payslip(case, is_thr=True)
        with self.assertRaisesRegex(UserError, "Review the PPh 21 taxable classification"):
            payslip.action_payslip_done()
        self.assertFalse(payslip.l10n_id_thr_snapshot_ids)
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)

        classification = self._review_monthly_nonpermanent_thr()
        reviewed_case = self._make_case(employee_category="non_permanent")
        reviewed_thr = self._make_payslip(reviewed_case, is_thr=True)
        reviewed_snapshot = self._confirm(reviewed_thr)
        self.assertEqual(reviewed_snapshot.employee_category, "non_permanent")
        source_line = reviewed_snapshot.source_line_ids.filtered(
            lambda line: line.source_kind == "thr_result"
        )
        self.assertEqual(source_line.classification, classification.classification)
        self.assertEqual(source_line.thr_snapshot_reference, reviewed_thr.l10n_id_thr_snapshot_ids.id)

    def test_non_taxable_classification_blocks_monthly_nonpermanent_thr(self):
        self._review_monthly_nonpermanent_thr(
            classification="non_taxable_income"
        )
        case = self._make_case(employee_category="non_permanent")
        thr = self._make_payslip(case, is_thr=True)
        with self.assertRaisesRegex(UserError, "must be reviewed as taxable income"):
            thr.action_payslip_done()
        self.assertFalse(thr.l10n_id_thr_snapshot_ids)
        self.assertFalse(thr.l10n_id_pph21_snapshot_ids)

    def test_monthly_nonpermanent_thr_uses_same_period_delta(self):
        self._review_monthly_nonpermanent_thr()
        case = self._make_case(employee_category="non_permanent")
        thr = self._make_payslip(case, is_thr=True)
        thr_snapshot = self._confirm(thr)
        ordinary = self._make_payslip(case)
        ordinary_snapshot = self._confirm(ordinary)
        self.assertEqual(
            thr_snapshot.withholding_amount + ordinary_snapshot.withholding_amount,
            self._expected_monthly_tax(case, 20_000_000),
        )
        self.assertEqual(len(ordinary_snapshot.thr_source_values), 1)

    def test_canceled_thr_is_excluded_and_replacement_source_is_frozen(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case()
        ordinary = self._make_payslip(case)
        ordinary_snapshot = self._confirm(ordinary)
        original = self._make_payslip(case, is_thr=True)
        original_pph_snapshot = self._confirm(original)
        original_thr_snapshot = original.l10n_id_thr_snapshot_ids
        original.l10n_id_thr_correction_reason = "Correct the THR wage basis."
        original.action_payslip_cancel()

        replacement = self._make_payslip(
            case,
            is_thr=True,
            correction_of=original,
            correction_reason="Replace the canceled THR payslip.",
        )
        replacement_snapshot = self._confirm(replacement)

        self.assertEqual(original.state, "cancel")
        self.assertEqual(len(original_pph_snapshot), 1)
        self.assertEqual(len(original_thr_snapshot), 1)
        self.assertEqual(replacement.l10n_id_thr_correction_of_id, original)
        self.assertEqual(
            replacement.l10n_id_thr_correction_snapshot_id, original_thr_snapshot
        )
        source_line = replacement_snapshot.source_line_ids.filtered(
            lambda line: line.source_kind == "thr_result"
        )
        self.assertEqual(source_line.thr_payslip_reference, replacement.id)
        self.assertEqual(
            source_line.thr_snapshot_reference, replacement.l10n_id_thr_snapshot_ids.id
        )
        self.assertEqual(
            ordinary_snapshot.withholding_amount
            + replacement_snapshot.withholding_amount,
            self._expected_monthly_tax(case, 20_000_000),
        )

    def test_final_period_includes_prior_thr_without_a_second_final_snapshot(self):
        case = self._make_case(
            payment_date=date(2026, 12, 15),
            event_date=date(2026, 12, 22),
        )
        thr = self._make_payslip(case, is_thr=True)
        thr_snapshot = self._confirm(thr)
        self.assertEqual(thr_snapshot.calculation_method, "monthly_ter")

        final_payslip = self._make_payslip(case)
        final_snapshot = self._confirm(final_payslip)
        self.assertEqual(final_snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(final_snapshot.annual_taxable_gross, 20_000_000)
        self.assertEqual(
            final_snapshot.prior_withholding_amount, thr_snapshot.withholding_amount
        )
        self.assertEqual(len(final_snapshot.thr_source_values), 1)
        active_final_snapshots = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].with_user(self.pph_user).search(
            [
                ("employee_id", "=", case["employee"].id),
                ("employer_id", "=", self.employer.id),
                ("tax_year", "=", 2026),
                ("calculation_method", "=", "final_reconciliation"),
                ("payslip_id.state", "=", "done"),
            ]
        )
        self.assertEqual(len(active_final_snapshots), 1)

    def test_final_period_reconciliation_includes_thr_before_part_year_termination(self):
        case = self._make_case(
            payment_date=date(2026, 2, 15),
            tax_subject_end_date=date(2026, 4, 30),
            contract_end_date=date(2026, 4, 30),
            departure_date=date(2026, 4, 30),
            event_date=date(2026, 2, 22),
        )
        thr = self._make_payslip(case, is_thr=True)
        thr_snapshot = self._confirm(thr)

        case["payment_date"] = date(2026, 4, 30)
        final_payslip = self._make_payslip(case)
        final_snapshot = self._confirm(final_payslip)

        self.assertEqual(final_snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(final_snapshot.annual_taxable_gross, 20_000_000)
        self.assertEqual(
            final_snapshot.prior_withholding_amount, thr_snapshot.withholding_amount
        )
        self.assertEqual(len(final_snapshot.thr_source_values), 1)

    def test_final_replacement_keeps_thr_source_provenance(self):
        case = self._make_case(
            payment_date=date(2026, 12, 15),
            event_date=date(2026, 12, 22),
        )
        thr = self._make_payslip(case, is_thr=True)
        self._confirm(thr)

        final_payslip = self._make_payslip(case)
        original_final_snapshot = self._confirm(final_payslip)
        self.assertEqual(len(original_final_snapshot.thr_source_values), 1)

        final_payslip.refund_sheet()
        action = final_payslip.action_l10n_id_pph21_create_replacement()
        self.env.invalidate_all()
        replacement = self.env["payroll.payslip"].with_user(self.pph_user).browse(
            action["res_id"]
        )
        replacement.write(
            {
                "l10n_id_pph21_payment_date": case["payment_date"],
                "l10n_id_pph21_payment_method": "monthly",
                "l10n_id_pph21_recalculation_reason": (
                    "Recalculate the final period with the validated THR source."
                ),
            }
        )
        self.assertEqual(replacement.company_id, self.company)
        self.assertEqual(replacement.l10n_id_pph21_payment_date, case["payment_date"])
        self.assertEqual(
            self.env[
                "l10n.id.payroll.pph21.employer.mapping"
            ].with_user(self.pph_user)._resolve_for_period(
                self.company, case["payment_date"], case["payment_date"]
            ).company_id,
            self.company,
        )
        replacement_snapshot = self._confirm(replacement)

        self.assertEqual(
            replacement_snapshot.calculation_method, "final_reconciliation"
        )
        self.assertEqual(
            replacement_snapshot.recalculation_of_snapshot_id,
            original_final_snapshot,
        )
        self.assertEqual(
            replacement_snapshot.prior_withholding_amount,
            original_final_snapshot.prior_withholding_amount,
        )
        self.assertEqual(len(replacement_snapshot.thr_source_values), 1)
        thr_source = replacement_snapshot.thr_source_values[0]
        self.assertEqual(thr_source["thr_payslip_reference"], thr.id)
        self.assertEqual(
            thr_source["thr_snapshot_reference"], thr.l10n_id_thr_snapshot_ids.id
        )
        active_final_snapshots = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].with_user(self.pph_user).search(
            [
                ("employee_id", "=", case["employee"].id),
                ("employer_id", "=", self.employer.id),
                ("tax_year", "=", 2026),
                ("calculation_method", "=", "final_reconciliation"),
            ]
        ).filtered(
            lambda snapshot: (
                snapshot.payslip_id.state == "done"
                and not snapshot.payslip_id.credit_note
                and (
                    not snapshot.payslip_id.refunded_id
                    or snapshot.payslip_id.refunded_id.state != "done"
                )
            )
        )
        self.assertEqual(len(active_final_snapshots), 1)

    def test_late_thr_source_after_final_snapshot_is_blocked(self):
        case = self._make_case(
            payment_date=date(2026, 12, 15),
            event_date=date(2026, 12, 22),
        )
        final_payslip = self._make_payslip(case)
        final_snapshot = self._confirm(final_payslip)
        self.assertEqual(final_snapshot.calculation_method, "final_reconciliation")

        late_thr = self._make_payslip(case, is_thr=True)
        with self.assertRaisesRegex(UserError, "A final PPh 21"):
            late_thr.action_payslip_done()

    def test_base_thr_remains_usable_without_a_pph_result_rule(self):
        case = self._make_case()
        structure = self.env["payroll.structure"].with_company(self.company).create(
            {
                "name": "THR Only Bridge Independence Structure",
                "code": f"THRONLY{case['employee'].id}",
                "company_id": self.company.id,
                "rule_ids": [Command.set([self.thr_rule.id])],
            }
        )
        payslip = self._make_payslip(case, is_thr=True)
        payslip.struct_id = structure
        payslip.action_payslip_done()
        self.assertEqual(payslip.state, "done")
        self.assertEqual(payslip.l10n_id_thr_snapshot_ids.result_amount, 10_000_000)
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)

    def test_nonmonthly_and_post_termination_thr_paths_are_blocked(self):
        daily_case = self._make_case(employee_category="non_permanent")
        daily_thr = self._make_payslip(
            daily_case, is_thr=True, payment_method="daily"
        )
        with self.assertRaisesRegex(UserError, "non-monthly non-permanent workers"):
            daily_thr.action_payslip_done()
        self.assertFalse(daily_thr.l10n_id_pph21_snapshot_ids)

        former_case = self._make_case(
            departure_date=date(2026, 2, 20),
            tax_subject_end_date=date(2026, 2, 20),
            payment_date=date(2026, 2, 25),
            event_date=date(2026, 3, 1),
        )
        former_thr = self._make_payslip(former_case, is_thr=True)
        with self.assertRaisesRegex(UserError, "former-employee tax treatment"):
            former_thr.action_payslip_done()
        self.assertFalse(former_thr.l10n_id_thr_snapshot_ids)
