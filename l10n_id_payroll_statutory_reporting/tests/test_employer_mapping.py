from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestStatutoryEmployerMapping(BaseCommon):
    def _verified_employer_and_mapping(self, company=None, suffix="13"):
        employer = self.env["l10n.id.statutory.employer"].sudo().create(
            {
                "name": "Example Legal Employer " + suffix,
                "legal_reference": "Company register extract " + suffix,
                "verification_evidence": "Company register extract " + suffix,
            }
        )
        employer.action_verify()
        mapping = self.env["l10n.id.statutory.employer.company"].sudo().create(
            {
                "employer_id": employer.id,
                "company_id": (company or self.env.company).id,
                "branch_reference": "Unit " + suffix,
                "verification_evidence": "Employment agreement " + suffix,
            }
        )
        mapping.action_verify()
        return employer, mapping

    def _reporter(self, login="statutory_reporter_13", company=None):
        company = company or self.env.company
        return new_test_user(
            self.env,
            login=login,
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )

    def _manager(self, login="statutory_manager_13"):
        company = self.env.company
        return new_test_user(
            self.env,
            login=login,
            groups=(
                "base.group_user,"
                "l10n_id_payroll_statutory_reporting.group_statutory_reporting_manager"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )

    def test_manager_can_verify_and_assign_a_complete_scope(self):
        manager = self._manager()
        employer = self.env["l10n.id.statutory.employer"].with_user(manager).create(
            {
                "name": "Manager Reviewed Employer",
                "legal_reference": "Company register 130",
                "verification_evidence": "Company register 130",
            }
        )
        employer.action_verify()
        mapping = self.env[
            "l10n.id.statutory.employer.company"
        ].with_user(manager).create(
            {
                "employer_id": employer.id,
                "company_id": self.env.company.id,
                "branch_reference": "Head office",
                "verification_evidence": "Employment agreement 130",
            }
        )
        mapping.action_verify()
        scope = self.env["l10n.id.statutory.employer.scope"].with_user(manager).create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "Confirmed JKN account 130",
                "bpjs_kesehatan_account": "130-001",
                "company_mapping_ids": [Command.set([mapping.id])],
                "verification_evidence": "e-Dabu confirmation 130",
            }
        )
        scope.action_verify()
        assignment = self.env[
            "l10n.id.statutory.employer.assignment"
        ].with_user(manager).create(
            {
                "scope_id": scope.id,
                "user_id": manager.id,
                "evidence": "Manager appointment 130",
            }
        )

        self.assertEqual(scope.verification_state, "verified")
        self.assertEqual(assignment.scope_id, scope)
        self.assertEqual(assignment.user_id, manager)

    def test_reporter_sees_only_verified_assigned_program_scope(self):
        company = self.env.company
        branch = self.env["res.company"].sudo().create({"name": "East Branch"})
        employer, company_map = self._verified_employer_and_mapping(suffix="main")
        branch_map = self.env["l10n.id.statutory.employer.company"].sudo().create(
            {
                "employer_id": employer.id,
                "company_id": branch.id,
                "branch_reference": "East",
                "verification_evidence": "Employment agreement branch 13",
            }
        )
        branch_map.action_verify()
        health_scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "JKN account 77",
                "bpjs_kesehatan_account": "77-001",
                "company_mapping_ids": [
                    Command.set([company_map.id, branch_map.id])
                ],
                "verification_evidence": "e-Dabu account confirmation 77",
            }
        )
        health_scope.action_verify()
        ket_scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_ket",
                "name": "NPP 001 / division 02",
                "bpjs_ketenagakerjaan_npp": "001",
                "bpjs_ketenagakerjaan_division": "02",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "SIPP registration extract 13",
            }
        )
        ket_scope.action_verify()
        other_company = self.env["res.company"].sudo().create(
            {"name": "Separate Legal Employer Company"}
        )
        other_employer, other_mapping = self._verified_employer_and_mapping(
            company=other_company, suffix="separate"
        )
        other_scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": other_employer.id,
                "program": "bpjs_kes",
                "name": "Separate employer account",
                "bpjs_kesehatan_account": "77-002",
                "company_mapping_ids": [Command.set([other_mapping.id])],
                "verification_evidence": "Separate e-Dabu account confirmation",
            }
        )
        other_scope.action_verify()

        user = self._reporter()
        assignment = self.env["l10n.id.statutory.employer.assignment"].sudo().create(
            {
                "scope_id": health_scope.id,
                "user_id": user.id,
                "evidence": "Controller assignment 13",
            }
        )

        self.env.invalidate_all()
        Scope = self.env["l10n.id.statutory.employer.scope"].with_user(user)
        self.assertEqual(Scope.search([]).ids, [health_scope.id])
        self.assertEqual(
            set(Scope.browse(health_scope.id).company_mapping_ids.company_id.ids),
            {company.id, branch.id},
        )
        self.assertEqual(
            self.env["l10n.id.statutory.employer"].with_user(user).search([]).ids,
            [employer.id],
        )
        self.assertEqual(
            set(
                self.env["l10n.id.statutory.employer.company"]
                .with_user(user)
                .search([]).ids
            ),
            set((company_map | branch_map).ids),
        )
        self.assertEqual(
            self.env["l10n.id.statutory.employer.assignment"]
            .with_user(user)
            .search([]).ids,
            [assignment.id],
        )
        with self.assertRaises(AccessError):
            Scope.create(
                {
                    "employer_id": employer.id,
                    "program": "bpjs_kes",
                    "name": "Unapproved account",
                }
            )
        with self.assertRaises(AccessError):
            self.env["l10n.id.statutory.employer.assignment"].with_user(
                user
            ).create(
                {
                    "scope_id": ket_scope.id,
                    "user_id": user.id,
                    "evidence": "Attempt to expand scope",
                }
            )
        self.assertFalse(user.has_group("payroll.group_payroll_user"))
        self.assertEqual(user.company_ids, company)
        self.assertFalse(Scope.search([("id", "=", other_scope.id)]))

    def test_incomplete_or_cross_employer_scopes_cannot_be_verified(self):
        employer, company_map = self._verified_employer_and_mapping(suffix="scope")
        incomplete_health = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "Missing account",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "Unresolved account confirmation",
            }
        )
        with self.assertRaises(ValidationError):
            incomplete_health.action_verify()

        incomplete_thr = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "thr",
                "name": "Unreviewed THR relationship",
                "thr_employer_reference": "Employment agreement 13",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "Initial HR review",
            }
        )
        with self.assertRaises(ValidationError):
            incomplete_thr.action_verify()

        other_company = self.env["res.company"].sudo().create(
            {"name": "Cross Scope Legal Employer Company"}
        )
        other_employer, other_map = self._verified_employer_and_mapping(
            company=other_company, suffix="cross-scope"
        )
        mixed = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_ket",
                "name": "Mixed legal employers",
                "bpjs_ketenagakerjaan_npp": "001",
                "bpjs_ketenagakerjaan_division": "02",
                "company_mapping_ids": [Command.set([company_map.id, other_map.id])],
                "verification_evidence": "Agency registration record",
            }
        )
        with self.assertRaises(ValidationError):
            mixed.action_verify()
        self.assertEqual(other_employer.verification_state, "verified")

    def test_program_keys_are_distinct_and_preserve_leading_zeroes(self):
        employer, company_map = self._verified_employer_and_mapping(suffix="keys")
        ket_scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_ket",
                "name": "NPP 00017 / division 003",
                "bpjs_ketenagakerjaan_npp": "00017",
                "bpjs_ketenagakerjaan_division": "003",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "SIPP roster 17",
            }
        )
        ket_scope.action_verify()
        thr_scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "thr",
                "name": "Reviewed THR relationship",
                "thr_employer_reference": "Employment relationship 17",
                "thr_continuity_evidence": "HR-reviewed continuous-service record 17",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "HR relationship review 17",
            }
        )
        thr_scope.action_verify()

        self.assertEqual(ket_scope.bpjs_ketenagakerjaan_npp, "00017")
        self.assertEqual(ket_scope.bpjs_ketenagakerjaan_division, "003")
        self.assertFalse(ket_scope.bpjs_kesehatan_account)
        self.assertFalse(ket_scope.thr_employer_reference)
        self.assertFalse(thr_scope.bpjs_ketenagakerjaan_npp)
        self.assertTrue(thr_scope.thr_continuity_evidence)

    def test_mapping_changes_revoke_scope_and_access_assignment(self):
        employer, company_map = self._verified_employer_and_mapping(suffix="invalidate")
        scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "JKN account invalidation",
                "bpjs_kesehatan_account": "77-003",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "Account confirmation 77-003",
            }
        )
        scope.action_verify()
        user = self._reporter(login="statutory_reporter_invalidate")
        assignment = self.env["l10n.id.statutory.employer.assignment"].sudo().create(
            {
                "scope_id": scope.id,
                "user_id": user.id,
                "evidence": "Manager assignment 13",
            }
        )
        self.assertEqual(
            self.env["l10n.id.statutory.employer.scope"]
            .with_user(user)
            .search([]).ids,
            [scope.id],
        )

        company_map.sudo().write({"branch_reference": "Reviewed branch change"})

        self.assertEqual(company_map.verification_state, "draft")
        self.assertEqual(scope.verification_state, "draft")
        self.assertFalse(assignment.active)
        self.assertFalse(
            self.env["l10n.id.statutory.employer.scope"]
            .with_user(user)
            .search([])
        )

    def test_deleting_mapping_revokes_scope_and_access_assignment(self):
        employer, company_map = self._verified_employer_and_mapping(
            suffix="delete-invalidate"
        )
        scope = self.env["l10n.id.statutory.employer.scope"].sudo().create(
            {
                "employer_id": employer.id,
                "program": "bpjs_kes",
                "name": "JKN account delete invalidation",
                "bpjs_kesehatan_account": "77-004",
                "company_mapping_ids": [Command.set([company_map.id])],
                "verification_evidence": "Account confirmation 77-004",
            }
        )
        scope.action_verify()
        user = self._reporter(login="statutory_reporter_delete_invalidate")
        assignment = self.env["l10n.id.statutory.employer.assignment"].sudo().create(
            {
                "scope_id": scope.id,
                "user_id": user.id,
                "evidence": "Manager assignment for mapping deletion test",
            }
        )

        company_map.sudo().unlink()

        self.assertEqual(scope.verification_state, "draft")
        self.assertFalse(scope.company_mapping_ids)
        self.assertFalse(assignment.active)
        self.assertFalse(
            self.env["l10n.id.statutory.employer.scope"]
            .with_user(user)
            .search([])
        )

    def test_verification_metadata_cannot_be_supplied_on_create_or_write(self):
        with self.assertRaises(ValidationError):
            self.env["l10n.id.statutory.employer"].sudo().create(
                {
                    "name": "Forged Verified Employer",
                    "verification_state": "verified",
                    "verification_evidence": "Evidence",
                }
            )
        unreferenced = self.env["l10n.id.statutory.employer"].sudo().create(
            {"name": "Unreferenced Employer", "verification_evidence": "Evidence"}
        )
        with self.assertRaises(ValidationError):
            unreferenced.action_verify()
        employer = self.env["l10n.id.statutory.employer"].sudo().create(
            {
                "name": "Draft Employer",
                "legal_reference": "Company record 13",
                "verification_evidence": "Evidence",
            }
        )
        with self.assertRaises(ValidationError):
            employer.sudo().write({"verification_state": "verified"})
        employer.sudo().action_verify()
        self.assertEqual(employer.verified_by, self.env.user)
        self.assertTrue(employer.verified_on)
