from datetime import date

from psycopg2 import IntegrityError
from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21PensionPayment(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def _make_profile(
        self,
        recipient_category="ongoing_pension_income",
        payment_pattern="monthly",
        partner=None,
        create_profile=True,
    ):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        partner = partner or self.env["res.partner"].create(
            {"name": "Pension Recipient"}
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Pension Withholding Employer",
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
                "partner_id": partner.id,
                "company_id": company.id,
                "employer_id": employer.id,
                "tax_year": 2026,
                "residency_scope": "domestic_resident",
                "residency_source": "Tax residence declaration 2026",
                "recipient_category": recipient_category,
                "recipient_category_source": "Pension agreement PEN-26-01",
                "payment_pattern": payment_pattern,
                "payment_pattern_source": "Periodic pension schedule",
            }
        )
        profile = self.env["l10n.id.payroll.pph21.pension.profile"]
        if create_profile:
            profile = profile.create(
                {
                    "partner_id": partner.id,
                    "employer_id": employer.id,
                    "tax_year": 2026,
                    "tax_subject_start_date": date(2026, 1, 1),
                    "tax_subject_end_date": date(2026, 12, 31),
                    "pension_period_start_date": date(2026, 1, 1),
                    "pension_period_end_date": date(2026, 12, 31),
                    "pension_provider_name": "National Pension Fund",
                    "pension_provider_reference": "PF-018",
                    "pension_provider_npwp": "456789012345678",
                    "pension_provider_source": "Pension certificate PF-2026-018",
                    "ptkp_code": "TK/0",
                    "ptkp_review_state": "reviewed",
                    "ptkp_source": "Recipient PTKP declaration 2026",
                    "tax_id_state": "valid",
                    "tax_id_type": "nik",
                    "tax_id_number": "3174010101900001",
                    "tax_id_source": "Recipient NIK verified 2026-01-05",
                }
            )
        else:
            profile = self.env["l10n.id.payroll.pph21.pension.profile"]
        return company, partner, employer, classification, profile

    def _make_payment(self, profile, classification, **values):
        payment_values = {
            "profile_id": profile.id,
            "classification_id": classification.id,
            "company_id": classification.company_id.id,
            "payment_type": "periodic_pension",
            "payment_reference": "Pension voucher PEN-2026-01",
            "payment_date": date(2026, 1, 31),
            "source_evidence": "Pension statement PF-2026-01",
            "gross_amount": 10_000_000,
        }
        payment_values.update(values)
        return self.env["l10n.id.payroll.pph21.pension.payment"].create(
            payment_values
        )

    def _confirm_periodic_payment(self, profile, classification, month, **values):
        payment = self._make_payment(
            profile,
            classification,
            payment_reference=f"Pension voucher PEN-2026-{month:02d}",
            payment_date=date(2026, month, 28),
            **values,
        )
        payment.action_calculate()
        payment.action_confirm()
        return payment

    def _religious_contribution_values(self, amount, through_payer=True):
        return {
            "religious_contribution_claimed": True,
            "religious_contribution_amount": amount,
            "religious_contribution_paid_through_payer": through_payer,
            "religious_contribution_payment_evidence": "Pension deduction proof PC-2026",
            "religious_contribution_recipient_name": "Authorized Religious Institution",
            "religious_contribution_recipient_npwp": "123456789012345",
            "religious_contribution_recipient_authorized": True,
            "religious_contribution_recipient_authorization_evidence": (
                "Government authorization record ORG-2026"
            ),
            "religious_contribution_obligation_amount": amount,
            "religious_contribution_obligation_evidence": (
                "Recipient obligation statement OBL-2026"
            ),
            "religious_contribution_no_fiscal_loss_reviewed": True,
            "religious_contribution_no_fiscal_loss_evidence": (
                "Annual no-loss review TAX-2026"
            ),
        }

    def test_periodic_pension_uses_monthly_ter_and_freezes_payee_inputs(self):
        company, partner, employer, classification, profile = self._make_profile()
        payment = self._make_payment(profile, classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.company_id, company)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.tax_period, date(2026, 1, 1))
        self.assertEqual(payment.taxable_gross, 10_000_000)
        self.assertEqual(payment.calculation_method, "monthly_ter")
        self.assertEqual(payment.ter_rate_percent, 2.0)
        self.assertEqual(payment.tax_amount_before_multiplier, 200_000)
        self.assertEqual(payment.withholding_amount, 200_000)
        self.assertEqual(payment.result_amount, -200_000)
        self.assertEqual(payment.recipient_category_snapshot, "ongoing_pension_income")
        self.assertEqual(
            payment.recipient_category_source_snapshot,
            "Pension agreement PEN-26-01",
        )
        self.assertEqual(payment.ptkp_code_snapshot, "TK/0")
        self.assertEqual(payment.pension_provider_name_snapshot, "National Pension Fund")
        self.assertEqual(payment.pension_profile_id_snapshot, profile)
        self.assertEqual(
            payment.source_evidence_snapshot, "Pension statement PF-2026-01"
        )

        payment.action_confirm()
        profile.write({"ptkp_source": "Corrected recipient PTKP declaration"})

        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(payment.ptkp_source_snapshot, "Recipient PTKP declaration 2026")
        self.assertEqual(payment.source_evidence_snapshot, "Pension statement PF-2026-01")
        with self.assertRaisesRegex(UserError, "identity cannot change"):
            profile.write({"pension_provider_reference": "PF-CORRECTED"})
        with self.assertRaisesRegex(UserError, "confirmed pension payment cannot be changed"):
            payment.write({"gross_amount": 12_000_000})

    def test_nonresident_periodic_pension_uses_pph26_gross(self):
        _, partner, employer, classification, profile = self._make_profile()
        classification.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-PENSION-2026",
            }
        )
        payment = self._make_payment(profile, classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.calculation_method, "pph26")
        self.assertEqual(payment.recipient_category_snapshot, "ongoing_pension_income")
        self.assertEqual(payment.payment_pattern_snapshot, "monthly")
        self.assertEqual(payment.taxable_gross, 10_000_000)
        self.assertEqual(payment.taxable_base, 10_000_000)
        self.assertEqual(payment.withholding_amount, 2_000_000)
        self.assertIn("20%", payment.legal_basis_snapshot)
        self.assertEqual(payment.residency_scope_snapshot, "non_resident")
        self.assertEqual(payment.employer_npwp_snapshot, "0345678901234567")
        self.assertEqual(payment.nitku_snapshot, "3456789012345678901234")
        self.assertEqual(
            payment.residency_source_snapshot,
            "Tax residence certificate NR-PENSION-2026",
        )

        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")


    def test_december_period_reconciles_annual_pension_cost_and_prior_withholding(self):
        _, _, _, classification, profile = self._make_profile()
        for month in range(1, 12):
            self._confirm_periodic_payment(profile, classification, month)

        final_payment = self._make_payment(
            profile,
            classification,
            payment_reference="Pension voucher PEN-2026-12",
            payment_date=date(2026, 12, 31),
        )
        final_payment.action_calculate()

        self.assertTrue(final_payment.is_final_period)
        self.assertEqual(final_payment.calculation_method, "final_reconciliation")
        self.assertEqual(final_payment.annual_taxable_gross, 120_000_000)
        self.assertEqual(final_payment.pension_cost_amount, 2_400_000)
        self.assertEqual(final_payment.annual_permitted_deduction, 2_400_000)
        self.assertEqual(final_payment.annual_net_income, 117_600_000)
        self.assertEqual(final_payment.ptkp_amount_snapshot, 54_000_000)
        self.assertEqual(final_payment.prior_withholding_amount, 2_200_000)
        self.assertEqual(final_payment.tax_amount_before_multiplier, 3_540_000)
        self.assertEqual(final_payment.withholding_amount, 1_340_000)

    def test_cessation_period_reconciles_partial_year_pension(self):
        _, _, _, classification, profile = self._make_profile()
        profile.write(
            {
                "tax_subject_end_date": date(2026, 8, 31),
                "pension_period_end_date": date(2026, 8, 31),
            }
        )
        for month in range(1, 8):
            self._confirm_periodic_payment(profile, classification, month)

        final_payment = self._make_payment(
            profile,
            classification,
            payment_reference="Pension voucher PEN-2026-08",
            payment_date=date(2026, 8, 31),
        )
        final_payment.action_calculate()

        self.assertTrue(final_payment.is_final_period)
        self.assertEqual(final_payment.tax_subject_months, 8)
        self.assertEqual(final_payment.annual_taxable_gross, 80_000_000)
        self.assertEqual(final_payment.pension_cost_amount, 1_600_000)
        self.assertEqual(final_payment.annual_net_income, 78_400_000)
        self.assertEqual(final_payment.annualized_net_income, 117_600_000)
        self.assertEqual(final_payment.prior_withholding_amount, 1_400_000)
        self.assertEqual(final_payment.withholding_amount, 960_000)

    def test_valid_mandatory_contribution_paid_through_payer_reduces_final_base(self):
        _, _, _, classification, profile = self._make_profile()
        for month in range(1, 12):
            self._confirm_periodic_payment(profile, classification, month)

        final_payment = self._make_payment(
            profile,
            classification,
            payment_reference="Pension voucher PEN-2026-12",
            payment_date=date(2026, 12, 31),
            **self._religious_contribution_values(1_200_000),
        )
        final_payment.action_calculate()

        self.assertEqual(final_payment.annual_taxable_gross, 120_000_000)
        self.assertEqual(final_payment.pension_cost_amount, 2_400_000)
        self.assertEqual(final_payment.religious_contribution_claimed_amount, 1_200_000)
        self.assertEqual(final_payment.religious_contribution_eligible_amount, 1_200_000)
        self.assertEqual(final_payment.religious_contribution_deductible_amount, 1_200_000)
        self.assertEqual(final_payment.annual_permitted_deduction, 3_600_000)
        self.assertEqual(final_payment.annual_net_income, 116_400_000)
        self.assertEqual(final_payment.tax_amount_before_multiplier, 3_360_000)
        self.assertEqual(final_payment.withholding_amount, 1_160_000)

    def test_contribution_outside_pension_payer_is_not_deducted(self):
        _, _, _, classification, profile = self._make_profile()
        for month in range(1, 12):
            self._confirm_periodic_payment(profile, classification, month)

        final_payment = self._make_payment(
            profile,
            classification,
            payment_reference="Pension voucher PEN-2026-12",
            payment_date=date(2026, 12, 31),
            **self._religious_contribution_values(1_200_000, through_payer=False),
        )
        final_payment.action_calculate()

        self.assertEqual(final_payment.religious_contribution_eligible_amount, 0)
        self.assertEqual(final_payment.religious_contribution_deductible_amount, 0)
        self.assertEqual(final_payment.annual_permitted_deduction, 2_400_000)
        self.assertEqual(final_payment.withholding_amount, 1_340_000)

    def test_incomplete_claimed_contribution_evidence_blocks_calculation(self):
        _, _, _, classification, profile = self._make_profile()
        payment = self._make_payment(
            profile,
            classification,
            religious_contribution_claimed=True,
            religious_contribution_amount=100_000,
            religious_contribution_paid_through_payer=True,
        )

        with self.assertRaisesRegex(
            UserError, "Complete the mandatory religious contribution evidence"
        ):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_pension_profile_key_is_payee_payer_provider_and_year(self):
        _, _, _, _, profile = self._make_profile()

        with self.assertRaises(IntegrityError), self.cr.savepoint():
            self.env["l10n.id.payroll.pph21.pension.profile"].create(
                {
                    "partner_id": profile.partner_id.id,
                    "employer_id": profile.employer_id.id,
                    "tax_year": profile.tax_year,
                    "pension_provider_name": profile.pension_provider_name,
                    "pension_provider_reference": profile.pension_provider_reference,
                    "pension_provider_source": profile.pension_provider_source,
                    "ptkp_code": profile.ptkp_code,
                    "ptkp_review_state": "reviewed",
                    "ptkp_source": profile.ptkp_source,
                    "tax_id_state": profile.tax_id_state,
                    "tax_id_type": profile.tax_id_type,
                    "tax_id_number": profile.tax_id_number,
                    "tax_id_source": profile.tax_id_source,
                }
            )

    def test_current_employee_withdrawal_uses_full_gross_and_allows_repeated_payments(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Current Pension Participant", "company_id": company.id}
        )
        employee.version_id.write({"contract_date_start": date(2026, 1, 1)})
        _, partner, _, classification, _ = self._make_profile(
            recipient_category="pension_benefit_withdrawal_during_employment",
            payment_pattern="one_time",
            partner=employee.work_contact_id,
            create_profile=False,
        )
        self.assertEqual(partner, employee.work_contact_id)
        classification.write(
            {
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
                "tax_id_source": "Employee NIK verified 2026-01-05",
            }
        )
        payment_values = {
            "classification_id": classification.id,
            "company_id": company.id,
            "employee_id": employee.id,
            "payment_type": "partial_withdrawal",
            "payment_reference": "Pension withdrawal PEN-WD-01",
            "payment_date": date(2026, 4, 30),
            "source_evidence": "Withdrawal voucher WD-01",
            "withdrawal_program_name": "Employer Pension Program",
            "withdrawal_source_evidence": "Benefit statement BS-01",
            "current_employment_evidence": "Active employee contract CT-01",
            "gross_amount": 200_000_000,
        }
        payment = self.env["l10n.id.payroll.pph21.pension.payment"].create(
            payment_values
        )

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.calculation_method, "article17_full")
        self.assertEqual(payment.taxable_gross, 200_000_000)
        self.assertEqual(payment.taxable_base, 200_000_000)
        self.assertEqual(payment.tax_amount_before_multiplier, 24_000_000)
        self.assertEqual(payment.withholding_amount, 24_000_000)
        payment.action_confirm()

        repeated_payment = self.env[
            "l10n.id.payroll.pph21.pension.payment"
        ].create(
            {
                **payment_values,
                "payment_reference": "Pension withdrawal PEN-WD-02",
                "source_evidence": "Withdrawal voucher WD-02",
                "withdrawal_source_evidence": "Benefit statement BS-02",
            }
        )
        repeated_payment.action_calculate()

        self.assertEqual(repeated_payment.taxable_gross, 200_000_000)
        self.assertEqual(repeated_payment.calculation_method, "article17_full")
        self.assertEqual(repeated_payment.withholding_amount, 24_000_000)

    def test_current_employee_withdrawal_blocks_missing_employment_evidence(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Current Pension Participant", "company_id": company.id}
        )
        employee.version_id.write({"contract_date_start": date(2026, 1, 1)})
        _, _, _, classification, _ = self._make_profile(
            recipient_category="pension_benefit_withdrawal_during_employment",
            payment_pattern="one_time",
            partner=employee.work_contact_id,
            create_profile=False,
        )
        classification.write(
            {
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
                "tax_id_source": "Employee NIK verified 2026-01-05",
            }
        )
        payment = self.env["l10n.id.payroll.pph21.pension.payment"].create(
            {
                "classification_id": classification.id,
                "company_id": company.id,
                "employee_id": employee.id,
                "payment_type": "partial_withdrawal",
                "payment_reference": "Pension withdrawal PEN-WD-MISSING",
                "payment_date": date(2026, 4, 30),
                "source_evidence": "Withdrawal voucher WD-MISSING",
                "withdrawal_program_name": "Employer Pension Program",
                "withdrawal_source_evidence": "Benefit statement BS-MISSING",
                "gross_amount": 200_000_000,
            }
        )

        with self.assertRaisesRegex(
            UserError, "evidence that the recipient remains employed"
        ):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_nonresident_current_employee_withdrawal_uses_full_pph26_gross(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Non-Resident Pension Participant", "company_id": company.id}
        )
        employee.version_id.write({"contract_date_start": date(2026, 1, 1)})
        _, partner, employer, classification, _ = self._make_profile(
            recipient_category="pension_benefit_withdrawal_during_employment",
            payment_pattern="one_time",
            partner=employee.work_contact_id,
            create_profile=False,
        )
        self.assertEqual(partner, employee.work_contact_id)
        classification.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-WD-2026",
            }
        )
        payment = self.env["l10n.id.payroll.pph21.pension.payment"].create(
            {
                "classification_id": classification.id,
                "company_id": company.id,
                "employee_id": employee.id,
                "payment_type": "partial_withdrawal",
                "payment_reference": "Pension withdrawal NR-WD-01",
                "payment_date": date(2026, 4, 30),
                "source_evidence": "Withdrawal voucher NR-WD-01",
                "withdrawal_program_name": "Employer Pension Program",
                "withdrawal_source_evidence": "Benefit statement NR-BS-01",
                "current_employment_evidence": "Active employee contract NR-CT-01",
                "gross_amount": 200_000_000,
            }
        )

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.calculation_method, "pph26")
        self.assertEqual(
            payment.recipient_category_snapshot,
            "pension_benefit_withdrawal_during_employment",
        )
        self.assertEqual(payment.payment_pattern_snapshot, "one_time")
        self.assertEqual(payment.taxable_gross, 200_000_000)
        self.assertEqual(payment.taxable_base, 200_000_000)
        self.assertEqual(payment.withholding_amount, 40_000_000)
        self.assertIn("20%", payment.legal_basis_snapshot)
        self.assertEqual(payment.residency_scope_snapshot, "non_resident")
        self.assertEqual(payment.employer_npwp_snapshot, "0345678901234567")
        self.assertEqual(payment.nitku_snapshot, "3456789012345678901234")

        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")
