from datetime import date

from odoo import Command
from odoo.exceptions import UserError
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
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "1234567890123456789012",
                "date_start": date(2026, 1, 1),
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
            default_date_from=date(2026, 1, 1),
            default_date_to=date(2026, 1, 31),
        )
        with Form(payslip_model) as payslip_form:
            payslip_form.l10n_id_pph21_payment_date = date(2026, 1, 31)
            payslip_form.l10n_id_pph21_payment_method = "monthly"
            payslip_form.l10n_id_pph21_payment_method_source = (
                "January payroll schedule"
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
        self.assertEqual(snapshot.payment_method_source, "January payroll schedule")
        self.assertEqual(snapshot.withholding_amount, 240_000)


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
