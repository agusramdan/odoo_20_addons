from datetime import date, timedelta

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21Bridges(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def setUp(self):
        super().setUp()
        self.company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        self.company.sudo().currency_id = idr
        self.pph_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_pph21_withholding"
        )

    def _make_employee(self, name, contract_start, wage=10_000_000):
        employee = self.env["hr.employee"].with_company(self.company).create(
            {"name": name, "company_id": self.company.id}
        )
        contract = employee.version_id
        contract.write(
            {
                "date_version": contract_start,
                "contract_date_start": contract_start,
                "wage": wage,
            }
        )
        return employee, contract

    def _make_pph_context(self, employee, tax_year, category="permanent"):
        with Form(
            self.env["l10n.id.payroll.pph21.employee.profile"].with_company(
                self.company
            )
        ) as profile_form:
            profile_form.employee_id = employee
            profile_form.tax_year = tax_year
            profile_form.tax_subject_start_date = date(tax_year, 1, 1)
            profile_form.tax_subject_end_date = date(tax_year, 12, 31)
            profile_form.employee_category = category
            profile_form.ptkp_code = "TK/0"
            profile_form.ptkp_review_state = "reviewed"
            profile_form.residency_scope = "domestic_resident"
            profile_form.tax_id_state = "no_valid_tax_id"
        profile = profile_form.save()
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": f"PPh 21 Bridge Employer {tax_year}",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": self.company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(tax_year, 1, 1),
                "date_end": date(tax_year, 12, 31),
            }
        )
        return profile, employer

    def _make_taxable_rule(self, code, amount=10_000_000):
        category = self.env["payroll.salary.rule.category"].with_company(
            self.company
        ).create({"name": f"{code} taxable income", "code": f"{code}_CAT"})
        return self.env["payroll.salary.rule"].with_company(self.company).create(
            {
                "name": f"{code} taxable income",
                "code": code,
                "sequence": 10,
                "category_id": category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": f"result = {amount}",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )

    def _make_structure(self, code, rules):
        return self.env["payroll.structure"].with_company(self.company).create(
            {
                "name": f"{code} Structure",
                "code": code,
                "company_id": self.company.id,
                "rule_ids": [Command.set([rule.id for rule in rules])],
            }
        )

    def _make_payslip(
        self,
        employee,
        contract,
        structure,
        date_from,
        date_to,
        payment_date,
        **extra_values,
    ):
        payslip_model = self.env["payroll.payslip"].with_company(
            self.company
        ).with_context(
            default_employee_id=employee.id,
            default_contract_id=contract.id,
            default_struct_id=structure.id,
            default_date_from=date_from,
            default_date_to=date_to,
        )
        with Form(payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = payment_date
            payslip_form.l10n_id_pph21_payment_method = "monthly"
        payslip = payslip_form.save()
        if extra_values:
            payslip.write(extra_values)
        return payslip

    def test_bpjs_kesehatan_result_is_classified_and_reviewed_in_its_tax_period(self):
        employee, contract = self._make_employee(
            "BPJS Kesehatan PPh Bridge Employee", date(2026, 12, 1)
        )
        workplace = self.env["hr.work.location"].with_company(self.company).create(
            {
                "name": "BPJS Kesehatan PPh Bridge Workplace",
                "company_id": self.company.id,
            }
        )
        contract.work_location_id = workplace
        contract.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(self.company).create(
            {
                "company_id": self.company.id,
                "work_location_id": workplace.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        with Form(
            self.env["l10n.id.bpjs.kes.participation"].with_company(self.company)
        ) as participation_form:
            participation_form.employee_id = employee
            participation_form.company_id = self.company
            participation_form.status = "applicable"
            participation_form.date_start = date(2026, 12, 1)
            participation_form.date_end = date(2026, 12, 31)
        floor_policy_model = self.env[
            "l10n.id.bpjs.kes.floor.policy"
        ].with_company(self.company)
        floor_policy = floor_policy_model.search(
            [
                ("company_id", "=", self.company.id),
                ("date_start", "<=", date(2026, 12, 31)),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", date(2026, 12, 1)),
            ],
            limit=1,
        )
        if not floor_policy:
            with Form(floor_policy_model) as policy_form:
                policy_form.company_id = self.company
                policy_form.floor_type = "regional"
                policy_form.date_start = date(2026, 12, 1)
                policy_form.date_end = date(2026, 12, 31)

        self._make_pph_context(employee, 2027)
        income_rule = self._make_taxable_rule("BRIDGE_KES_INCOME")
        bpjs_rules = [
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"),
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"),
        ]
        structure = self._make_structure(
            "BRIDGE_KES", [income_rule, *bpjs_rules, self.pph_rule]
        )
        payslip = self._make_payslip(
            employee,
            contract,
            structure,
            date(2026, 12, 1),
            date(2026, 12, 31),
            date(2027, 1, 15),
            l10n_id_bpjs_kes_reporting_month=date(2027, 1, 1),
        )

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph21_snapshot_ids
        employer_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "standard_employer"
        )
        employee_source = snapshot.source_line_ids.filtered(
            lambda line: line.bpjs_result_kind == "standard_employee"
        )
        self.assertEqual(snapshot.tax_period, date(2027, 1, 1))
        self.assertEqual(snapshot.taxable_gross, 10_400_000)
        self.assertEqual(employer_source.classification, "taxable_income")
        self.assertEqual(employer_source.amount, 400_000)
        self.assertEqual(employer_source.bpjs_reporting_month, date(2027, 1, 1))
        self.assertEqual(employee_source.classification, "outside_pph21")
        self.assertEqual(employee_source.amount, -100_000)

    def test_bpjs_ketenagakerjaan_results_keep_semantic_tax_classification(self):
        employee, contract = self._make_employee(
            "BPJS Ketenagakerjaan PPh Bridge Employee", date(2026, 3, 1)
        )
        self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "BPJS Ketenagakerjaan PPh Bridge Allowance",
                "version_id": contract.id,
                "amount_type": "fixed",
                "amount": 1_200_000,
            }
        )
        contract.l10n_id_bpjs_ket_wage_reviewed = True
        self.env["l10n.id.bpjs.ket.participation"].with_company(self.company).create(
            [
                {
                    "employee_id": employee.id,
                    "company_id": self.company.id,
                    "program": program,
                    "status": status,
                    "date_start": date(2026, 3, 1),
                    "date_end": date(2026, 3, 31),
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
        self.env["l10n.id.bpjs.ket.risk.class"].with_company(self.company).create(
            {
                "company_id": self.company.id,
                "risk_class": "2",
                "date_start": date(2026, 3, 1),
                "date_end": date(2026, 3, 31),
            }
        )
        self._make_pph_context(employee, 2026, category="non_permanent")
        mapping_values = (
            ("jht_employee", "jht", "employee", "permitted_deduction"),
            ("jht_employer", "jht", "employer", "non_taxable_income"),
            ("jkk_employer", "jkk", "employer", "taxable_income"),
            ("jkm_employer", "jkm", "employer", "taxable_income"),
            ("jp_employee", "jp", "employee", "permitted_deduction"),
            ("jp_employer", "jp", "employer", "non_taxable_income"),
        )
        mappings = self.env[
            "l10n.id.payroll.pph21.bpjs.ket.mapping"
        ].with_company(self.company)
        for result_kind, program, share, classification in mapping_values:
            with Form(mappings) as mapping_form:
                mapping_form.employee_category = "non_permanent"
                mapping_form.payment_method = "monthly"
                mapping_form.result_kind = result_kind
                mapping_form.program = program
                mapping_form.share = share
                mapping_form.classification = classification
            mapping = mapping_form.save()
            mapping.action_review()
        income_rule = self._make_taxable_rule("BRIDGE_KET_INCOME")
        bpjs_rules = [
            self.env.ref(f"l10n_id_payroll.salary_rule_{kind}")
            for kind in (
                "jht_employee",
                "jht_employer",
                "jkk_employer",
                "jkm_employer",
                "jp_employee",
                "jp_employer",
            )
        ]
        structure = self._make_structure(
            "BRIDGE_KET", [income_rule, *bpjs_rules, self.pph_rule]
        )
        payslip = self._make_payslip(
            employee,
            contract,
            structure,
            date(2026, 3, 1),
            date(2026, 3, 31),
            date(2026, 3, 31),
            l10n_id_bpjs_ket_reporting_month=date(2026, 3, 1),
        )

        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph21_snapshot_ids
        source_by_kind = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in snapshot.source_line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        self.assertEqual(snapshot.tax_period, date(2026, 3, 1))
        self.assertEqual(
            source_by_kind["jht_employee"].classification, "permitted_deduction"
        )
        self.assertEqual(source_by_kind["jht_employee"].amount, -224_000)
        self.assertEqual(
            source_by_kind["jkk_employer"].classification, "taxable_income"
        )
        self.assertGreater(source_by_kind["jkk_employer"].amount, 0)
        self.assertEqual(
            source_by_kind["jkk_employer"].l10n_id_bpjs_ket_reporting_month,
            date(2026, 3, 1),
        )

    def test_thr_approved_result_is_withheld_in_the_same_tax_period(self):
        employee, contract = self._make_employee(
            "THR PPh Bridge Employee", date(2025, 1, 1)
        )
        profile, employer = self._make_pph_context(
            employee, 2026, category="non_permanent"
        )
        with Form(
            self.env["l10n.id.payroll.pph21.thr.classification"].with_company(
                self.company
            )
        ) as classification_form:
            classification_form.employer_id = employer
            classification_form.classification = "taxable_income"
            classification_form.effective_from = date(2026, 1, 1)
            classification_form.effective_to = date(2026, 12, 31)
            classification_form.review_evidence = (
                "Tax officer approved this monthly non-permanent THR treatment."
            )
        classification = classification_form.save()
        classification.action_review()

        with Form(
            self.env["l10n.id.payroll.thr.event"].with_company(self.company)
        ) as event_form:
            event_form.name = "Reviewed THR PPh Bridge Holiday"
            event_form.holiday_year = 2026
            event_form.event_date = date(2026, 3, 15)
            event_form.payment_deadline = date(2026, 3, 8)
            event_form.review_evidence = "HR verified the holiday occurrence."
        event = event_form.save()
        event.action_review()
        policy = self.env["l10n.id.payroll.thr.employer.policy"].create(
            {
                "name": "Reviewed THR PPh Bridge Policy",
                "company_id": self.company.id,
                "source_type": "statutory_only",
                "effective_from": date(2025, 1, 1),
                "monthly_thr_amount": 0,
            }
        )
        policy.action_review()
        with Form(
            self.env["l10n.id.payroll.thr.wage.review"].with_company(self.company)
        ) as wage_review_form:
            wage_review_form.employee_id = employee
            wage_review_form.contract_id = contract
            wage_review_form.wage_basis_method = "monthly_without_allowances"
        wage_review = wage_review_form.save()
        wage_review.action_review()
        with Form(
            self.env["l10n.id.payroll.thr.assignment"].with_company(self.company)
        ) as assignment_form:
            assignment_form.event_id = event
            assignment_form.employee_id = employee
            assignment_form.assignment_evidence = "HR verified the worker assignment."
        assignment = assignment_form.save()
        assignment.action_review()

        income_rule = self._make_taxable_rule("BRIDGE_THR_INCOME")
        regular_structure = self._make_structure(
            "BRIDGE_THR_REGULAR", [income_rule, self.pph_rule]
        )
        thr_rule = self.env.ref("l10n_id_payroll.salary_rule_thr")
        thr_structure = self._make_structure(
            "BRIDGE_THR_SPECIAL", [thr_rule, self.pph_rule]
        )
        contract.payroll_struct_id = regular_structure
        ordinary = self._make_payslip(
            employee,
            contract,
            regular_structure,
            date(2026, 3, 1),
            date(2026, 3, 31),
            date(2026, 3, 31),
        )
        thr = self.env["payroll.payslip"].with_company(self.company).create(
            {
                "name": "Reviewed THR PPh Bridge Payslip",
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": thr_structure.id,
                "company_id": self.company.id,
                "date_from": date(2026, 3, 1),
                "date_to": date(2026, 3, 31),
                "l10n_id_pph21_payment_date": date(2026, 3, 31),
                "l10n_id_pph21_payment_method": "monthly",
                "l10n_id_thr_event_id": event.id,
                "l10n_id_thr_assignment_id": assignment.id,
                "l10n_id_thr_wage_review_id": wage_review.id,
            }
        )

        ordinary.action_payslip_done()
        thr.action_payslip_done()

        ordinary_snapshot = ordinary.l10n_id_pph21_snapshot_ids
        thr_snapshot = thr.l10n_id_pph21_snapshot_ids
        thr_source = thr_snapshot.source_line_ids.filtered(
            lambda line: line.source_kind == "thr_result"
        )
        self.assertEqual(profile.review_state, "reviewed")
        self.assertEqual(classification.state, "reviewed")
        self.assertEqual(ordinary_snapshot.tax_period, date(2026, 3, 1))
        self.assertEqual(thr_snapshot.tax_period, ordinary_snapshot.tax_period)
        self.assertEqual(thr_snapshot.taxable_gross, 20_000_000)
        self.assertEqual(
            thr_snapshot.same_period_prior_withholding_amount,
            ordinary_snapshot.withholding_amount,
        )
        self.assertEqual(len(thr_source), 1)
        self.assertEqual(thr_source.classification, "taxable_income")
        self.assertEqual(thr_source.amount, thr.l10n_id_thr_snapshot_ids.result_amount)

    def test_nonmonthly_nonpermanent_thr_bridge_is_blocked_but_thr_stays_standalone(
        self,
    ):
        policy = self.env["l10n.id.payroll.thr.employer.policy"].create(
            {
                "name": "Reviewed standalone and blocked THR policy",
                "company_id": self.company.id,
                "source_type": "statutory_only",
                "effective_from": date(2025, 1, 1),
                "monthly_thr_amount": 0,
            }
        )
        policy.action_review()
        thr_rule = self.env.ref("l10n_id_payroll.salary_rule_thr")

        def make_thr_payslip(
            employee,
            contract,
            event_name,
            event_date,
            structure,
            payment_method,
        ):
            with Form(
                self.env["l10n.id.payroll.thr.event"].with_company(self.company)
            ) as event_form:
                event_form.name = event_name
                event_form.holiday_year = event_date.year
                event_form.event_date = event_date
                event_form.payment_deadline = event_date - timedelta(days=7)
                event_form.review_evidence = "HR verified the holiday occurrence."
            event = event_form.save()
            event.action_review()

            with Form(
                self.env["l10n.id.payroll.thr.wage.review"].with_company(
                    self.company
                )
            ) as wage_review_form:
                wage_review_form.employee_id = employee
                wage_review_form.contract_id = contract
                wage_review_form.wage_basis_method = "monthly_without_allowances"
            wage_review = wage_review_form.save()
            wage_review.action_review()

            with Form(
                self.env["l10n.id.payroll.thr.assignment"].with_company(self.company)
            ) as assignment_form:
                assignment_form.event_id = event
                assignment_form.employee_id = employee
                assignment_form.assignment_evidence = (
                    "HR verified the worker assignment."
                )
            assignment = assignment_form.save()
            assignment.action_review()

            payslip_values = {
                "name": f"{event_name} payslip",
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": structure.id,
                "company_id": self.company.id,
                "date_from": event_date.replace(day=1),
                "date_to": event_date,
                "l10n_id_thr_event_id": event.id,
                "l10n_id_thr_assignment_id": assignment.id,
                "l10n_id_thr_wage_review_id": wage_review.id,
            }
            if payment_method:
                payslip_values.update(
                    {
                        "l10n_id_pph21_payment_date": event_date,
                        "l10n_id_pph21_payment_method": payment_method,
                    }
                )
            return self.env["payroll.payslip"].with_company(self.company).create(
                payslip_values
            )

        standalone_employee, standalone_contract = self._make_employee(
            "THR Without PPh Setup", date(2025, 1, 1)
        )
        standalone_structure = self._make_structure(
            "BRIDGE_THR_STANDALONE", [thr_rule]
        )
        standalone_payslip = make_thr_payslip(
            standalone_employee,
            standalone_contract,
            "Standalone THR occurrence",
            date(2026, 3, 15),
            standalone_structure,
            False,
        )
        standalone_payslip.action_payslip_done()

        self.assertEqual(standalone_payslip.state, "done")
        self.assertEqual(
            standalone_payslip.l10n_id_thr_snapshot_ids.result_amount, 10_000_000
        )
        self.assertFalse(standalone_payslip.l10n_id_pph21_payment_method)
        self.assertFalse(standalone_payslip.l10n_id_pph21_snapshot_ids)

        unsupported_employee, unsupported_contract = self._make_employee(
            "Nonmonthly THR PPh Bridge Employee", date(2025, 1, 1)
        )
        unsupported_contract.write(
            {"fixed_term": True, "contract_date_end": date(2026, 12, 31)}
        )
        self._make_pph_context(unsupported_employee, 2026, category="non_permanent")
        unsupported_structure = self._make_structure(
            "BRIDGE_THR_NONMONTHLY", [thr_rule, self.pph_rule]
        )
        unsupported_payslip = make_thr_payslip(
            unsupported_employee,
            unsupported_contract,
            "Unsupported nonmonthly THR occurrence",
            date(2026, 12, 15),
            unsupported_structure,
            "daily",
        )

        with self.assertRaisesRegex(
            UserError,
            "PPh 21 integration for separately paid THR to non-monthly "
            "non-permanent workers is not enabled",
        ), self.cr.savepoint():
            unsupported_payslip.action_payslip_done()

        unsupported_payslip_id = unsupported_payslip.id
        self.env.invalidate_all()
        unsupported_payslip = self.env["payroll.payslip"].browse(
            unsupported_payslip_id
        )
        self.assertEqual(unsupported_payslip.state, "draft")
        self.assertFalse(unsupported_payslip.l10n_id_thr_snapshot_ids)
        self.assertFalse(unsupported_payslip.l10n_id_pph21_snapshot_ids)
