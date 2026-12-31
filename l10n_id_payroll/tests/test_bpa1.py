from datetime import date

from lxml import etree

from odoo import Command
from odoo.exceptions import UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

from odoo.addons.base.tests.common import BaseCommon, new_test_user

from .test_permanent_final_reconciliation import TestPph21PermanentFinalReconciliation


@tagged("-at_install", "post_install")
class TestBpa1(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll.group_pph21_user",
    )

    def setUp(self):
        super().setUp()
        idr = self.env.ref("base.IDR")
        idr.sudo().rounding = 1.0
        self.env.company.sudo().currency_id = idr

    def _artifact(self, name):
        with file_open(f"l10n_id_payroll/tests/data/{name}", "rb") as artifact:
            return artifact.read()

    def test_official_template_and_converter_pair_is_verified(self):
        template = self._artifact("bpa1-template.zip")
        converter = self._artifact("bpa1-converter.xlsx")
        release = self.env["l10n.id.bpa1.template"].create({
            "template_file": BinaryBytes(template),
            "converter_file": BinaryBytes(converter),
        })

        self.assertEqual(
            release.checksum,
            "8b76a89fa89c1c1d8ded0d37da2d2f0fe8ff937370cf9055bd352a0e9f61d4db",
        )
        self.assertEqual(
            release.converter_checksum,
            "db04e44a78b0f0411b647e2f927665c2e606bc19318e5027268119ce51ff4284",
        )
        release.action_review()

        self.assertTrue(release.officially_verified)
        self.assertEqual(release.reviewed_by_id, self.env.user)
        self.assertTrue(release.reviewed_at)

    def test_a_changed_official_pair_is_not_verified(self):
        template = self._artifact("bpa1-template.zip")
        converter = self._artifact("bpa1-converter.xlsx") + b" "
        release = self.env["l10n.id.bpa1.template"].create({
            "template_file": BinaryBytes(template),
            "converter_file": BinaryBytes(converter),
        })

        with self.assertRaises(ValidationError):
            release.action_review()

    def test_assigned_pph_officer_can_read_verified_pair_without_system_access(self):
        self._review_official_pair()
        officer = new_test_user(
            self.env,
            login="bpa1_pair_reader",
            groups="l10n_id_payroll.group_pph21_user",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        self.env.invalidate_all()
        release = self.env["l10n.id.bpa1.template"].with_user(officer).search([], limit=1)

        self.assertTrue(release.officially_verified)
        self.assertFalse(officer.has_group("base.group_system"))

    def _make_final_case(self, *, tax_id_number="1111111111111111"):
        case = TestPph21PermanentFinalReconciliation._make_case(self)
        case["profile"].write({
            "tax_id_number": tax_id_number,
            "tax_id_state": "valid",
        })
        job = self.env["hr.job"].create({"name": "BPA1 Test Employee"})
        case["contract"].write({"job_id": job.id})
        case["mapping"].write({"nitku": "0123456789012345678901"})
        return case

    def _second_employee_case(self, first_case, *, tax_id_number="2222222222222222"):
        employee = self.env["hr.employee"].with_company(first_case["company"]).create({
            "name": "BPA1 Second Employee", "company_id": first_case["company"].id,
        })
        contract = employee.version_id
        contract.write({
            "date_version": date(2026, 1, 1), "contract_date_start": date(2026, 1, 1),
            "wage": 10_000_000, "job_id": first_case["contract"].job_id.id,
        })
        profile = self.env["l10n.id.payroll.pph21.employee.profile"].create({
            "employee_id": employee.id, "tax_year": 2026,
            "employee_category": "permanent", "ptkp_code": "TK/0",
            "ptkp_review_state": "reviewed", "residency_scope": "domestic_resident",
            "tax_id_state": "valid", "tax_id_type": "nik",
            "tax_id_number": tax_id_number, "tax_subject_start_date": date(2026, 1, 1),
            "tax_subject_end_date": date(2026, 12, 31),
        })
        return {
            **first_case, "employee": employee, "contract": contract, "profile": profile,
        }

    def _confirm_final(self, case):
        Fixture = TestPph21PermanentFinalReconciliation
        Fixture._confirm(self, Fixture._make_payslip(self, case, date(2026, 1, 31)))
        final_payslip = Fixture._make_payslip(self, case, date(2026, 12, 31))
        Fixture._confirm(self, final_payslip)
        return final_payslip.l10n_id_pph21_snapshot_ids

    def _review_source_mappings(self, employer, snapshots):
        source_lines = snapshots.mapped("source_line_ids")
        seen = set()
        for source_line in source_lines:
            key = (source_line.snapshot_id.paying_company_id.id, source_line.rule_code)
            if key in seen:
                continue
            seen.add(key)
            component_values = {
                "taxable_income": "SalaryPensionJhtTht",
                "permitted_deduction": "PensionContributionJhtThtFee",
            }
            classification = source_line.classification
            mapping_values = {
                "employer_id": employer.id,
                "company_id": source_line.snapshot_id.paying_company_id.id,
                "rule_code": source_line.rule_code,
                "mapping_type": "component" if classification in component_values else "exclude",
                "amount_multiplier": "-1" if classification == "permitted_deduction" else "1",
            }
            if classification in component_values:
                mapping_values["component"] = component_values[classification]
            else:
                mapping_values["exclusion_reason"] = "Reviewed BPA1 exclusion for a non-taxable or net working-paper line."
            self.env["l10n.id.bpa1.rule.mapping"].create(mapping_values).action_review()

    def _review_official_pair(self):
        release = self.env["l10n.id.bpa1.template"].create({
            "template_file": BinaryBytes(self._artifact("bpa1-template.zip")),
            "converter_file": BinaryBytes(self._artifact("bpa1-converter.xlsx")),
        })
        release.action_review()
        return release

    def _set_reviewed_row(self, line, snapshot, *, review=True):
        line.final_snapshot_id = snapshot
        line.status_of_withholding = "FullYear"
        line.tax_period_month_start = 1
        line.tax_period_month_end = 12
        line.number_of_months = 0
        line.work_for_second_employer = "No"
        line.gross_up_opt = "No"
        line.tax_certificate = "N/A"
        line.tax_object_code = "21-100-01"
        line.metadata_confirmed = review
        if review:
            line.review_evidence = "2026 employment agreement and annual payroll review."

    def _make_export_form(self, employer, *rows):
        with Form(self.env["l10n.id.bpa1.export"]) as form:
            form.employer_id = employer
            form.tax_year = 2026
            for snapshot, review in rows:
                with form.line_ids.new() as line:
                    self._set_reviewed_row(line, snapshot, review=review)
        return form.save()

    def test_public_form_generates_one_official_batch_with_multiple_recipient_rows(self):
        case = self._make_final_case()
        second_case = self._second_employee_case(case)
        first_final = self._confirm_final(case)
        second_final = self._confirm_final(second_case)
        self._review_source_mappings(case["employer"], first_final | second_final)
        self._review_official_pair()

        wizard = self._make_export_form(case["employer"], (first_final, True), (second_final, True))
        self.assertEqual(wizard.ready_count, 2)
        action = wizard.action_generate()
        batch = self.env["l10n.id.bpa1.batch"].browse(action["res_id"])

        document = etree.fromstring(batch.xml_file.content)
        self.assertEqual(batch.final_snapshot_ids, first_final | second_final)
        self.assertEqual(len(batch.row_ids), 2)
        self.assertEqual(len(document.find("ListOfA1").findall("A1")), 2)
        self.assertEqual(batch.generated_by_id, self.env.user)
        self.assertTrue(batch.generated_at)
        self.assertEqual(batch.row_ids.mapped("reviewed_by_id"), self.env.user)
        self.assertTrue(all(batch.row_ids.mapped("reviewed_at")))
        self.assertEqual(batch.row_ids.mapped("review_evidence"), [
            "2026 employment agreement and annual payroll review.",
            "2026 employment agreement and annual payroll review.",
        ])

    def test_partial_batch_requires_approval_and_retains_visible_blocked_row(self):
        case = self._make_final_case()
        second_case = self._second_employee_case(case, tax_id_number="0000000000000000")
        first_final = self._confirm_final(case)
        second_final = self._confirm_final(second_case)
        self._review_source_mappings(case["employer"], first_final | second_final)
        self._review_official_pair()

        wizard = self._make_export_form(case["employer"], (first_final, True), (second_final, False))
        self.assertEqual(wizard.ready_count, 1)
        self.assertIn("Invalid recipient NIK/NPWP", wizard.blocked_rows)
        self.assertIn("Confirm all five BPA1 options", wizard.blocked_rows)
        self.assertIn("BPA1 Second Employee", wizard.blocked_rows)
        with self.assertRaises(UserError):
            wizard.action_generate()

        wizard.write({"allow_partial": True})
        action = wizard.action_generate()
        batch = self.env["l10n.id.bpa1.batch"].browse(action["res_id"])

        self.assertTrue(batch.is_partial)
        self.assertEqual(batch.final_snapshot_ids, first_final)
        self.assertIn("Invalid recipient NIK/NPWP", batch.blocked_rows)
        self.assertEqual(len(batch.row_ids), 1)
