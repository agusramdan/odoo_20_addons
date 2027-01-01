from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestActivityParticipantPayment(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def _make_classification(
        self, partner=None, recipient_category="activity_participant"
    ):
        company = self.env.company
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        company.sudo().currency_id = idr
        partner = partner or self.env["res.partner"].create(
            {"name": "Activity Participant"}
        )
        employer = self.env["l10n.id.payroll.pph21.employer"].create(
            {
                "name": "Activity Participant Withholding Employer",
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
                "recipient_category_source": "Activity participant review ACT-26-01",
                "payment_pattern": "one_time",
                "payment_pattern_source": "Activity award payment approval",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
                "tax_id_source": "Recipient tax record reviewed 2026-01-05",
            }
        )
        return company, partner, employer, classification

    def _make_payment(self, classification, **values):
        payment_values = {
            "payment_reference": "Voucher ACT-26-001",
            "classification_id": classification.id,
            "company_id": classification.company_id.id,
            "payment_date": date(2026, 1, 31),
            "activity_title": "Annual Innovation Challenge",
            "activity_date": date(2026, 1, 20),
            "activity_source": "Approved event record ACT-26-01",
            "participant_role": "activity_participant",
            "participant_role_source": "Event registration ACT-26-018",
            "payment_claim": "activity_award",
            "payment_claim_source": "Award committee decision AC-26-01",
            "gross_amount": 200_000_000,
        }
        payment_values.update(values)
        return self.env[
            "l10n.id.payroll.pph21.activity.participant.payment"
        ].create(payment_values)

    def test_activity_award_calculates_full_gross_and_freezes_context(self):
        company, partner, employer, classification = self._make_classification()
        self.assertEqual(classification.route_state, "activity_participant")
        payment = self._make_payment(classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.company_id, company)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.taxable_gross, 200_000_000)
        self.assertEqual(payment.taxable_base, 200_000_000)
        self.assertEqual(payment.calculation_method, "article17_full")
        self.assertEqual(payment.tax_amount_before_multiplier, 24_000_000)
        self.assertEqual(payment.withholding_amount, 24_000_000)
        self.assertEqual(payment.result_amount, -24_000_000)
        self.assertEqual(payment.recipient_category_snapshot, "activity_participant")
        self.assertEqual(
            payment.recipient_category_source_snapshot,
            "Activity participant review ACT-26-01",
        )
        self.assertEqual(payment.activity_title_snapshot, "Annual Innovation Challenge")
        self.assertEqual(
            payment.activity_source_snapshot, "Approved event record ACT-26-01"
        )
        self.assertEqual(payment.participant_role_snapshot, "activity_participant")
        self.assertEqual(payment.payment_claim_snapshot, "activity_award")
        self.assertEqual(payment.gross_amount_snapshot, 200_000_000)

        payment.action_confirm()
        classification.write(
            {"recipient_category_source": "Updated activity agreement evidence"}
        )

        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(
            payment.recipient_category_source_snapshot,
            "Activity participant review ACT-26-01",
        )
        self.assertEqual(
            payment.activity_source_snapshot, "Approved event record ACT-26-01"
        )
        with self.assertRaisesRegex(
            UserError, "confirmed activity-participant payment"
        ):
            payment.write({"gross_amount": 250_000_000})
        with self.assertRaisesRegex(
            UserError,
            "NPWP identity cannot change after a confirmed "
            "activity-participant payment",
        ):
            employer.write({"npwp": "456789012345678"})

    def test_nonresident_activity_award_uses_pph26_on_full_gross(self):
        _, partner, employer, classification = self._make_classification()
        classification.write(
            {
                "residency_scope": "non_resident",
                "residency_source": "Tax residence certificate NR-ACT-2026",
            }
        )
        payment = self._make_payment(classification)

        payment.action_calculate()

        self.assertEqual(payment.state, "calculated")
        self.assertEqual(payment.partner_id, partner)
        self.assertEqual(payment.employer_id, employer)
        self.assertEqual(payment.calculation_method, "pph26")
        self.assertEqual(payment.taxable_gross, 200_000_000)
        self.assertEqual(payment.taxable_base, 200_000_000)
        self.assertIn("20%", payment.legal_basis_snapshot)
        self.assertIn("domestic law", payment.legal_basis_snapshot)
        self.assertEqual(payment.withholding_amount, 40_000_000)
        self.assertEqual(payment.residency_scope_snapshot, "non_resident")
        self.assertEqual(
            payment.residency_source_snapshot,
            "Tax residence certificate NR-ACT-2026",
        )
        self.assertEqual(payment.recipient_category_snapshot, "activity_participant")
        self.assertEqual(payment.payment_pattern_snapshot, "one_time")
        self.assertEqual(payment.recipient_partner_snapshot_id, partner)
        self.assertEqual(payment.classification_employer_snapshot_id, employer)
        self.assertEqual(payment.nitku_snapshot, "3456789012345678901234")

        payment.action_confirm()
        self.assertEqual(payment.state, "confirmed")
        self.assertEqual(payment.recipient_category_snapshot, "activity_participant")

    def test_activity_award_blocks_missing_activity_context(self):
        _, _, _, classification = self._make_classification()
        payment = self._make_payment(
            classification,
            activity_title=False,
            activity_source=False,
        )

        with self.assertRaisesRegex(
            UserError, "activity name, date, and activity evidence"
        ):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_activity_award_blocks_missing_or_unsupported_role_and_claim(self):
        _, _, _, classification = self._make_classification()
        role_errors = (
            (False, "missing, ambiguous, or unsupported"),
            (
                "speaker",
                "Speaker and service-provider roles are not supported",
            ),
            (
                "service_provider",
                "Speaker and service-provider roles are not supported",
            ),
            ("other", "missing, ambiguous, or unsupported"),
        )
        for role, expected_error in role_errors:
            payment = self._make_payment(
                classification,
                participant_role=role,
                payment_reference=f"Voucher role {role or 'missing'}",
            )
            with self.subTest(role=role), self.assertRaisesRegex(
                UserError, expected_error
            ):
                payment.action_calculate()
            self.assertEqual(payment.state, "draft")
            self.assertEqual(payment.withholding_amount, 0)

        payment = self._make_payment(
            classification,
            payment_claim="expense_reimbursement",
            payment_reference="Voucher unsupported claim",
        )
        with self.assertRaisesRegex(UserError, "only a documented activity award"):
            payment.action_calculate()
        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_activity_award_blocks_bukan_pegawai_classification(self):
        _, _, _, classification = self._make_classification(
            recipient_category="bukan_pegawai"
        )
        payment = self._make_payment(classification)

        with self.assertRaisesRegex(UserError, "activity-participant classification"):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_activity_award_blocks_permanent_employee_standalone_route(self):
        company = self.env.company
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": "Permanent Activity Participant", "company_id": company.id}
        )
        employee.version_id.write({"contract_date_start": date(2026, 1, 1)})
        self.env["l10n.id.payroll.pph21.employee.profile"].create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "tax_subject_start_date": date(2026, 1, 1),
                "tax_subject_end_date": date(2026, 12, 31),
                "employee_category": "permanent",
                "ptkp_code": "TK/0",
                "ptkp_review_state": "reviewed",
                "residency_scope": "domestic_resident",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "3174010101900001",
            }
        )
        _, _, _, classification = self._make_classification(
            partner=employee.work_contact_id
        )
        payment = self._make_payment(classification)

        with self.assertRaisesRegex(
            UserError,
            "permanent employee of this PPh 21 payer.*employee payslip.*standalone",
        ):
            payment.action_calculate()

        self.assertEqual(payment.state, "draft")
        self.assertEqual(payment.withholding_amount, 0)

    def test_activity_payment_requires_assigned_employer_access(self):
        _, _, employer, classification = self._make_classification()
        payment = self._make_payment(classification)
        outsider = self.env["res.users"].create(
            {
                "name": "Unassigned Activity PPh Officer",
                "login": "activity-pph-unassigned-officer",
                "group_ids": [
                    Command.set(
                        [
                            self.env.ref("base.group_user").id,
                            self.env.ref("l10n_id_payroll.group_pph21_user").id,
                        ]
                    )
                ],
                "company_id": self.env.company.id,
                "company_ids": [Command.set(self.env.company.ids)],
            }
        )
        self.env.invalidate_all()

        self.assertNotIn(outsider, employer.user_ids)
        with self.assertRaises(AccessError):
            payment.with_user(outsider).read()
