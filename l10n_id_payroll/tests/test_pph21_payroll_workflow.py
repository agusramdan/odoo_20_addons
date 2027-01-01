from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21PayrollWorkflow(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def test_monthly_payslip_confirms_tax_withholding_and_snapshot(self):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Consolidated PPh 21 Employee", "company_id": company.id}
        )
        employee.version_id.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "wage": 10_000_000,
            }
        )

        with Form(
            self.env["l10n.id.payroll.pph21.employee.profile"]
        ) as profile_form:
            profile_form.employee_id = employee
            profile_form.tax_year = 2026
            profile_form.tax_subject_start_date = date(2026, 1, 1)
            profile_form.tax_subject_end_date = date(2026, 12, 31)
            profile_form.employee_category = "permanent"
            profile_form.ptkp_code = "TK/0"
            profile_form.ptkp_review_state = "reviewed"
            profile_form.tax_id_state = "no_valid_tax_id"
        profile = profile_form.save()

        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Consolidated PPh 21 Employer",
                "npwp": "123456789012345",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        former_employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Previous Consolidated PPh 21 Employer",
                "npwp": "987654321098765",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": former_employer.id,
                "company_id": company.id,
                "nitku": "9876543210987654321001",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 2, 28),
            }
        )
        self.env["l10n.id.payroll.pph21.recipient.classification"].create(
            {
                "partner_id": employee.work_contact_id.id,
                "company_id": company.id,
                "employer_id": former_employer.id,
                "tax_year": 2026,
                "recipient_category": "former_employee",
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2026, 3, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        income_category = self.env["payroll.salary.rule.category"].create(
            {"name": "Consolidated PPh 21 Taxable", "code": "CONSOLIDATED_TAXABLE"}
        )
        income_rule = self.env["payroll.salary.rule"].create(
            {
                "name": "Consolidated PPh 21 Taxable Pay",
                "code": "CONSOLIDATED_TAXABLE_PAY",
                "sequence": 10,
                "category_id": income_category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 10000000",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        withholding_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_pph21_withholding"
        )
        structure = self.env["payroll.structure"].create(
            {
                "name": "Consolidated PPh 21 Workflow Structure",
                "rule_ids": [Command.set([income_rule.id, withholding_rule.id])],
            }
        )
        payslip_model = self.env["payroll.payslip"].with_company(company).with_context(
            default_employee_id=employee.id,
            default_contract_id=employee.version_id.id,
            default_struct_id=structure.id,
            default_date_from=date(2026, 3, 1),
            default_date_to=date(2026, 3, 31),
        )
        with Form(payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = date(2026, 3, 31)
            payslip_form.l10n_id_pph21_payment_method = "monthly"
            payslip_form.l10n_id_pph21_payment_method_source = (
                "March payroll schedule"
            )
        payslip = payslip_form.save()

        with self.assertRaisesRegex(UserError, "tax residency"):
            payslip.action_payslip_done()

        self.assertNotEqual(payslip.state, "done")
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)
        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_pph21_result_kind == "withholding"
            )
        )

        profile.write(
            {
                "residency_scope": "domestic_resident",
                "residency_source": "Tax residence declaration, 2026",
                "recipient_category_source": "Employment classification review, 2026",
            }
        )
        payslip.action_payslip_done()

        withholding_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph21_result_kind == "withholding"
        )
        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(payslip.state, "done")
        self.assertEqual(profile.review_state, "reviewed")
        employer_model = self.env.ref(
            "l10n_id_payroll.model_l10n_id_payroll_pph21_employer"
        )
        self.assertEqual(employer_model.model, "l10n.id.payroll.pph21.employer")
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 10_000_000)
        self.assertEqual(len(withholding_line), 1)
        self.assertEqual(withholding_line.total, -240_000)
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot.taxable_gross, 10_000_000)
        self.assertEqual(snapshot.residency_scope, "domestic_resident")
        self.assertEqual(snapshot.recipient_category, "permanent_employee")
        self.assertEqual(snapshot.residency_source, "Tax residence declaration, 2026")
        self.assertEqual(
            snapshot.recipient_category_source,
            "Employment classification review, 2026",
        )
        self.assertEqual(snapshot.payment_method_source, "March payroll schedule")
        self.assertEqual(snapshot.withholding_amount, 240_000)

    def _make_nonresident_pph26_payslip(
        self,
        treatment="domestic_law",
        treaty_valid_from=None,
        treaty_valid_to=None,
        include_unsupported_income=False,
        include_classification=True,
        employee_category="permanent",
        recipient_category=None,
        classification_payment_pattern=None,
        payment_method="monthly",
        case_suffix="",
    ):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": f"PPh 26 Non-Resident Employee {case_suffix}".strip(),
                "company_id": company.id,
            }
        )
        employee.version_id.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "wage": 5_000_000,
            }
        )

        with Form(
            self.env["l10n.id.payroll.pph21.employee.profile"]
        ) as profile_form:
            profile_form.employee_id = employee
            profile_form.tax_year = 2026
            profile_form.tax_subject_start_date = date(2026, 1, 1)
            profile_form.tax_subject_end_date = date(2026, 12, 31)
            profile_form.employee_category = employee_category
            profile_form.recipient_category_source = (
                "Employment classification review, 2026"
            )
            profile_form.residency_scope = "non_resident"
            profile_form.residency_source = "Tax residence certificate, 2026"
            profile_form.residency_country_id = self.env.ref("base.us")
            profile_form.tax_id_state = "no_valid_tax_id"
            profile_form.pph26_treatment = treatment
            if treatment == "treaty":
                profile_form.pph26_treaty_article = "Article 7"
                profile_form.pph26_treaty_rate_percent = 5.0
                profile_form.pph26_treaty_document_type = "form_dgt"
                profile_form.pph26_treaty_document_reference = "Form DGT 2026-001"
                profile_form.pph26_treaty_valid_from = (
                    treaty_valid_from or date(2026, 1, 1)
                )
                profile_form.pph26_treaty_valid_to = (
                    treaty_valid_to or date(2026, 12, 31)
                )
                profile_form.pph26_treaty_eligibility_reviewed = True
        profile = profile_form.save()

        employer_suffix = {
            "monthly": "01",
            "daily": "02",
            "weekly": "03",
            "unit": "04",
            "job_completion": "05",
        }[payment_method]
        employer_suffix = case_suffix or employer_suffix
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": f"PPh 26 Employer {payment_method} {case_suffix}".strip(),
                "npwp": f"1234567890123{employer_suffix}",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": f"12345678901234567890{employer_suffix}",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        if include_classification:
            self.env[
                "l10n.id.payroll.pph21.recipient.classification"
            ].create(
                {
                    "partner_id": employee.work_contact_id.id,
                    "company_id": company.id,
                    "employer_id": employer.id,
                    "tax_year": 2026,
                    "residency_scope": "non_resident",
                    "residency_source": "T07 residency review, 2026",
                    "recipient_category": recipient_category
                    or (
                        "permanent_employee"
                        if employee_category == "permanent"
                        else "non_permanent_employee"
                    ),
                    "recipient_category_source": (
                        "T07 employee category review, 2026"
                    ),
                    "payment_pattern": classification_payment_pattern
                    or payment_method,
                    "payment_pattern_source": (
                        "T07 payment schedule review, 2026"
                        if payment_method == "monthly"
                        else f"T07 {payment_method} review, 2026"
                    ),
                }
            )
        income_category = self.env["payroll.salary.rule.category"].create(
            {
                "name": f"PPh 26 {payment_method} Gross Pay {case_suffix}".strip(),
                "code": (
                    f"PPH26_GROSS{case_suffix.upper()}"
                    if payment_method == "monthly"
                    else f"PPH26_{payment_method.upper()}_GROSS"
                ),
            }
        )
        income_rule = self.env["payroll.salary.rule"].create(
            {
                "name": f"PPh 26 {payment_method} Gross Pay {case_suffix}".strip(),
                "code": (
                    f"PPH26_GROSS_PAY{case_suffix.upper()}"
                    if payment_method == "monthly"
                    else f"PPH26_{payment_method.upper()}_GROSS_PAY"
                ),
                "sequence": 10,
                "category_id": income_category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 5000000",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        rule_ids = [income_rule.id]
        if include_unsupported_income:
            unsupported_category = self.env[
                "payroll.salary.rule.category"
            ].create({"name": "PPh 26 Unsupported Pay", "code": "PPH26_OTHER"})
            unsupported_rule = self.env["payroll.salary.rule"].create(
                {
                    "name": "PPh 26 Unsupported Pay",
                    "code": "PPH26_UNSUPPORTED",
                    "sequence": 20,
                    "category_id": unsupported_category.id,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = 100000",
                    "l10n_id_pph21_classification": "outside_pph21",
                }
            )
            rule_ids.append(unsupported_rule.id)
        withholding_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_pph26_withholding"
        )
        structure = self.env["payroll.structure"].create(
            {
                "name": (
                    f"PPh 26 {payment_method} Workflow Structure {case_suffix}"
                ).strip(),
                "rule_ids": [Command.set(rule_ids + [withholding_rule.id])],
            }
        )
        payslip_model = self.env["payroll.payslip"].with_company(company).with_context(
            default_employee_id=employee.id,
            default_contract_id=employee.version_id.id,
            default_struct_id=structure.id,
            default_date_from=date(2026, 1, 1),
            default_date_to=date(2026, 1, 31),
        )
        with Form(payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = date(2026, 1, 31)
            payslip_form.l10n_id_pph21_payment_method = payment_method
            payslip_form.l10n_id_pph21_payment_method_source = (
                "January payroll schedule"
                if payment_method == "monthly"
                else f"January {payment_method} payroll schedule"
            )
        payslip = payslip_form.save()
        return payslip, profile

    def test_nonresident_monthly_payslip_uses_pph26_gross_route(self):
        payslip, _profile = self._make_nonresident_pph26_payslip()
        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].search(
            [
                ("partner_id", "=", payslip.employee_id.work_contact_id.id),
                ("company_id", "=", payslip.company_id.id),
                ("tax_year", "=", 2026),
            ]
        )
        self.assertEqual(len(classification), 1)
        self.assertEqual(classification.route_state, "pph26_monthly")
        payslip.action_payslip_done()

        withholding_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph26_result_kind == "withholding"
        )
        snapshot = payslip.l10n_id_pph26_snapshot_ids
        self.assertEqual(payslip.state, "done")
        self.assertEqual(len(withholding_line), 1)
        self.assertEqual(withholding_line.total, -1_000_000)
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot.calculation_method, "pph26")
        self.assertEqual(snapshot.residency_scope, "non_resident")
        self.assertEqual(
            snapshot.payment_method_source, "January payroll schedule"
        )
        self.assertEqual(snapshot.residency_country_id, self.env.ref("base.us"))
        self.assertEqual(snapshot.taxable_gross, 5_000_000)
        self.assertEqual(snapshot.pph26_treatment, "domestic_law")
        self.assertEqual(snapshot.pph26_rate_percent, 20.0)
        self.assertEqual(
            snapshot.residency_source, "Tax residence certificate, 2026"
        )
        self.assertEqual(
            snapshot.recipient_classification_residency_source,
            "T07 residency review, 2026",
        )
        self.assertEqual(
            snapshot.recipient_classification_category_source,
            "T07 employee category review, 2026",
        )
        self.assertEqual(
            snapshot.recipient_classification_payment_pattern, "monthly"
        )
        self.assertEqual(
            snapshot.recipient_classification_payment_pattern_source,
            "T07 payment schedule review, 2026",
        )
        self.assertEqual(len(snapshot.source_line_ids), 1)
        self.assertEqual(snapshot.source_line_ids.rule_code, "PPH26_GROSS_PAY")

    def test_nonresident_nonpermanent_daily_weekly_unit_job_payments_use_pph26(
        self,
    ):
        for payment_method in ("daily", "weekly", "unit", "job_completion"):
            with self.subTest(payment_method=payment_method):
                payslip, _profile = self._make_nonresident_pph26_payslip(
                    employee_category="non_permanent",
                    payment_method=payment_method,
                )
                classification = self.env[
                    "l10n.id.payroll.pph21.recipient.classification"
                ].search(
                    [
                        ("partner_id", "=", payslip.employee_id.work_contact_id.id),
                        ("company_id", "=", payslip.company_id.id),
                        ("tax_year", "=", 2026),
                    ]
                )

                self.assertEqual(
                    classification.route_state, "pph26_nonmonthly_employee"
                )
                payslip.action_payslip_done()

                snapshot = payslip.l10n_id_pph26_snapshot_ids
                withholding_line = payslip.line_ids.filtered(
                    lambda line: line.l10n_id_pph26_result_kind == "withholding"
                )
                self.assertEqual(len(snapshot), 1)
                self.assertEqual(snapshot.recipient_category, "non_permanent_employee")
                self.assertEqual(snapshot.payment_method, payment_method)
                self.assertEqual(
                    snapshot.recipient_classification_payment_pattern, payment_method
                )
                self.assertEqual(snapshot.taxable_gross, 5_000_000)
                self.assertEqual(snapshot.withholding_amount, 1_000_000)
                self.assertEqual(withholding_line.total, -1_000_000)

    def test_nonresident_irregular_commissioner_uses_pph26_gross_on_payslip(self):
        payslip, _profile = self._make_nonresident_pph26_payslip(
            recipient_category="commissioner_supervisor",
            classification_payment_pattern="irregular",
        )
        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].search(
            [
                ("partner_id", "=", payslip.employee_id.work_contact_id.id),
                ("company_id", "=", payslip.company_id.id),
                ("tax_year", "=", 2026),
            ]
        )

        self.assertEqual(classification.route_state, "pph26_commissioner")
        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph26_snapshot_ids
        withholding_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph26_result_kind == "withholding"
        )
        self.assertEqual(snapshot.recipient_category, "commissioner_supervisor")
        self.assertEqual(
            snapshot.recipient_classification_payment_pattern, "irregular"
        )
        self.assertEqual(withholding_line.total, -1_000_000)

    def test_midyear_residency_transition_preserves_pph26_without_pph21_credit(self):
        pph26_payslip, profile = self._make_nonresident_pph26_payslip()
        pph26_payslip.action_payslip_done()
        pph26_snapshot = pph26_payslip.l10n_id_pph26_snapshot_ids
        self.assertEqual(len(pph26_snapshot), 1)
        self.assertEqual(pph26_snapshot.withholding_amount, 1_000_000)
        second_pph26_payslip, second_profile = self._make_nonresident_pph26_payslip(
            case_suffix="02"
        )
        second_pph26_payslip.action_payslip_done()
        second_pph26_snapshot = second_pph26_payslip.l10n_id_pph26_snapshot_ids
        profiles = profile | second_profile

        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].search(
            [
                ("partner_id", "=", pph26_payslip.employee_id.work_contact_id.id),
                ("company_id", "=", pph26_payslip.company_id.id),
                ("tax_year", "=", 2026),
            ]
        )
        with self.assertRaisesRegex(
            UserError, "Review the non-resident to domestic-resident transition"
        ):
            profiles.write({"residency_scope": "domestic_resident"})

        transition_date = date(2026, 2, 1)
        reader = self.env["res.users"].create(
            {
                "name": "Residency Transition Reader",
                "login": "residency-transition-reader",
                "company_ids": [Command.set(pph26_payslip.company_id.ids)],
                "group_ids": [Command.set(self.env.ref("base.group_user").ids)],
            }
        )
        with self.assertRaises(AccessError):
            profiles.with_user(reader).write(
                {
                    "residency_scope": "domestic_resident",
                    "residency_source": "Transition review RT-2026-01",
                    "tax_subject_start_date": transition_date,
                }
            )
        profiles.write(
            {
                "residency_scope": "domestic_resident",
                "residency_source": "Residency transition review RT-2026-01",
                "tax_subject_start_date": transition_date,
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
            }
        )
        classification.write(
            {
                "residency_scope": "domestic_resident",
                "residency_source": "Residency transition review RT-2026-01",
            }
        )
        self.assertEqual(profiles.mapped("residency_scope"), ["domestic_resident"] * 2)
        self.assertEqual(
            profiles.mapped("tax_subject_start_date"), [transition_date] * 2
        )
        self.assertEqual(len(pph26_payslip.l10n_id_pph26_snapshot_ids), 1)
        self.assertEqual(pph26_payslip.l10n_id_pph26_snapshot_ids, pph26_snapshot)
        self.assertEqual(
            second_pph26_payslip.l10n_id_pph26_snapshot_ids,
            second_pph26_snapshot,
        )

        correction_date = date(2026, 3, 1)
        correction_values = {
            "residency_scope": "domestic_resident",
            "residency_source": "Residency transition correction RT-2026-02",
            "tax_subject_start_date": correction_date,
        }
        with self.assertRaises(AccessError):
            profiles.with_user(reader).write(correction_values)
        with self.assertRaisesRegex(UserError, "reviewed residency evidence"):
            profiles.write({"tax_subject_start_date": correction_date})
        profiles.write(correction_values)
        self.assertEqual(
            profiles.mapped("residency_source"),
            ["Residency transition correction RT-2026-02"] * 2,
        )
        self.assertEqual(
            profiles.mapped("tax_subject_start_date"), [correction_date] * 2
        )
        self.assertEqual(pph26_payslip.l10n_id_pph26_snapshot_ids, pph26_snapshot)
        self.assertEqual(
            second_pph26_payslip.l10n_id_pph26_snapshot_ids, second_pph26_snapshot
        )

        company = pph26_payslip.company_id
        income_category = self.env["payroll.salary.rule.category"].create(
            {"name": "Transition Domestic Taxable", "code": "RT26_TAXABLE"}
        )
        income_rule = self.env["payroll.salary.rule"].create(
            {
                "name": "Transition Domestic Taxable Pay",
                "code": "RT26_TAXABLE_PAY",
                "sequence": 10,
                "category_id": income_category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 5000000",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        structure = self.env["payroll.structure"].create(
            {
                "name": "Residency Transition Domestic Structure",
                "rule_ids": [
                    Command.set(
                        [
                            income_rule.id,
                            self.env.ref(
                                "l10n_id_payroll.salary_rule_pph21_withholding"
                            ).id,
                        ]
                    )
                ],
            }
        )
        december_payslip_model = self.env["payroll.payslip"].with_company(
            company
        ).with_context(
            default_employee_id=pph26_payslip.employee_id.id,
            default_contract_id=pph26_payslip.contract_id.id,
            default_struct_id=structure.id,
            default_date_from=date(2026, 12, 1),
            default_date_to=date(2026, 12, 31),
        )
        with Form(december_payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = date(2026, 12, 31)
            payslip_form.l10n_id_pph21_payment_method = "monthly"
            payslip_form.l10n_id_pph21_payment_method_source = (
                "December payroll schedule"
            )
        domestic_payslip = payslip_form.save()
        domestic_payslip.action_payslip_done()

        pph21_snapshot = domestic_payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(len(pph21_snapshot), 1)
        self.assertEqual(pph21_snapshot.calculation_method, "final_reconciliation")
        self.assertEqual(pph21_snapshot.prior_withholding_amount, 0)
        self.assertEqual(pph26_snapshot.withholding_amount, 1_000_000)

    def test_ended_contract_with_current_profile_blocks_monthly_pph26(self):
        payslip, _profile = self._make_nonresident_pph26_payslip()
        payslip.contract_id.contract_date_end = date(2026, 1, 15)

        with self.assertRaisesRegex(
            UserError,
            "Former-employee payments must use the reviewed irregular payment record",
        ):
            payslip.compute_sheet()

    def test_nonresident_pph26_requires_recipient_classification(self):
        payslip, _profile = self._make_nonresident_pph26_payslip(
            include_classification=False
        )

        with self.assertRaisesRegex(UserError, "recipient classification"):
            payslip.action_payslip_done()

        self.assertNotEqual(payslip.state, "done")
        self.assertFalse(payslip.l10n_id_pph26_snapshot_ids)
        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_pph26_result_kind == "withholding"
            )
        )

    def test_nonresident_pph26_blocks_conflicting_recipient_classification(self):
        payslip, _profile = self._make_nonresident_pph26_payslip()
        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].search(
            [
                ("partner_id", "=", payslip.employee_id.work_contact_id.id),
                ("company_id", "=", payslip.company_id.id),
                ("tax_year", "=", 2026),
            ]
        )
        classification.write({"residency_scope": "domestic_resident"})

        with self.assertRaisesRegex(
            UserError, "conflicts with the employee tax profile"
        ):
            payslip.action_payslip_done()

        self.assertNotEqual(payslip.state, "done")
        self.assertFalse(payslip.l10n_id_pph26_snapshot_ids)
        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_pph26_result_kind == "withholding"
            )
        )

    def test_nonresident_treaty_rate_requires_reviewed_evidence(self):
        payslip, _profile = self._make_nonresident_pph26_payslip(
            treatment="treaty"
        )
        payslip.action_payslip_done()

        snapshot = payslip.l10n_id_pph26_snapshot_ids
        withholding_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph26_result_kind == "withholding"
        )
        self.assertEqual(withholding_line.total, -250_000)
        self.assertEqual(snapshot.pph26_treatment, "treaty")
        self.assertEqual(snapshot.pph26_rate_percent, 5.0)
        self.assertEqual(snapshot.pph26_treaty_article, "Article 7")
        self.assertEqual(
            snapshot.pph26_treaty_document_type, "form_dgt"
        )
        self.assertEqual(
            snapshot.pph26_treaty_document_reference, "Form DGT 2026-001"
        )
        self.assertTrue(snapshot.pph26_treaty_eligibility_reviewed)

    def test_nonresident_treaty_rate_blocks_expired_evidence(self):
        payslip, _profile = self._make_nonresident_pph26_payslip(
            treatment="treaty",
            treaty_valid_from=date(2025, 1, 1),
            treaty_valid_to=date(2025, 12, 31),
        )
        with self.assertRaisesRegex(UserError, "valid on the PPh 26 payment date"):
            payslip.action_payslip_done()

    def test_nonresident_treaty_selection_rejects_missing_evidence(self):
        _payslip, profile = self._make_nonresident_pph26_payslip()
        with self.assertRaises(ValidationError):
            profile.write({"pph26_treatment": "treaty"})

    def test_nonresident_pph26_blocks_unsupported_positive_gross_lines(self):
        payslip, _profile = self._make_nonresident_pph26_payslip(
            include_unsupported_income=True
        )
        with self.assertRaisesRegex(UserError, "every positive payroll line"):
            payslip.action_payslip_done()

    def test_bukan_pegawai_classification_has_service_payment_route(self):
        partner = self.env["res.partner"].create(
            {"name": "PPh 21 Commission Recipient"}
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "PPh 21 Classification Employer",
                "npwp": "234567890123456",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        incomplete_partner = self.env["res.partner"].create(
            {"name": "PPh 21 Unclassified Recipient"}
        )
        incomplete = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].create(
            {
                "partner_id": incomplete_partner.id,
                "company_id": self.env.company.id,
                "employer_id": employer.id,
                "tax_year": 2026,
            }
        )
        self.assertEqual(incomplete.route_state, "needs_review")
        self.assertIn("Record tax residency", incomplete.block_reason)

        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].create(
            {
                "partner_id": partner.id,
                "company_id": self.env.company.id,
                "employer_id": employer.id,
                "tax_year": 2026,
                "residency_scope": "domestic_resident",
                "residency_source": "Tax residence declaration, 2026",
                "recipient_category": "bukan_pegawai",
                "recipient_category_source": "Service agreement, 2026",
                "payment_pattern": "one_time",
                "payment_pattern_source": "Approved payment schedule, 2026",
            }
        )

        self.assertEqual(classification.review_state, "reviewed")
        self.assertEqual(classification.recipient_category, "bukan_pegawai")
        self.assertEqual(classification.payment_pattern, "one_time")
        self.assertEqual(classification.route_state, "bukan_pegawai_service_payment")
        self.assertIn("Bukan Pegawai service payment", classification.block_reason)

    def test_irregular_commissioner_uses_reviewed_monthly_ter_route(self):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "PPh 21 Commissioner Recipient", "company_id": company.id}
        )
        employee.version_id.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "wage": 10_000_000,
            }
        )

        with Form(
            self.env["l10n.id.payroll.pph21.employee.profile"]
        ) as profile_form:
            profile_form.employee_id = employee
            profile_form.tax_year = 2026
            profile_form.tax_subject_start_date = date(2026, 1, 1)
            profile_form.tax_subject_end_date = date(2026, 12, 31)
            profile_form.employee_category = "permanent"
            profile_form.ptkp_code = "TK/0"
            profile_form.ptkp_review_state = "reviewed"
            profile_form.tax_id_state = "no_valid_tax_id"
            profile_form.residency_scope = "domestic_resident"
            profile_form.residency_source = "Tax residence declaration, 2026"
        profile = profile_form.save()

        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Commissioner Withholding Employer",
                "npwp": "345678901234567",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "3456789012345678901234",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        classification = self.env[
            "l10n.id.payroll.pph21.recipient.classification"
        ].create(
            {
                "partner_id": employee.work_contact_id.id,
                "company_id": company.id,
                "employer_id": employer.id,
                "tax_year": 2026,
                "residency_scope": "domestic_resident",
                "residency_source": "Tax residence declaration, 2026",
                "recipient_category": "commissioner_supervisor",
                "recipient_category_source": "Board appointment, 2026",
                "payment_pattern": "irregular",
            }
        )
        self.assertEqual(classification.review_state, "needs_review")

        income_category = self.env["payroll.salary.rule.category"].create(
            {"name": "Commissioner Taxable", "code": "COMMISSIONER_TAXABLE"}
        )
        income_rule = self.env["payroll.salary.rule"].create(
            {
                "name": "Commissioner Compensation",
                "code": "COMMISSIONER_COMPENSATION",
                "sequence": 10,
                "category_id": income_category.id,
                "condition_select": "none",
                "amount_select": "code",
                "amount_python_compute": "result = 10000000",
                "l10n_id_pph21_classification": "taxable_income",
            }
        )
        withholding_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_pph21_withholding"
        )
        structure = self.env["payroll.structure"].create(
            {
                "name": "Commissioner PPh 21 Structure",
                "rule_ids": [Command.set([income_rule.id, withholding_rule.id])],
            }
        )
        payslip_model = self.env["payroll.payslip"].with_company(company).with_context(
            default_employee_id=employee.id,
            default_contract_id=employee.version_id.id,
            default_struct_id=structure.id,
            default_date_from=date(2026, 1, 1),
            default_date_to=date(2026, 1, 31),
        )
        with Form(payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = date(2026, 1, 31)
            payslip_form.l10n_id_pph21_payment_method = "monthly"
        payslip = payslip_form.save()

        with self.assertRaisesRegex(UserError, "irregular|evidence|review"):
            payslip.action_payslip_done()
        self.assertNotEqual(payslip.state, "done")
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)
        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_pph21_result_kind == "withholding"
            )
        )

        classification.payment_pattern_source = (
            "Approved irregular compensation schedule, 2026"
        )
        self.assertEqual(classification.route_state, "commissioner_monthly_ter")
        with self.assertRaisesRegex(UserError, "source supporting the monthly"):
            payslip.action_payslip_done()
        self.assertNotEqual(payslip.state, "done")
        self.assertFalse(payslip.l10n_id_pph21_snapshot_ids)
        self.assertFalse(
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_pph21_result_kind == "withholding"
            )
        )

        payslip.l10n_id_pph21_payment_method_source = (
            "Approved irregular compensation schedule, 2026"
        )
        payslip.action_payslip_done()

        withholding_line = payslip.line_ids.filtered(
            lambda line: line.l10n_id_pph21_result_kind == "withholding"
        )
        snapshot = payslip.l10n_id_pph21_snapshot_ids
        self.assertEqual(payslip.state, "done")
        self.assertEqual(profile.review_state, "reviewed")
        self.assertEqual(payslip.l10n_id_pph21_taxable_gross, 10_000_000)
        self.assertEqual(len(withholding_line), 1)
        self.assertEqual(withholding_line.total, -240_000)
        self.assertEqual(len(snapshot), 1)
        self.assertEqual(snapshot.calculation_method, "monthly_ter")
        self.assertEqual(snapshot.payment_method, "monthly")
        self.assertEqual(snapshot.recipient_category, "commissioner_supervisor")
        self.assertEqual(snapshot.payment_pattern, "irregular")
        self.assertEqual(snapshot.residency_source, "Tax residence declaration, 2026")
        self.assertEqual(snapshot.recipient_category_source, "Board appointment, 2026")
        self.assertEqual(
            snapshot.payment_pattern_source,
            "Approved irregular compensation schedule, 2026",
        )
        self.assertEqual(
            snapshot.payment_method_source,
            "Approved irregular compensation schedule, 2026",
        )
        self.assertEqual(snapshot.withholding_amount, 240_000)
        self.assertEqual(
            classification.route_state, "bukan_pegawai_service_payment"
        )
        self.assertIn("Bukan Pegawai service payment", classification.block_reason)
