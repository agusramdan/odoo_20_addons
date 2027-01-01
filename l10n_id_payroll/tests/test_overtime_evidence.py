from datetime import date, datetime

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestOvertimeEvidence(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_overtime_evidence_requires_complete_evidence_before_review(self):
        company = self.env.company
        hr_user = new_test_user(
            self.env,
            login="overtime_evidence_hr_user",
            groups="hr.group_hr_user,payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        unrelated_user = new_test_user(
            self.env,
            login="overtime_evidence_unrelated_user",
            groups="base.group_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        employee = self.env["hr.employee"].create(
            {"name": "Overtime Evidence Employee", "company_id": company.id}
        )
        contract = employee.version_id
        contract.write(
            {
                "contract_date_start": date(2026, 1, 1),
                "wage": 1_000_000,
            }
        )
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": "Overtime Evidence Structure",
                "code": "OVERTIME_EVIDENCE",
                "company_id": company.id,
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "name": "December 2026",
                "employee_id": employee.id,
                "contract_id": contract.id,
                "struct_id": structure.id,
                "company_id": company.id,
                "date_from": date(2026, 12, 1),
                "date_to": date(2026, 12, 31),
            }
        )

        self.env.invalidate_all()
        evidence_model = (
            self.env["l10n.id.payroll.overtime.evidence"]
            .with_user(hr_user)
            .with_company(company)
        )
        with Form(evidence_model) as evidence_form:
            evidence_form.payslip_id = payslip
            evidence = evidence_form.save()

        self.assertEqual(evidence.payslip_id, payslip)
        self.assertEqual(evidence.employee_id, employee)
        self.assertEqual(evidence.period_start, payslip.date_from)
        self.assertEqual(evidence.period_end, payslip.date_to)
        self.assertEqual(evidence.evidence_status, "incomplete")
        self.assertIn("Overtime instruction", evidence.missing_evidence)
        self.assertIn("Scheduled time", evidence.missing_evidence)
        self.assertIn("Actual time", evidence.missing_evidence)
        self.assertIn("Worker agreement", evidence.missing_evidence)
        self.assertEqual(payslip.l10n_id_overtime_evidence_ids, evidence)

        with self.assertRaisesRegex(UserError, "Complete the overtime evidence"):
            evidence.action_review()

        with self.assertRaises(AccessError):
            evidence.with_user(unrelated_user).check_access("read")

        with Form(evidence) as evidence_form:
            evidence_form.instruction = (
                "Written instruction to work beyond the scheduled shift."
            )
            evidence_form.scheduled_start = datetime(2026, 12, 12, 18)
            evidence_form.scheduled_end = datetime(2026, 12, 12, 20)
            evidence_form.actual_start = datetime(2026, 12, 12, 18, 5)
            evidence_form.actual_end = datetime(2026, 12, 12, 19, 55)
            evidence_form.worker_agreement = "agreed"
            evidence_form.worker_agreement_at = datetime(2026, 12, 12, 17, 45)
            evidence_form.worker_agreement_reference = "Signed electronic consent 42"
            evidence = evidence_form.save()

        self.assertEqual(evidence.evidence_status, "complete")
        self.assertFalse(evidence.missing_evidence)
        evidence.action_review()
        self.assertEqual(evidence.state, "reviewed")
        self.assertEqual(evidence.reviewed_by_id, hr_user)
        self.assertTrue(evidence.reviewed_at)
        evidence.write({"worker_agreement_reference": "Updated electronic consent 42"})
        self.assertEqual(evidence.state, "draft")
        self.assertFalse(evidence.reviewed_by_id)
        self.assertFalse(evidence.reviewed_at)
        evidence.action_review()
        self.assertEqual(evidence.state, "reviewed")
        self.assertEqual(payslip.l10n_id_overtime_evidence_ids, evidence)
