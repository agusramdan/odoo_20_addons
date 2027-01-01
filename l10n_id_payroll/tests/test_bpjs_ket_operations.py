from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsKetOperation(BaseCommon):
    _test_user_groups = ("base.group_user", "hr.group_hr_user")

    def test_prepare_employer_registration_before_npp_is_issued(self):
        with Form(self.env["l10n.id.bpjs.ket.operation"]) as form:
            form.operation_type = "employer_registration"
            form.effective_date = date(2026, 12, 1)
            form.description = "Register Jakarta branch"
            form.source_evidence = "Employer file REG-26"
        operation = form.record
        self.assertEqual(operation.company_id, self.env.company)
        self.assertEqual(operation.user_id, self.env.user)
        self.assertEqual(operation.state, "preparation")
        self.assertFalse(operation.npp)
        self.assertFalse(operation.deadline)

    def test_changes_retain_exact_reporting_unit_and_employee(self):
        employee = self.env["hr.employee"].create({"name": "Sari"})
        Operation = self.env["l10n.id.bpjs.ket.operation"]
        for kind in (
            "employer_update",
            "participant_registration",
            "participant_change",
            "employment_change",
            "wage_change",
        ):
            with Form(Operation) as form:
                form.operation_type = kind
                form.effective_date = date(2026, 12, 1)
                form.npp = "00AB123"
                form.division = "003"
                form.description = "December change"
                form.source_evidence = "HR file 2026/55"
                if kind != "employer_update":
                    form.employee_id = employee
                if kind == "participant_change":
                    form.participant_field = "Residential address"
                    form.participant_value = "Jl. Melati 23, Bandung"
                if kind == "wage_change":
                    form.wage = 8_000_000
            operation = form.record
            self.assertEqual((operation.npp, operation.division), ("00AB123", "003"))
            self.assertFalse(operation.deadline)
            if kind == "wage_change":
                self.assertEqual(operation.employee_id, employee)
                self.assertEqual(operation.wage, 8_000_000)
                with self.assertRaises(ValidationError):
                    operation.write({"wage": 0})
            with self.assertRaises(ValidationError):
                operation.write({"division": " "})
            with self.assertRaises(ValidationError):
                worker_id = employee.id if kind == "employer_update" else False
                operation.write({"employee_id": worker_id})

    def _employer_update(self):
        return self.env["l10n.id.bpjs.ket.operation"].create({
            "operation_type": "employer_update",
            "npp": "00AB123",
            "division": "002",
            "effective_date": "2026-12-01",
            "description": "Change employer address",
            "source_evidence": "Registry notice 302",
        })

    def test_deadline_requires_verified_ketenagakerjaan_evidence(self):
        operation = self._employer_update()
        deadline = date(2026, 12, 11)
        with self.assertRaises(ValidationError):
            operation.write({"deadline": deadline})
        with Form(operation) as form:
            form.deadline = deadline
            form.deadline_source = "AR notice 615 for 00AB123 / 002"
            form.deadline_verified = True
        self.assertEqual(operation.deadline, deadline)
        with self.assertRaises(ValidationError):
            operation.write({"deadline_source": " "})
        with self.assertRaises(ValidationError):
            operation.write({"deadline_verified": False})

    def test_manual_submission_validation_and_finalization(self):
        operation = self._employer_update()
        with self.assertRaises(ValidationError):
            operation.write({"state": "finalized"})
        with self.assertRaises(ValidationError):
            operation.action_record_submission()
        with Form(operation) as form:
            form.agency_reference = "SIPP-027"
            form.portal_evidence = "Receipt 27"
        operation.action_record_submission()
        self.assertEqual(operation.state, "submitted")
        with self.assertRaises(ValidationError):
            operation.write({"source_evidence": "Changed after submission"})
        operation.action_record_validation()
        self.assertEqual(operation.state, "validated")
        operation.action_record_finalization()
        self.assertEqual(operation.state, "finalized")
        with self.assertRaises(ValidationError):
            operation.write({"agency_reference": "Replacement"})
        with self.assertRaises(ValidationError):
            operation.action_record_rejection()

    def test_rejection_preserves_evidence_and_history_by_user_and_time(self):
        operation = self._employer_update()
        operation.write({"agency_reference": "SIPP-015", "portal_evidence": "Filed"})
        operation.action_record_submission()
        operation.portal_evidence = "Rejected - address mismatch"
        operation.action_record_rejection()
        history = operation.history_ids
        self.assertEqual(history.mapped("state"), [
            "preparation", "preparation", "submitted", "submitted", "rejected",
        ])
        self.assertEqual(history[2].portal_evidence, "Filed")
        self.assertEqual(history[-1].portal_evidence, "Rejected - address mismatch")
        self.assertEqual(history[-1].create_uid, self.env.user)
        self.assertTrue(history[-1].create_date)
        with self.assertRaises(AccessError):
            history[-1].write({"portal_evidence": "Forged"})
        with self.assertRaises(AccessError):
            history.unlink()
        with self.assertRaises(AccessError):
            operation.unlink()

    def test_history_is_scoped_to_company_and_hr(self):
        operation = self._employer_update()
        other = self.env["res.company"].sudo().create({"name": "Other employer"})
        for login, company, groups in (
            ("ket_other", other, "hr.group_hr_user"),
            ("ket_internal", self.env.company, "base.group_user"),
        ):
            user = new_test_user(
                self.env,
                login=login,
                groups=groups,
                company_id=company.id,
                company_ids=[Command.set([company.id])],
            )
            with self.assertRaises(AccessError):
                operation.with_user(user).read(["source_evidence"])
            with self.assertRaises(AccessError):
                operation.history_ids.with_user(user).read(["source_evidence"])
            with self.assertRaises(AccessError):
                operation.with_user(user).action_record_submission()
        with self.assertRaises(ValidationError):
            operation.write({"company_id": other.id})
        with self.assertRaises(ValidationError):
            self.env["l10n.id.bpjs.ket.operation"].with_context(
                default_state="finalized",
            ).create({
                "operation_type": "employer_registration",
                "effective_date": "2026-12-01",
                "description": "Registration",
                "source_evidence": "Letter",
                "agency_reference": "REF",
                "portal_evidence": "Proof",
                "npp": "ABC",
                "division": "001",
            })

    def test_issued_npp_and_division_required_before_registration_validation(self):
        operation = self.env["l10n.id.bpjs.ket.operation"].create({
            "operation_type": "employer_registration",
            "effective_date": "2026-12-01",
            "description": "Initial enrollment",
            "source_evidence": "Registration document 20",
            "agency_reference": "BPJS-113",
            "portal_evidence": "Acknowledgment 113",
        })
        operation.action_record_submission()
        with self.assertRaises(ValidationError):
            operation.action_record_validation()
        with Form(operation) as form:
            form.npp = "000703"
            form.division = "01"
        operation.action_record_validation()
        operation.action_record_finalization()
        self.assertEqual(operation.history_ids[-1].division, "01")
        self.assertFalse(operation.history_ids[0].npp)

    def test_bpjs_administrator_can_manage_employer_work_without_payroll(self):
        admin = new_test_user(
            self.env,
            login="ket_admin",
            groups="l10n_id_payroll.group_bpjs_ket_admin",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        operation = self._employer_update()
        self.env.invalidate_all()
        operation = operation.with_user(admin)
        with Form(operation) as form:
            form.user_id = admin
            form.agency_reference = "AR-25"
            form.portal_evidence = "SIPP receipt 25"
        operation.action_record_submission()
        self.assertEqual(operation.history_ids[-1].create_uid, admin)
        self.assertEqual(operation.user_id, admin)
        self.assertFalse(admin.has_group("payroll.group_payroll_user"))

    def test_reverify_deadline_after_changing_its_basis(self):
        operation = self._employer_update()
        operation.write({
            "deadline": "2026-12-11",
            "deadline_source": "Agency instruction 42",
            "deadline_verified": True,
        })
        with self.assertRaises(ValidationError):
            operation.write({"deadline": "2026-12-21"})
        with self.assertRaises(ValidationError):
            operation.write({"effective_date": "2026-12-08"})
        with self.assertRaises(ValidationError):
            operation.write({"source_evidence": "   "})
        with self.assertRaises(AccessError):
            operation.history_ids[:1].copy()

    def test_participant_change_requires_a_worker_in_the_same_company(self):
        employee = self.env["hr.employee"].create({"name": "Sari"})
        values = {
            "operation_type": "participant_change",
            "effective_date": "2026-12-01",
            "npp": "123",
            "division": "001",
            "participant_field": "Residential address",
            "participant_value": "Jl. Melati 47, Bandung",
            "description": "Address change",
            "source_evidence": "Worker notice 47",
        }
        Operation = self.env["l10n.id.bpjs.ket.operation"]
        with self.assertRaises(ValidationError):
            Operation.create(values)
        other = self.env["res.company"].sudo().create({"name": "Other employer"})
        with self.assertRaises(UserError):
            Operation.sudo().create(
                dict(values, company_id=other.id, employee_id=employee.id)
            )
        with self.assertRaises(ValidationError):
            Operation.create(dict(
                values,
                employee_id=employee.id,
                participant_field=False,
                participant_value=False,
            ))
        operation = Operation.create(dict(values, employee_id=employee.id))
        self.assertEqual(operation.history_ids.employee_id, employee)
        self.assertEqual(
            operation.history_ids.participant_field, "Residential address"
        )
        self.assertEqual(
            operation.history_ids.participant_value, "Jl. Melati 47, Bandung"
        )
        self.assertFalse(operation.deadline)

    def test_participant_change_form_keeps_new_value_after_submission(self):
        employee = self.env["hr.employee"].create({"name": "Rina"})
        with Form(self.env["l10n.id.bpjs.ket.operation"]) as form:
            form.operation_type = "participant_change"
            form.employee_id = employee
            form.npp = "00AB123"
            form.division = "003"
            form.effective_date = date(2026, 12, 1)
            form.participant_field = "Residential address"
            form.participant_value = "Jl. Melati 48, Bandung"
            form.description = "Address change"
            form.source_evidence = "Worker notice 48"
        operation = form.record
        self.assertEqual(
            operation.history_ids[-1].participant_value,
            "Jl. Melati 48, Bandung",
        )
        with Form(operation) as form:
            form.agency_reference = "SIPP-048"
            form.portal_evidence = "Receipt 48"
        operation.action_record_submission()
        with self.assertRaises(ValidationError):
            operation.write({"participant_value": "Changed after submission"})
        self.assertEqual(
            operation.history_ids[-1].participant_value,
            "Jl. Melati 48, Bandung",
        )

    def test_participant_registration_can_record_existing_worker_kpj(self):
        employee = self.env["hr.employee"].create({"name": "Sari Existing Member"})
        with Form(self.env["l10n.id.bpjs.ket.operation"]) as form:
            form.operation_type = "participant_registration"
            form.employee_id = employee
            form.npp = "00AB123"
            form.division = "003"
            form.effective_date = date(2026, 12, 1)
            form.participant_field = "KPJ"
            form.participant_value = "17012345008"
            form.description = "Register existing BPJS participant"
            form.source_evidence = "Worker participant card reviewed"
        operation = form.record

        self.assertEqual(operation.participant_field, "KPJ")
        self.assertEqual(operation.participant_value, "17012345008")
        self.assertEqual(operation.history_ids[-1].participant_value, "17012345008")
        self.assertEqual(operation.history_ids[-1].effective_date, date(2026, 12, 1))
        self.assertEqual(
            operation.history_ids[-1].source_evidence,
            "Worker participant card reviewed",
        )
