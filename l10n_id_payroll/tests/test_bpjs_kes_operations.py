from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.addons.base.tests.common import BaseCommon
from odoo.tests import Form
from odoo.tests.common import new_test_user


class TestBpjsKesOperation(BaseCommon):
    _test_user_groups = ("base.group_user", "hr.group_hr_user")

    def test_participant_change_has_seven_day_reporting_deadline(self):
        employee = self.env["hr.employee"].sudo().create({"name": "Sari"})
        operation = self.env["l10n.id.bpjs.kes.operation"].create(
            {
                "operation_type": "participant_change",
                "employee_id": employee.id,
                "participant_field": "Residential address",
                "participant_value": "Jl. Melati 17, Jakarta",
                "effective_date": date(2026, 12, 23),
                "description": "Participant address change",
                "source_evidence": "Worker notice 17",
            }
        )
        self.assertEqual(operation.deadline, date(2026, 12, 30))
        self.assertEqual(operation.state, "preparation")
        self.assertEqual(operation.history_ids.state, "preparation")
        self.assertEqual(
            operation.history_ids.participant_field, "Residential address"
        )
        self.assertEqual(
            operation.history_ids.participant_value, "Jl. Melati 17, Jakarta"
        )

    def test_participant_change_form_requires_and_keeps_the_new_value(self):
        Operation = self.env["l10n.id.bpjs.kes.operation"]
        employee = self.env["hr.employee"].sudo().create({"name": "Sari"})
        values = {
            "operation_type": "participant_change",
            "employee_id": employee.id,
            "effective_date": date(2026, 12, 23),
            "description": "Participant address change",
            "source_evidence": "Worker notice 18",
        }
        with self.assertRaises(ValidationError):
            Operation.create(values)
        with Form(Operation) as form:
            form.operation_type = "participant_change"
            form.employee_id = employee
            form.effective_date = date(2026, 12, 23)
            form.description = "Participant address change"
            form.source_evidence = "Worker notice 18"
            form.participant_field = "Residential address"
            form.participant_value = "Jl. Melati 18, Jakarta"
            self.assertEqual(form.deadline, date(2026, 12, 30))
        self.assertEqual(form.record.participant_field, "Residential address")
        self.assertEqual(form.record.participant_value, "Jl. Melati 18, Jakarta")
        self.assertEqual(
            form.record.history_ids[-1].participant_value,
            "Jl. Melati 18, Jakarta",
        )

    def test_manual_portal_outcomes_append_history(self):
        employee = self.env["hr.employee"].sudo().create({"name": "Rina"})
        operation = self.env["l10n.id.bpjs.kes.operation"].create(
            {
                "operation_type": "participant_change",
                "employee_id": employee.id,
                "participant_field": "Residential address",
                "participant_value": "Jl. Melati 18, Jakarta",
                "effective_date": date(2026, 12, 23),
                "description": "Participant address change",
                "source_evidence": "Worker notice 18",
                "agency_reference": "EDABU-18",
                "portal_evidence": "Prepared portal record 18",
            }
        )
        operation.action_record_submission()
        with self.assertRaises(ValidationError):
            operation.write({"participant_value": "Changed after submission"})
        operation.write({"portal_evidence": "Validation receipt 18"})
        operation.action_record_validation()
        operation.action_record_finalization()
        self.assertEqual(operation.state, "finalized")
        self.assertEqual(
            operation.history_ids.mapped("state"),
            ["preparation", "submitted", "submitted", "validated", "finalized"],
        )
        self.assertEqual(operation.history_ids[-1].agency_reference, "EDABU-18")
        self.assertEqual(
            operation.history_ids[1].portal_evidence, "Prepared portal record 18"
        )
        self.assertEqual(
            operation.history_ids[-1].portal_evidence, "Validation receipt 18"
        )
        with self.assertRaises(AccessError):
            operation.history_ids.write({"portal_evidence": "Overwritten evidence"})

    def test_wage_change_uses_the_same_seven_day_reporting_deadline(self):
        employee = self.env["hr.employee"].sudo().create({"name": "Budi"})
        operation = self.env["l10n.id.bpjs.kes.operation"].create(
            {
                "operation_type": "wage_change",
                "employee_id": employee.id,
                "wage": 8_500_000,
                "effective_date": date(2026, 12, 23),
                "description": "Monthly wage update",
                "source_evidence": "Signed wage update 19",
            }
        )
        employer = self.env["l10n.id.bpjs.kes.operation"].create(
            {
                "operation_type": "employer_registration",
                "effective_date": date(2026, 12, 23),
                "description": "Employer account registration",
                "source_evidence": "Employer form 19",
            }
        )
        self.assertEqual(operation.deadline, date(2026, 12, 30))
        self.assertFalse(employer.deadline)

    def test_bpjs_administrator_can_record_operations_without_payroll_access(self):
        administrator = new_test_user(
            self.env,
            login="bpjs_kes_operations_admin",
            groups="l10n_id_payroll.group_bpjs_kes_admin",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        self.env.invalidate_all()
        Operation = (
            self.env["l10n.id.bpjs.kes.operation"]
            .with_user(administrator)
            .with_context(allowed_company_ids=[self.env.company.id])
            .with_company(self.env.company)
        )
        operation = Operation.create(
            {
                "operation_type": "employer_registration",
                "effective_date": date(2026, 12, 23),
                "description": "Employer registration",
                "source_evidence": "Employer form 21",
            }
        )
        self.assertEqual(operation.user_id, administrator)
        self.assertEqual(operation.history_ids[-1].create_uid, administrator)
        self.assertFalse(administrator.has_group("payroll.group_payroll_user"))

    def test_operation_access_is_limited_to_allowed_companies(self):
        other_company = self.env["res.company"].sudo().create(
            {"name": "Outside BPJS Kesehatan Company"}
        )
        other_operation = self.env["l10n.id.bpjs.kes.operation"].sudo().create(
            {
                "company_id": other_company.id,
                "operation_type": "employer_registration",
                "effective_date": date(2026, 12, 23),
                "description": "Outside company registration",
                "source_evidence": "Outside employer form 22",
            }
        )
        administrator = new_test_user(
            self.env,
            login="bpjs_kes_company_scoped_admin",
            groups="l10n_id_payroll.group_bpjs_kes_admin",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        self.env.invalidate_all()
        Operation = (
            self.env["l10n.id.bpjs.kes.operation"]
            .with_user(administrator)
            .with_context(allowed_company_ids=[self.env.company.id])
        )
        self.assertFalse(Operation.search([("id", "=", other_operation.id)]))
        with self.assertRaises(AccessError):
            other_operation.with_user(administrator).read(["description"])

    def test_worker_operations_require_employee_and_form_shows_deadline(self):
        Operation = self.env["l10n.id.bpjs.kes.operation"]
        values = {
            "operation_type": "participant_registration",
            "effective_date": date(2026, 12, 23),
            "description": "Participant registration",
            "source_evidence": "Worker form 23",
        }
        with self.assertRaises(ValidationError):
            Operation.create(values)
        employee = self.env["hr.employee"].sudo().create({"name": "Dewi"})
        with Form(Operation) as form:
            form.operation_type = "participant_change"
            form.employee_id = employee
            form.effective_date = date(2026, 12, 23)
            form.description = "Participant registration"
            form.source_evidence = "Worker form 23"
            self.assertEqual(form.deadline, date(2026, 12, 30))
        self.assertEqual(form.record.employee_id, employee)
        self.assertEqual(form.record.deadline, date(2026, 12, 30))

    def test_rejected_operation_is_closed_and_keeps_its_evidence(self):
        operation = self.env["l10n.id.bpjs.kes.operation"].create(
            {
                "operation_type": "employer_update",
                "effective_date": date(2026, 12, 23),
                "description": "Employer profile update",
                "source_evidence": "Employer update form 24",
                "agency_reference": "EDABU-24",
                "portal_evidence": "Rejected for incomplete documents",
            }
        )
        operation.action_record_submission()
        operation.action_record_rejection()
        self.assertEqual(operation.state, "rejected")
        self.assertEqual(
            operation.history_ids.mapped("state"),
            ["preparation", "submitted", "rejected"],
        )
        self.assertEqual(
            operation.history_ids[-1].portal_evidence,
            "Rejected for incomplete documents",
        )
        with self.assertRaises(ValidationError):
            operation.write({"portal_evidence": "Replaced rejection evidence"})

    def test_operations_cannot_skip_or_reopen_portal_statuses(self):
        Operation = self.env["l10n.id.bpjs.kes.operation"]
        values = {
            "operation_type": "employer_registration",
            "effective_date": date(2026, 12, 23),
            "description": "Initial employer registration",
            "source_evidence": "Employer form 20",
            "agency_reference": "EDABU-20",
            "portal_evidence": "Submitted employer form 20",
        }
        with self.assertRaises(ValidationError):
            Operation.with_context(default_state="submitted").create(values)
        operation = Operation.create(values)
        with self.assertRaises(ValidationError):
            operation.write({"state": "validated"})
        operation.action_record_submission()
        with self.assertRaises(ValidationError):
            operation.write({"state": "finalized"})
        with self.assertRaises(ValidationError):
            operation.write({"description": "Replaced source"})
        operation.action_record_validation()
        operation.action_record_finalization()
        with self.assertRaises(ValidationError):
            operation.write({"portal_evidence": "Changed after finalization"})
        self.assertEqual(
            operation.history_ids.mapped("state"),
            ["preparation", "submitted", "validated", "finalized"],
        )
