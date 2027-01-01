from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestBukanPegawaiServicePayment(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def _make_classification(self, recipient_category="bukan_pegawai"):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        partner = self.env["res.partner"].create(
            {"name": "Bukan Pegawai Service Provider"}
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Bukan Pegawai Withholding Employer",
                "npwp": "234567890123456",
                "user_ids": [Command.set(self.env.user.ids)],
            }
        )
        self.env["l10n.id.payroll.pph21.employer.mapping"].create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": "2345678901234567890123",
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
                "residency_source": "2026 tax residence declaration",
                "recipient_category": recipient_category,
                "recipient_category_source": "Service agreement BP-2026-01",
                "payment_pattern": "one_time",
                "payment_pattern_source": "Approved service payment schedule",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
                "tax_id_source": "Recipient tax record reviewed 2026-01-05",
            }
        )
        return company, partner, employer, classification

    def _make_payment(self, classification, **values):
        payment_values = {
            "payment_reference": "Invoice BP-2026-01",
            "classification_id": classification.id,
            "company_id": classification.company_id.id,
            "payment_date": date(2026, 1, 31),
            "service_kind": "other_service",
            "gross_amount": 12_000_000,
        }
        payment_values.update(values)
        return self.env[
            "l10n.id.payroll.pph21.bukan.pegawai.payment"
        ].create(payment_values)

    def test_service_payment_calculates_half_supported_gross_and_freezes_result(self):
        _, partner, _, classification = self._make_classification()
        employee_profiles_before = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ].search([])
        payment = self._make_payment(classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.service_gross_base, 12_000_000)
        self.assertEqual(payment.taxable_base, 6_000_000)
        self.assertEqual(payment.calculation_method, "article17_half")
        self.assertEqual(payment.tax_id_multiplier, 1.0)
        self.assertEqual(payment.withholding_amount, 300_000)
        self.assertEqual(payment.result_amount, -300_000)
        self.assertEqual(payment.recipient_partner_snapshot_id, partner)
        self.assertEqual(
            payment.classification_employer_snapshot_id,
            classification.employer_id,
        )
        self.assertEqual(payment.classification_tax_year_snapshot, 2026)
        self.assertEqual(payment.recipient_category_snapshot, "bukan_pegawai")
        self.assertEqual(
            payment.recipient_category_source_snapshot,
            "Service agreement BP-2026-01",
        )
        self.assertEqual(
            self.env["l10n.id.payroll.pph21.employee.profile"].search([]),
            employee_profiles_before,
        )

        payment.action_confirm()
        classification.write(
            {"recipient_category_source": "Updated agreement evidence"}
        )

        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(
            payment.recipient_category_source_snapshot,
            "Service agreement BP-2026-01",
        )
        with self.assertRaisesRegex(UserError, "confirmed Bukan Pegawai payment"):
            payment.write({"gross_amount": 15_000_000})

    def test_nonresident_service_payment_uses_pph26_on_supported_gross(self):
        _, partner, employer, classification = self._make_classification()
        classification.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-2026-01",
            }
        )
        payment = self._make_payment(classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.service_gross_base, 12_000_000)
        self.assertEqual(payment.taxable_base, 12_000_000)
        self.assertEqual(payment.calculation_method, "pph26")
        self.assertIn("20%", payment.legal_basis_snapshot)
        self.assertIn("domestic law", payment.legal_basis_snapshot)
        self.assertEqual(payment.tax_amount_before_multiplier, 2_400_000)
        self.assertEqual(payment.withholding_amount, 2_400_000)
        self.assertEqual(payment.result_amount, -2_400_000)
        self.assertEqual(payment.residency_scope_snapshot, "non_resident")
        self.assertEqual(
            payment.residency_source_snapshot,
            "Tax residence certificate NR-2026-01",
        )
        self.assertEqual(payment.recipient_category_snapshot, "bukan_pegawai")
        self.assertEqual(payment.payment_pattern_snapshot, "one_time")
        self.assertEqual(payment.recipient_partner_snapshot_id, partner)
        self.assertEqual(payment.classification_employer_snapshot_id, employer)
        self.assertEqual(payment.nitku_snapshot, "2345678901234567890123")

        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(payment.recipient_partner_snapshot_id, partner)

    def test_nonresident_service_payment_uses_full_gross_with_documented_exclusions(
        self,
    ):
        _, _, _, classification = self._make_classification()
        classification.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-2026-02",
            }
        )
        payment = self._make_payment(
            classification,
            materials_amount=2_000_000,
            materials_invoice_evidence="Purchase invoice MAT-26-02",
        )

        payment.action_calculate()

        self.assertEqual(payment.gross_amount, 12_000_000)
        self.assertEqual(payment.service_gross_base, 12_000_000)
        self.assertEqual(payment.taxable_base, 12_000_000)
        self.assertEqual(payment.tax_amount_before_multiplier, 2_400_000)
        self.assertEqual(payment.withholding_amount, 2_400_000)
        self.assertEqual(payment.calculation_method, "pph26")

    def test_service_payment_blocks_unsupported_exclusion_without_invoice(self):
        _, _, _, classification = self._make_classification()
        payment = self._make_payment(
            classification,
            materials_amount=2_000_000,
        )

        with self.assertRaisesRegex(UserError, "purchase invoice"):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_documented_materials_are_excluded_from_other_service_gross(self):
        _, _, _, classification = self._make_classification()
        payment = self._make_payment(
            classification,
            materials_amount=2_000_000,
            materials_invoice_evidence="Purchase invoice MAT-26-01",
        )

        payment.action_calculate()

        self.assertEqual(payment.service_gross_base, 10_000_000)
        self.assertEqual(payment.taxable_base, 5_000_000)
        self.assertEqual(payment.withholding_amount, 250_000)

    def test_third_party_payment_is_excluded_only_when_separately_documented(self):
        _, _, _, classification = self._make_classification()
        payment = self._make_payment(
            classification,
            third_party_service_amount=2_000_000,
            third_party_separated_in_agreement=True,
            third_party_invoice_evidence="Third-party invoice TP-26-01",
            third_party_agreement_evidence="Agreement BP-2026-01, item 3",
            third_party_payment_evidence="Transfer receipt TP-26-01",
        )

        payment.action_calculate()

        self.assertEqual(payment.service_gross_base, 10_000_000)
        self.assertEqual(payment.taxable_base, 5_000_000)
        self.assertEqual(payment.withholding_amount, 250_000)

    def test_no_valid_tax_id_applies_statutory_multiplier(self):
        _, _, _, classification = self._make_classification()
        classification.write(
            {
                "tax_id_state": "no_valid_tax_id",
                "tax_id_type": False,
                "tax_id_number": False,
            }
        )
        payment = self._make_payment(classification)

        payment.action_calculate()

        self.assertEqual(payment.tax_amount_before_multiplier, 300_000)
        self.assertEqual(payment.tax_id_multiplier, 1.2)
        self.assertEqual(payment.withholding_amount, 360_000)

    def test_service_payment_blocks_recipient_outside_supported_route(self):
        _, _, _, classification = self._make_classification(
            recipient_category="activity_participant"
        )
        payment = self._make_payment(classification)

        with self.assertRaisesRegex(UserError, "Bukan Pegawai service-payment"):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)
