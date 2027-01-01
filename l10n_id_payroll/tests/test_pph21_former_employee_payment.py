from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21FormerEmployeePayment(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def _make_payment(self, **overrides):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        former_company = self.env["res.company"].create(
            {"name": "Former Branch", "currency_id": idr.id}
        )
        self.env.user.write(
            {"company_ids": [Command.link(former_company.id)]}
        )
        self.env.invalidate_all()
        self.env = self.env(
            context=dict(
                self.env.context, allowed_company_ids=[company.id, former_company.id]
            )
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Withholding Employer Group",
                "npwp": "345678901234567",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        mapping_model = self.env["l10n.id.payroll.pph21.employer.mapping"]
        payer_mapping = mapping_model.create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "3456789012345678900001",
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        mapping_model.create(
            {
                "employer_id": employer.id,
                "company_id": former_company.id,
                "nitku": "3456789012345678900002",
                "date_start": date(2025, 1, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        self.env.invalidate_all()
        employee = self.env["hr.employee"].with_company(former_company).create(
            {
                "name": "Former Employee",
                "company_id": former_company.id,
            }
        )
        employment = employee.version_id
        employment.write(
            {
                "contract_date_start": date(2024, 1, 1),
                "contract_date_end": date(2025, 12, 31),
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
                "residency_source": "Tax residence declaration 2026",
                "recipient_category": "former_employee",
                "recipient_category_source": "Former employment record FE-26-01",
                "payment_pattern": "irregular",
                "payment_pattern_source": "One-time bonus approval BA-26-01",
                "former_employee_id": employee.id,
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
                "tax_id_source": "Verified NIK 2026-04-01",
            }
        )
        payment = self._create_payment(classification, employment, **overrides)
        return company, employer, employee, employment, payer_mapping, payment

    def _create_payment(self, classification, employment, **overrides):
        payment_values = {
            "classification_id": classification.id,
            "company_id": classification.company_id.id,
            "former_employment_id": employment.id,
            "former_employment_evidence": "Former employment record FE-26-01",
            "payment_type": "bonus",
            "payment_type_evidence": "Board approval BA-26-01",
            "payment_reference": "Bonus voucher BV-2026-04",
            "payment_date": date(2026, 4, 30),
            "source_evidence": "Payroll voucher BV-2026-04",
            "gross_amount": 60_000_000,
        }
        payment_values.update(overrides)
        return self.env[
            "l10n.id.payroll.pph21.former.employee.payment"
        ].create(payment_values)

    def test_supported_irregular_income_uses_article17_and_freezes_inputs(self):
        company, employer, employee, employment, payer_mapping, payment = (
            self._make_payment()
        )

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, employee.work_contact_id)
        self.assertEqual(payment.company_id, company)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.taxable_gross, 60_000_000)
        self.assertEqual(payment.calculation_method, "article17_full_gross")
        self.assertEqual(payment.tax_amount_before_multiplier, 3_000_000)
        self.assertEqual(payment.withholding_amount, 3_000_000)
        self.assertEqual(payment.payment_type_snapshot, "bonus")
        self.assertEqual(
            payment.payment_type_evidence_snapshot, "Board approval BA-26-01"
        )
        self.assertEqual(payment.former_employee_snapshot, employee)
        self.assertEqual(payment.former_employment_snapshot, employment)
        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(payment.employer_mapping_id_snapshot, payer_mapping)
        self.assertEqual(payment.employer_npwp_snapshot, "0345678901234567")
        self.assertEqual(
            payment.employer_nitku_snapshot, "3456789012345678900001"
        )
        self.assertEqual(payment.former_employer_nitku_snapshot, "3456789012345678900002")
        self.assertEqual(payment.former_employer_mapping_id_snapshot, payment.former_employer_mapping_id)
        self.assertEqual(payment.former_employment_end_date_snapshot, date(2025, 12, 31))
        self.assertEqual(payment.source_evidence_snapshot, "Payroll voucher BV-2026-04")
        self.assertIn("PMK 168/2023 Pasal 5(1)(h)", payment.legal_basis_snapshot)
        self.assertIn("Article 17", payment.legal_basis_snapshot)

        with self.assertRaisesRegex(UserError, "confirmed"):
            payment.write({"gross_amount": 61_000_000})
        self.assertEqual(payment.gross_amount_snapshot, 60_000_000)
        self.assertEqual(payment.withholding_amount, 3_000_000)

    def test_nonresident_former_employee_payment_uses_pph26_on_current_gross(self):
        company, employer, employee, employment, mapping, payment = (
            self._make_payment()
        )
        payment.classification_id.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-FE-2026",
            }
        )

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.calculation_method, "pph26")
        self.assertEqual(payment.taxable_gross, 60_000_000)
        self.assertIn("20%", payment.legal_basis_snapshot)
        self.assertIn("domestic law", payment.legal_basis_snapshot)
        self.assertEqual(payment.withholding_amount, 12_000_000)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.company_id, company)
        self.assertEqual(payment.former_employee_snapshot, employee)
        self.assertEqual(payment.former_employment_snapshot, employment)

        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(payment.employer_mapping_id_snapshot, mapping)
        self.assertEqual(payment.employer_npwp_snapshot, "0345678901234567")

    def test_article17_combines_branches_only_in_the_same_masa_pajak(self):
        company, employer, employee, employment, mapping, first = self._make_payment(
            payment_date=date(2026, 4, 1)
        )
        march = self._create_payment(
            first.classification_id,
            employment,
            payment_date=date(2026, 3, 31),
            payment_reference="March bonus",
        )
        march.action_calculate()
        march.action_confirm()

        branch = employee.company_id
        self.env.invalidate_all()
        classification = first.classification_id.with_company(branch).copy(
            {"company_id": branch.id}
        )
        second = self._create_payment(
            classification,
            employment,
            payment_reference="April branch award",
            payment_type="tantiem",
            gross_amount=20_000_000,
        )
        first.action_calculate()
        self.env.invalidate_all()
        second = second.with_context(allowed_company_ids=branch.ids)
        second.action_calculate()
        first.action_confirm()
        self.assertEqual(first.withholding_amount, 3_000_000)
        self.env.invalidate_all()
        with self.assertRaisesRegex(UserError, "recalculate"):
            second.action_confirm()

        self.env.invalidate_all()
        second.action_calculate()
        second.action_confirm()
        self.assertEqual(second.taxable_gross, 80_000_000)
        self.assertEqual(second.tax_amount_before_multiplier, 6_000_000)
        self.assertEqual(second.withholding_amount, 3_000_000)
        self.assertEqual(second.result_amount, -3_000_000)
        self.assertEqual(second.gross_amount_snapshot, 20_000_000)
        self.assertEqual(second.employer_npwp_snapshot, employer.npwp)
        self.assertEqual(second.company_id, branch)
        self.assertEqual(second.employer_nitku_snapshot, "3456789012345678900002")
        self.assertEqual(first.company_id, company)
        self.assertEqual(first.employer_nitku_snapshot, mapping.nitku)
        self.assertEqual(first.taxable_gross, 60_000_000)
        self.assertEqual(first.gross_amount_snapshot, 60_000_000)
        with self.assertRaisesRegex(UserError, "confirmed"):
            first.classification_id.write({"partner_id": self.env.user.partner_id.id})
        with self.assertRaisesRegex(UserError, "confirmed"):
            employer.write({"npwp": "123456789012345"})

    def test_missing_payment_type_or_evidence_is_rejected_at_calculation(self):
        payment = self._make_payment()[-1]
        for field_name, message in (
            ("payment_type", "payment type is required"),
            ("payment_type_evidence", "Payment type evidence is required"),
            ("former_employment_evidence", "Former employment evidence is required"),
            ("source_evidence", "Payment source evidence is required"),
        ):
            with self.subTest(field=field_name):
                original = payment[field_name]
                payment[field_name] = False
                with self.assertRaisesRegex(UserError, message):
                    payment.action_calculate()
                payment[field_name] = original

    def test_unsupported_termination_and_post_termination_payments_are_rejected(self):
        payment = self._make_payment()[-1]
        for payment_type in (
            "severance",
            "termination_compensation",
            "post_termination_thr",
        ):
            with self.subTest(payment_type=payment_type):
                payment.payment_type = payment_type
                with self.assertRaisesRegex(UserError, "unsupported former-employee"):
                    payment.action_calculate()

    def test_missing_former_employee_identity_is_rejected(self):
        payment = self._make_payment()[-1]
        payment.classification_id.write({"former_employee_id": False})

        with self.assertRaisesRegex(UserError, "former-employee identity is required"):
            payment.action_calculate()

    def test_monthly_stale_employee_is_not_calculated_as_ter(self):
        payment = self._make_payment()[-1]
        payment.classification_id.write(
            {
                "payment_pattern": "monthly",
                "payment_pattern_source": "Legacy monthly payment schedule",
            }
        )

        with self.assertRaisesRegex(UserError, "Monthly TER is not supported"):
            payment.action_calculate()

    def test_record_access_is_limited_to_pph21_users(self):
        payment = self._make_payment()[-1]
        reader = self.env["res.users"].create(
            {
                "name": "Payroll Read Denied",
                "login": "payroll-read-denied",
                "company_ids": [Command.set(self.env.company.ids)],
                "group_ids": [Command.set(self.env.ref("base.group_user").ids)],
            }
        )

        with self.assertRaises(AccessError):
            payment.with_user(reader).read(["state"])

    def test_ended_contract_with_current_profile_blocks_monthly_ter(self):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        self.env.invalidate_all()
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Stale Payroll Employee", "company_id": company.id}
        )
        employment = employee.version_id
        employment.write(
            {
                "contract_date_start": date(2024, 1, 1),
                "contract_date_end": date(2025, 12, 31),
                "wage": 10_000_000,
            }
        )
        self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "employee_category": "permanent",
                "recipient_category_source": "Employee file",
                "residency_scope": "domestic_resident",
                "residency_source": "2026 residence declaration",
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "tax_id_state": "no_valid_tax_id",
            }
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Payroll Employer",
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
        withholding_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_pph21_withholding"
        )
        structure = self.env["payroll.structure"].create(
            {
                "name": "Former Employee Payroll Structure",
                "rule_ids": [Command.set(withholding_rule.ids)],
            }
        )
        self.env.invalidate_all()
        payslip = self.env["payroll.payslip"].create(
            {
                "employee_id": employee.id,
                "contract_id": employment.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": date(2026, 4, 1),
                "date_to": date(2026, 4, 30),
                "l10n_id_pph21_payment_date": date(2026, 4, 30),
                "l10n_id_pph21_payment_method": "monthly",
                "l10n_id_pph21_payment_method_source": "April payroll schedule",
            }
        )

        message = (
            "Former-employee payments must use the reviewed irregular payment record"
        )
        with self.assertRaisesRegex(UserError, message):
            payslip.compute_sheet()
        with self.assertRaisesRegex(UserError, message):
            payslip.action_payslip_done()
