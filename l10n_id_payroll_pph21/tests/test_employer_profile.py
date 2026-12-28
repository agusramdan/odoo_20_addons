from datetime import date

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestPph21EmployerProfile(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def _create_employer(self, name, npwp, users=None, sudo=False):
        Employer = self.env["l10n.id.payroll.pph21.employer"]
        if sudo:
            Employer = Employer.sudo()
        return Employer.create(
            {
                "name": name,
                "npwp": npwp,
                "user_ids": [Command.set((users or self.env.user).ids)],
            }
        )

    def _create_mapping(
        self, employer, company, nitku, date_start, date_end=False, sudo=False
    ):
        Mapping = self.env["l10n.id.payroll.pph21.employer.mapping"]
        if sudo:
            Mapping = Mapping.sudo()
        return Mapping.create(
            {
                "employer_id": employer.id,
                "company_id": company.id,
                "nitku": nitku,
                "date_start": date_start,
                "date_end": date_end,
            }
        )

    def _create_payslip(self, company, date_from, date_to):
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh Test Employee {company.name}",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write({"contract_date_start": date_from, "wage": 8_000_000})
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"PPh Test Structure {company.name}",
                }
            )
        )
        return (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "date_from": date_from,
                    "date_to": date_to,
                }
            )
        )

    def test_form_profile_mapping_resolves_period_boundaries(self):
        company = self.env.company
        Employer = self.env["l10n.id.payroll.pph21.employer"]

        with Form(Employer) as form:
            form.name = "PPh Test Withholding Employer"
            form.npwp = "12.345.678.9-012.345"
            form.user_ids.add(self.env.user)
            with form.mapping_ids.new() as mapping_form:
                mapping_form.company_id = company
                mapping_form.nitku = "1234567890123456789012"
                mapping_form.date_start = date(2026, 1, 1)
                mapping_form.date_end = date(2026, 6, 30)
        employer = form.record
        first_mapping = employer.mapping_ids

        self.assertEqual(employer.npwp, "0123456789012345")
        self.assertEqual(first_mapping.employer_id, employer)
        self.assertEqual(first_mapping.nitku, "1234567890123456789012")

        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "PPh Test Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write({"contract_date_start": date(2026, 1, 1), "wage": 8_000_000})
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "PPh Test Structure",
                }
            )
        )
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "date_from": date(2026, 6, 1),
                    "date_to": date(2026, 6, 30),
                }
            )
        )
        self.assertEqual(
            payslip.get_l10n_id_payroll_pph21_employer_context(),
            {
                "employer_id": employer.id,
                "employer_npwp": "0123456789012345",
                "company_id": company.id,
                "nitku": first_mapping.nitku,
                "effective_from": "2026-01-01",
                "effective_through": "2026-06-30",
            },
        )

        payslip.write({"date_from": date(2026, 7, 1), "date_to": date(2026, 7, 31)})
        with self.assertRaisesRegex(
            UserError, "No PPh 21 employer and NITKU mapping covers"
        ):
            payslip.get_l10n_id_payroll_pph21_employer_context()

    def test_same_npwp_branch_change_keeps_one_employer_and_other_npwp_is_separate(
        self,
    ):
        company = self.env.company
        second_branch = self.env["res.company"].create({"name": "PPh Same NPWP Branch"})
        other_employer_company = self.env["res.company"].create(
            {"name": "PPh Different NPWP Company"}
        )
        employer = self._create_employer("PPh Shared Employer", "123456789012345")
        self._create_mapping(
            employer,
            company,
            "1111111111111111111111",
            date(2026, 1, 1),
            date(2026, 6, 30),
        )
        self._create_mapping(
            employer,
            company,
            "2222222222222222222222",
            date(2026, 7, 1),
            date(2026, 12, 31),
        )
        self._create_mapping(
            employer,
            second_branch,
            "3333333333333333333333",
            date(2026, 1, 1),
            date(2026, 12, 31),
        )

        june_payslip = self._create_payslip(
            company, date(2026, 6, 1), date(2026, 6, 30)
        )
        july_payslip = self._create_payslip(
            company, date(2026, 7, 1), date(2026, 7, 31)
        )
        june_context = june_payslip.get_l10n_id_payroll_pph21_employer_context()
        july_context = july_payslip.get_l10n_id_payroll_pph21_employer_context()
        second_branch_context = self._create_payslip(
            second_branch, date(2026, 7, 1), date(2026, 7, 31)
        ).get_l10n_id_payroll_pph21_employer_context()

        self.assertEqual(june_context["employer_id"], employer.id)
        self.assertEqual(july_context["employer_id"], employer.id)
        self.assertEqual(second_branch_context["employer_id"], employer.id)
        self.assertEqual(june_context["nitku"], "1111111111111111111111")
        self.assertEqual(july_context["nitku"], "2222222222222222222222")
        self.assertEqual(second_branch_context["nitku"], "3333333333333333333333")

        different_employer = self._create_employer(
            "PPh Separate Employer", "987654321098765"
        )
        self._create_mapping(
            different_employer,
            other_employer_company,
            "4444444444444444444444",
            date(2026, 1, 1),
            date(2026, 12, 31),
        )
        separate_context = self._create_payslip(
            other_employer_company, date(2026, 7, 1), date(2026, 7, 31)
        ).get_l10n_id_payroll_pph21_employer_context()
        self.assertNotEqual(separate_context["employer_id"], employer.id)
        self.assertEqual(separate_context["employer_npwp"], different_employer.npwp)

    def test_npwp_is_normalized_and_duplicate_profiles_are_rejected(self):
        employer = self._create_employer(
            "PPh NPWP Normalization", "12.345.678.9-012.345"
        )
        self.assertEqual(employer.npwp, "0123456789012345")
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            self._create_employer("Duplicate PPh NPWP", "0123456789012345")
        with self.assertRaises(ValidationError):
            self._create_employer("Invalid PPh NPWP", "12345678901234")

    def test_overlapping_company_mappings_are_rejected_at_inclusive_boundary(self):
        company = self.env.company
        employer = self._create_employer("PPh Overlap Employer", "123456789012345")
        other_employer = self._create_employer(
            "PPh Overlap Other Employer", "987654321098765"
        )
        self._create_mapping(
            employer,
            company,
            "1111111111111111111111",
            date(2026, 1, 1),
            date(2026, 6, 30),
        )
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            self._create_mapping(
                other_employer,
                company,
                "2222222222222222222222",
                date(2026, 6, 30),
                date(2026, 12, 31),
            )

    def test_assigned_user_scope_does_not_widen_payslip_company_access(self):
        company = self.env.company
        linked_company = self.env["res.company"].create(
            {"name": "PPh Linked Company Outside User Scope"}
        )
        unrelated_company = self.env["res.company"].create(
            {"name": "PPh Unrelated Company"}
        )
        pph_groups = (
            "base.group_user,payroll.group_payroll_user,l10n_id_payroll_pph21."
            "group_pph21_user"
        )
        assigned_user = new_test_user(
            self.env,
            login="pph21_assigned_scope_user",
            groups=pph_groups,
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        unrelated_user = new_test_user(
            self.env,
            login="pph21_unrelated_scope_user",
            groups=pph_groups,
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        assigned_employer = self._create_employer(
            "Assigned PPh Employer", "123456789012345", users=assigned_user, sudo=True
        )
        assigned_mapping = self._create_mapping(
            assigned_employer,
            linked_company,
            "1111111111111111111111",
            date(2026, 1, 1),
            date(2026, 12, 31),
            sudo=True,
        )
        unrelated_employer = self._create_employer(
            "Unrelated PPh Employer", "987654321098765", users=unrelated_user, sudo=True
        )
        unrelated_mapping = self._create_mapping(
            unrelated_employer,
            unrelated_company,
            "2222222222222222222222",
            date(2026, 1, 1),
            date(2026, 12, 31),
            sudo=True,
        )
        linked_payslip = self._create_payslip(
            linked_company, date(2026, 1, 1), date(2026, 1, 31)
        )

        self.env.invalidate_all()
        employers = self.env["l10n.id.payroll.pph21.employer"].with_user(assigned_user)
        mappings = self.env["l10n.id.payroll.pph21.employer.mapping"].with_user(
            assigned_user
        )
        employer_ids = (assigned_employer | unrelated_employer).ids
        mapping_ids = (assigned_mapping | unrelated_mapping).ids
        self.assertEqual(
            employers.search([("id", "in", employer_ids)]), assigned_employer
        )
        self.assertEqual(mappings.search([("id", "in", mapping_ids)]), assigned_mapping)
        self.assertEqual(
            mappings.browse(assigned_mapping.id).company_id.name, linked_company.name
        )
        with self.assertRaises(AccessError):
            unrelated_company.with_user(assigned_user).read(["name"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            mappings.browse(unrelated_mapping.id).write(
                {"nitku": "3333333333333333333333"}
            )

        payslips = self.env["payroll.payslip"].with_user(assigned_user)
        self.assertFalse(payslips.search([("id", "=", linked_payslip.id)]))
