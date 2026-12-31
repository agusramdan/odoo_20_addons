from datetime import date

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestPph21EmployeeTaxProfile(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.Profile = cls.env["l10n.id.payroll.pph21.employee.profile"]
        cls.employee = cls.env["hr.employee"].create(
            {
                "name": "PPh 21 Profile Employee",
                "company_id": cls.env.company.id,
            }
        )

    def _profile_values(self, **overrides):
        values = {
            "employee_id": self.employee.id,
            "tax_year": 2026,
            "employee_category": "permanent",
            "ptkp_code": "TK/0",
            "ptkp_review_state": "reviewed",
            "residency_scope": "domestic_resident",
            "tax_id_state": "valid",
            "tax_id_type": "nik",
            "tax_id_number": "0000000000000000",
        }
        values.update(overrides)
        return values

    def test_hr_can_review_an_explicit_annual_profile_through_the_form(self):
        with Form(self.Profile) as form:
            form.employee_id = self.employee
            form.tax_year = 2026
            form.tax_subject_start_date = date(2026, 1, 1)
            form.tax_subject_end_date = date(2026, 12, 31)
            form.employee_category = "permanent"
            form.ptkp_code = "TK/0"
            form.ptkp_review_state = "reviewed"
            form.residency_scope = "domestic_resident"
            form.tax_id_state = "valid"
            form.tax_id_type = "nik"
            form.tax_id_number = "0000000000000000"
        profile = form.save()

        self.assertEqual(profile.review_state, "reviewed")
        self.assertEqual(profile.employee_category, "permanent")
        self.assertEqual(profile.withholding_multiplier, 1.0)
        self.assertEqual(profile.ptkp_code, "TK/0")

    def test_ptkp_is_not_inferred_from_employee_marital_or_dependent_fields(self):
        employee = self.env["hr.employee"].create(
            {
                "name": "Married Employee With No Reviewed PTKP",
                "company_id": self.env.company.id,
                "marital": "married",
                "children": 3,
            }
        )
        profile = self.Profile.create(
            {
                "employee_id": employee.id,
                "tax_year": 2026,
                "residency_scope": "domestic_resident",
            }
        )

        self.assertFalse(profile.ptkp_code)
        self.assertEqual(profile.ptkp_review_state, "not_reviewed")
        self.assertEqual(profile.review_state, "needs_review")
        self.assertEqual(profile.withholding_multiplier, 0.0)

    def test_employee_category_requires_an_explicit_annual_review(self):
        profile = self.Profile.create(
            self._profile_values(
                tax_year=2027,
                employee_category=False,
            )
        )

        self.assertFalse(profile.employee_category)
        self.assertEqual(profile.review_state, "needs_review")
        self.assertEqual(profile.calculation_status, "needs_review")

        profile.write({"employee_category": "non_permanent"})
        self.assertEqual(profile.review_state, "reviewed")
        self.assertEqual(profile.calculation_status, "ready")

    def test_tax_id_review_state_controls_normal_and_120_percent_treatment(self):
        valid = self.Profile.create(self._profile_values())
        no_valid_tax_id = self.Profile.create(
            self._profile_values(
                tax_year=2027,
                tax_id_state="no_valid_tax_id",
                tax_id_type=False,
                tax_id_number=False,
            )
        )
        unreviewed = self.Profile.create(
            self._profile_values(
                tax_year=2028,
                tax_id_state="not_reviewed",
            )
        )

        self.assertEqual(valid.withholding_multiplier, 1.0)
        self.assertEqual(no_valid_tax_id.review_state, "reviewed")
        self.assertEqual(no_valid_tax_id.withholding_multiplier, 1.2)
        self.assertEqual(unreviewed.review_state, "needs_review")
        self.assertEqual(unreviewed.withholding_multiplier, 0.0)

    def test_reviewed_profile_requires_ptkp_and_valid_tax_identity(self):
        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.Profile.create(self._profile_values(tax_id_number=False))

        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.Profile.create(
                self._profile_values(
                    tax_year=2028,
                    ptkp_code=False,
                )
            )

        with self.assertRaises(ValidationError), self.cr.savepoint():
            self.Profile.create(
                self._profile_values(
                    tax_year=2029,
                    tax_id_state="no_valid_tax_id",
                    tax_id_number="0000000000000000",
                )
            )

    def test_one_profile_per_employee_and_tax_year(self):
        self.Profile.create(self._profile_values())
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            self.Profile.create(self._profile_values())

    def test_residency_scope_blocks_nonresident_tax_treatment(self):
        profile = self.Profile.create(
            self._profile_values(residency_scope="non_resident")
        )

        self.assertEqual(profile.review_state, "reviewed")
        self.assertEqual(profile.calculation_status, "unsupported_residency")
        self.assertEqual(profile.withholding_multiplier, 0.0)

    def test_changes_to_reviewed_tax_inputs_return_them_to_review(self):
        profile = self.Profile.create(self._profile_values())

        profile.write({"ptkp_code": "K/1"})
        self.assertEqual(profile.ptkp_review_state, "not_reviewed")
        self.assertEqual(profile.review_state, "needs_review")
        self.assertEqual(profile.calculation_status, "needs_review")
        self.assertEqual(profile.withholding_multiplier, 0.0)

        profile.write(
            {
                "ptkp_review_state": "reviewed",
                "tax_id_state": "valid",
                "tax_id_type": "nik",
                "tax_id_number": "0000000000000000",
            }
        )
        profile.write({"tax_id_number": "0000000000000001"})
        self.assertEqual(profile.tax_id_state, "not_reviewed")
        self.assertEqual(profile.review_state, "needs_review")
        self.assertEqual(profile.withholding_multiplier, 0.0)

    def test_pph21_role_is_required_and_company_scoped(self):
        other_company = self.env["res.company"].create(
            {"name": "Other PPh 21 Profile Company"}
        )
        other_employee = self.env["hr.employee"].create(
            {
                "name": "Other Company PPh 21 Employee",
                "company_id": other_company.id,
            }
        )
        own_profile = self.Profile.create(self._profile_values())
        other_profile = self.Profile.create(
            self._profile_values(
                employee_id=other_employee.id,
                tax_year=2027,
            )
        )
        pph_user = new_test_user(
            self.env,
            login="pph21_profile_user",
            groups="base.group_user,hr.group_hr_user,l10n_id_payroll_pph21.group_pph21_user",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )
        payroll_user = new_test_user(
            self.env,
            login="pph21_profile_without_role",
            groups="payroll.group_payroll_user",
            company_id=self.env.company.id,
            company_ids=[Command.set([self.env.company.id])],
        )

        self.env.invalidate_all()
        restricted = self.Profile.with_user(pph_user).with_context(
            allowed_company_ids=[self.env.company.id],
        )
        self.assertEqual(
            restricted.search([("id", "in", (own_profile | other_profile).ids)]).ids,
            own_profile.ids,
        )
        self.assertEqual(restricted.browse(own_profile.id).ptkp_code, "TK/0")
        with self.assertRaises(AccessError):
            self.Profile.with_user(payroll_user).browse(own_profile.id).read(
                ["ptkp_code"]
            )
