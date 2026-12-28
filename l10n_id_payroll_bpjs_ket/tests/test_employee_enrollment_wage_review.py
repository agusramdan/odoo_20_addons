from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsKetEmployeeEnrollment(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "hr.group_hr_user",
        "hr.group_hr_manager",
        "payroll.group_payroll_user",
        "payroll.group_payroll_manager",
    )

    def _make_employee(self, company, name):
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": name,
                    "company_id": company.id,
                }
            )
        )
        return employee

    def _make_company(self, name, employer_size="small"):
        idr = self.env.ref("base.IDR")
        company = (
            self.env["res.company"]
            .sudo()
            .create(
                {
                    "name": name,
                    "currency_id": idr.id,
                }
            )
        )
        self.env["l10n.id.bpjs.ket.employer.size"].create(
            {
                "company_id": company.id,
                "employer_size": employer_size,
                "date_start": "2026-01-01",
                "date_end": "2026-12-31",
            }
        )
        return company

    def _make_eligible_employee(
        self, company, name, *, birthday="1986-03-10", nationality="base.id"
    ):
        employee = self._make_employee(company, name)
        employee.birthday = birthday
        version = employee.version_id
        version.write(
            {
                "date_version": date(2026, 1, 1),
                "contract_date_start": date(2026, 1, 1),
                "wage": 10_000_000,
            }
        )
        if nationality:
            version.country_id = self.env.ref(nationality)
        return employee, version

    def _add_jkn(
        self,
        employee,
        company,
        *,
        status="applicable",
        start="2026-01-01",
        end="2026-12-31",
    ):
        return (
            self.env["l10n.id.bpjs.ket.jkn.enrollment"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "status": status,
                    "date_start": start,
                    "date_end": end,
                }
            )
        )

    def _add_programs(self, employee, company, programs):
        return (
            self.env["l10n.id.bpjs.ket.participation"]
            .with_company(company)
            .create(
                [
                    {
                        "employee_id": employee.id,
                        "company_id": company.id,
                        "program": program,
                        "status": "applicable",
                        "date_start": "2026-01-01",
                        "date_end": "2026-12-31",
                    }
                    for program in programs
                ]
            )
        )

    def _create_jkp(self, employee, company, registration_date="2026-06-15"):
        return (
            self.env["l10n.id.bpjs.ket.participation"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "program": "jkp",
                    "status": "applicable",
                    "date_start": "2026-06-01",
                    "date_end": "2026-06-30",
                    "registration_date": registration_date,
                }
            )
        )

    def test_hr_records_program_participation_through_the_form(self):
        company = self._make_company("BPJS Ketenagakerjaan Enrollment Company")
        employee = self._make_employee(
            company, "BPJS Ketenagakerjaan Enrollment Employee"
        )
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(company)

        with Form(Participation) as form:
            form.employee_id = employee
            form.program = "jht"
            form.status = "applicable"
            form.date_start = date(2026, 5, 1)
            form.date_end = date(2026, 5, 31)
        jht = form.record

        with Form(Participation) as form:
            form.employee_id = employee
            form.program = "jp"
            form.status = "not_applicable"
            form.date_start = date(2026, 5, 1)
            form.date_end = date(2026, 5, 31)
        jp = form.record

        self.assertEqual((jht.program, jht.status), ("jht", "applicable"))
        self.assertEqual((jp.program, jp.status), ("jp", "not_applicable"))

    def test_program_periods_reject_overlap_but_allow_another_program(self):
        company = self._make_company("BPJS Ketenagakerjaan Period Company")
        employee = self._make_employee(company, "BPJS Ketenagakerjaan Period Employee")
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(company)
        Participation.create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "program": "jht",
                "status": "applicable",
                "date_start": "2026-01-01",
                "date_end": "2026-06-30",
            }
        )

        with self.assertRaises(ValidationError), self.cr.savepoint():
            Participation.create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "program": "jht",
                    "status": "not_applicable",
                    "date_start": "2026-06-01",
                    "date_end": "2026-12-31",
                }
            )

        other_program = Participation.create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "program": "jkk",
                "status": "applicable",
                "date_start": "2026-01-01",
                "date_end": "2026-12-31",
            }
        )
        self.assertEqual(other_program.program, "jkk")

    def test_jkn_ppu_enrollment_is_recorded_through_the_form(self):
        company = self._make_company("BPJS JKN Enrollment Company")
        employee = self._make_employee(company, "BPJS JKN Enrollment Employee")
        Enrollment = self.env["l10n.id.bpjs.ket.jkn.enrollment"].with_company(company)

        with Form(Enrollment) as form:
            form.employee_id = employee
            form.status = "applicable"
            form.date_start = date(2026, 5, 1)
            form.date_end = date(2026, 5, 31)
        enrollment = form.record

        self.assertEqual(enrollment.employee_id, employee)
        self.assertEqual(enrollment.company_id, company)
        self.assertEqual(enrollment.status, "applicable")

    def test_valid_jkp_registration_keeps_its_exact_date_and_micro_employee_needs_no_jp(
        self,
    ):
        company = self._make_company("BPJS Micro JKP Company", "micro")
        employee, _version = self._make_eligible_employee(
            company,
            "BPJS Micro JKP Employee",
            birthday="1972-06-16",
        )
        self._add_jkn(employee, company)
        self._add_programs(employee, company, ("jht", "jkk", "jkm"))

        jkp = self._create_jkp(employee, company, "2026-06-15")

        self.assertEqual(jkp.registration_date, date(2026, 6, 15))
        self.assertEqual(
            (jkp.date_start, jkp.date_end), (date(2026, 6, 1), date(2026, 6, 30))
        )

    def test_jkp_rejects_missing_or_non_indonesian_nationality(self):
        for nationality in (None, "base.us"):
            with self.subTest(nationality=nationality):
                company = self._make_company(f"BPJS Nationality Company {nationality}")
                employee, _version = self._make_eligible_employee(
                    company,
                    f"BPJS Nationality Employee {nationality}",
                    nationality=nationality,
                )
                self._add_jkn(employee, company)
                self._add_programs(employee, company, ("jht", "jkk", "jkm"))
                with (
                    self.assertRaisesRegex(ValidationError, "Indonesian nationality"),
                    self.cr.savepoint(),
                ):
                    self._create_jkp(employee, company)

    def test_jkp_rejects_employee_on_the_54th_birthday(self):
        company = self._make_company("BPJS JKP Age Company")
        employee, _version = self._make_eligible_employee(
            company,
            "BPJS JKP Age Employee",
            birthday="1972-06-15",
        )
        self._add_jkn(employee, company)
        self._add_programs(employee, company, ("jht", "jkk", "jkm"))

        with (
            self.assertRaisesRegex(ValidationError, "younger than 54"),
            self.cr.savepoint(),
        ):
            self._create_jkp(employee, company, "2026-06-15")

    def test_jkp_uses_nationality_from_the_contract_version_on_registration_date(self):
        company = self._make_company("BPJS Dated Nationality Company")
        employee, january_version = self._make_eligible_employee(
            company,
            "BPJS Dated Nationality Employee",
        )
        january_version.contract_date_end = date(2026, 6, 14)
        employee.create_version(
            {
                "date_version": date(2026, 6, 15),
                "contract_date_start": date(2026, 6, 15),
                "country_id": self.env.ref("base.us").id,
                "wage": 10_000_000,
            }
        )
        self._add_jkn(employee, company)
        self._add_programs(employee, company, ("jht", "jkk", "jkm"))

        with (
            self.assertRaisesRegex(ValidationError, "Indonesian nationality"),
            self.cr.savepoint(),
        ):
            self._create_jkp(employee, company, "2026-06-15")

    def test_jkp_requires_same_employer_jkn_and_size_specific_programs(self):
        company = self._make_company("BPJS Same Employer JKN Company", "small")
        employee, _version = self._make_eligible_employee(
            company,
            "BPJS Same Employer JKN Employee",
        )
        self._add_jkn(employee, company, status="not_applicable")
        self._add_programs(employee, company, ("jht", "jkk", "jkm"))

        with (
            self.assertRaisesRegex(
                ValidationError, "JKN PPU enrollment through this employer"
            ),
            self.cr.savepoint(),
        ):
            self._create_jkp(employee, company)

        large_company = self._make_company("BPJS Large JKP Company", "large")
        large_employee, _version = self._make_eligible_employee(
            large_company,
            "BPJS Large JKP Employee",
        )
        self._add_jkn(large_employee, large_company)
        self._add_programs(large_employee, large_company, ("jht", "jkk", "jkm"))
        with (
            self.assertRaisesRegex(ValidationError, "JP participation"),
            self.cr.savepoint(),
        ):
            self._create_jkp(large_employee, large_company)

    def test_hourly_and_daily_wage_reviews_use_confirmed_monthly_basic_wage(self):
        company = self._make_company("BPJS Wage Review Company")
        _employee, version = self._make_eligible_employee(
            company, "BPJS Wage Review Employee"
        )
        allowance = self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "Housing",
                "version_id": version.id,
                "amount_type": "percentage",
                "percentage": 10,
            }
        )
        self.env["l10n.id.payroll.fixed.allowance"].create(
            {
                "name": "Transport",
                "version_id": version.id,
                "amount_type": "fixed",
                "amount": 200_000,
            }
        )

        for frequency in ("hourly", "daily"):
            with self.subTest(frequency=frequency):
                version.l10n_id_bpjs_ket_wage_reviewed = False
                version.write(
                    {
                        "l10n_id_bpjs_ket_wage_frequency": frequency,
                        "l10n_id_bpjs_ket_monthly_basic_wage": 8_000_000,
                        "l10n_id_bpjs_ket_monthly_wage_confirmed": False,
                    }
                )
                with (
                    self.assertRaisesRegex(
                        ValidationError, "Confirm a reviewed monthly basic wage"
                    ),
                    self.cr.savepoint(),
                ):
                    version.l10n_id_bpjs_ket_wage_reviewed = True
                version.l10n_id_bpjs_ket_monthly_wage_confirmed = True
                self.assertEqual(
                    version.l10n_id_bpjs_ket_fixed_allowance_total, 1_000_000
                )
                self.assertEqual(
                    version.l10n_id_bpjs_ket_reviewed_contribution_wage, 9_000_000
                )
                version.l10n_id_bpjs_ket_wage_reviewed = True
                self.assertTrue(version.l10n_id_bpjs_ket_wage_reviewed)

        allowance.write({"percentage": 12})
        self.assertFalse(version.l10n_id_bpjs_ket_wage_reviewed)

    def test_monthly_wage_total_adds_foundation_entitlements_once(self):
        company = self._make_company("BPJS Monthly Wage Company")
        _employee, version = self._make_eligible_employee(
            company, "BPJS Monthly Wage Employee"
        )
        self.env["l10n.id.payroll.fixed.allowance"].create(
            [
                {
                    "name": "Housing",
                    "version_id": version.id,
                    "amount_type": "percentage",
                    "percentage": 10,
                },
                {
                    "name": "Transport",
                    "version_id": version.id,
                    "amount_type": "fixed",
                    "amount": 200_000,
                },
            ]
        )

        self.assertEqual(version.l10n_id_fixed_allowance_total, 1_200_000)
        self.assertEqual(version.l10n_id_bpjs_ket_fixed_allowance_total, 1_200_000)
        self.assertEqual(
            version.l10n_id_bpjs_ket_reviewed_contribution_wage, 11_200_000
        )
        version.l10n_id_bpjs_ket_wage_reviewed = True
        self.assertTrue(version.l10n_id_bpjs_ket_wage_reviewed)

    def test_no_fixed_allowance_requires_explicit_review_and_wage_changes_clear_review(
        self,
    ):
        company = self._make_company("BPJS No Allowance Review Company")
        _employee, version = self._make_eligible_employee(
            company, "BPJS No Allowance Review Employee"
        )

        with (
            self.assertRaisesRegex(ValidationError, "Confirm explicitly"),
            self.cr.savepoint(),
        ):
            version.l10n_id_bpjs_ket_wage_reviewed = True
        version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed = True
        version.l10n_id_bpjs_ket_wage_reviewed = True
        self.assertTrue(version.l10n_id_bpjs_ket_wage_reviewed)

        version.wage = 11_000_000
        self.assertFalse(version.l10n_id_bpjs_ket_wage_reviewed)
        self.assertTrue(version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed)

    def test_payroll_manager_can_validate_jkp_without_hr_only_nationality_access(self):
        company = self._make_company("BPJS Payroll Manager JKP Company")
        employee, _version = self._make_eligible_employee(
            company, "BPJS Payroll Manager JKP Employee"
        )
        self._add_jkn(employee, company)
        self._add_programs(employee, company, ("jht", "jkk", "jkm"))
        manager = new_test_user(
            self.env,
            login="bpjs_ket_enrollment_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        jkp = (
            self.env["l10n.id.bpjs.ket.participation"]
            .with_user(manager)
            .with_context(allowed_company_ids=[company.id])
            .create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "program": "jkp",
                    "status": "applicable",
                    "date_start": "2026-06-01",
                    "date_end": "2026-06-30",
                    "registration_date": "2026-06-15",
                }
            )
        )
        self.assertEqual(jkp.registration_date, date(2026, 6, 15))

    def test_payroll_manager_cannot_access_enrollment_for_another_company(self):
        own_company = self._make_company("BPJS Enrollment Access Company")
        other_company = self._make_company("BPJS Other Enrollment Company")
        own_employee = self._make_employee(
            own_company, "BPJS Enrollment Access Employee"
        )
        other_employee = self._make_employee(
            other_company, "BPJS Other Enrollment Employee"
        )
        own = self.env["l10n.id.bpjs.ket.participation"].create(
            {
                "employee_id": own_employee.id,
                "company_id": own_company.id,
                "program": "jht",
                "status": "applicable",
                "date_start": "2026-01-01",
                "date_end": "2026-12-31",
            }
        )
        other = self.env["l10n.id.bpjs.ket.participation"].create(
            {
                "employee_id": other_employee.id,
                "company_id": other_company.id,
                "program": "jht",
                "status": "applicable",
                "date_start": "2026-01-01",
                "date_end": "2026-12-31",
            }
        )
        manager = new_test_user(
            self.env,
            login="bpjs_ket_company_manager",
            groups="payroll.group_payroll_manager",
            company_id=own_company.id,
            company_ids=[Command.set([own_company.id])],
        )
        self.env.invalidate_all()
        restricted = (
            self.env["l10n.id.bpjs.ket.participation"]
            .with_user(manager)
            .with_context(allowed_company_ids=[own_company.id])
        )
        self.assertEqual(
            restricted.search([("id", "in", (own | other).ids)]).ids, own.ids
        )
        with self.assertRaises(AccessError):
            restricted.browse(other.id).read(["status"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                {
                    "employee_id": other_employee.id,
                    "company_id": other_company.id,
                    "program": "jkk",
                    "status": "applicable",
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                }
            )

    def test_hr_enrollment_is_limited_to_allowed_companies(self):
        company = self._make_company("BPJS Allowed Enrollment Company")
        other_company = self._make_company("BPJS Restricted Enrollment Company")
        employee = self._make_employee(
            other_company, "BPJS Restricted Enrollment Employee"
        )
        hr_user = new_test_user(
            self.env,
            login="bpjs_ket_enrollment_company_hr",
            groups="hr.group_hr_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        model = (
            self.env["l10n.id.bpjs.ket.participation"]
            .with_user(hr_user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )

        with self.assertRaises(AccessError), self.cr.savepoint():
            model.create(
                {
                    "employee_id": employee.id,
                    "company_id": other_company.id,
                    "program": "jht",
                    "status": "applicable",
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                }
            )
