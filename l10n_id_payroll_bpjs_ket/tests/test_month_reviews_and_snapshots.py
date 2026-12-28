from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from .test_standard_contribution import TestStandardContribution


class TestMonthReviewsAndSnapshots(TestStandardContribution):
    def test_hr_review_selects_a_whole_month_state_and_finalized_snapshot_is_immutable(
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(
            case["company"]
        )
        jkk = Participation.search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("program", "=", "jkk"),
            ]
        )
        jkk.date_end = date(2026, 3, 14)
        Participation.create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "program": "jkk",
                "status": "not_applicable",
                "date_start": date(2026, 3, 15),
                "date_end": date(2026, 3, 31),
            }
        )

        with self.assertRaisesRegex(
            UserError, "HR must record a contribution-month review"
        ):
            case["payslip"].compute_sheet()

        month_review_model = self.env[
            "l10n.id.bpjs.ket.employee.month.review"
        ].with_company(case["company"])
        with Form(
            month_review_model.with_context(
                default_employee_id=case["employee"].id,
                default_company_id=case["company"].id,
            )
        ) as form:
            form.contribution_month = date(2026, 3, 1)
            form.version_id = case["version"]
            form.jht_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jht"),
                ]
            )
            form.jkk_participation_id = jkk
            form.jkm_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkm"),
                ]
            )
            form.jp_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jp"),
                ]
            )
            form.jkp_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkp"),
                ]
            )
            form.reason = (
                "Use the reviewed JKK enrollment state for the full contribution month."
            )
        month_review = form.record

        case["payslip"].compute_sheet()
        jkk_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
        )
        self.assertEqual(jkk_line.total, 54_000)
        case["payslip"].action_payslip_done()

        snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].search(
            [
                ("payslip_id", "=", case["payslip"].id),
            ],
            order="id desc",
            limit=1,
        )
        self.assertEqual(snapshot.employee_review_id, month_review)
        self.assertEqual(snapshot.amounts["jkk_employer"], 54_000)
        self.assertEqual(
            snapshot.source_values["employee"]["participation"]["jkk"]["status"],
            "applicable",
        )
        self.assertTrue(snapshot.finalized_at)
        self.assertEqual(snapshot.finalized_by_id, self.env.user)

        jkk.status = "not_applicable"
        self.assertEqual(snapshot.amounts["jkk_employer"], 54_000)
        self.assertEqual(
            snapshot.source_values["employee"]["participation"]["jkk"]["status"],
            "applicable",
        )
        with (
            self.assertRaisesRegex(UserError, "snapshots cannot be changed"),
            self.cr.savepoint(),
        ):
            snapshot.sudo().write({"amounts": {"jkk_employer": 0}})

    def test_month_review_does_not_treat_missing_program_enrollment_as_not_applicable(
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(
            case["company"]
        )
        Participation.search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("program", "=", "jkm"),
            ]
        ).unlink()

        with self.assertRaisesRegex(UserError, "Record one BPJS JKM participation"):
            case["payslip"].compute_sheet()

        with Form(
            self.env["l10n.id.bpjs.ket.employee.month.review"]
            .with_company(case["company"])
            .with_context(
                default_employee_id=case["employee"].id,
                default_company_id=case["company"].id,
            )
        ) as form:
            form.contribution_month = date(2026, 3, 1)
            form.version_id = case["version"]
            form.jht_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jht"),
                ]
            )
            form.jkk_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkk"),
                ]
            )
            form.jp_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jp"),
                ]
            )
            form.jkp_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkp"),
                ]
            )
            form.reason = (
                "Review the existing enrollment records while JKM setup is missing."
            )

        with self.assertRaisesRegex(
            UserError, "explicit applicable or not-applicable JKM participation"
        ):
            case["payslip"].compute_sheet()

    def test_payroll_manager_review_selects_a_whole_month_employer_risk_class(self):
        case = self._make_case(fixed_allowance=0)
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"].with_company(
            case["company"]
        )
        first_size = EmployerSize.create(
            {
                "company_id": case["company"].id,
                "employer_size": "small",
                "date_start": date(2026, 3, 1),
                "date_end": date(2026, 3, 14),
            }
        )
        later_size = EmployerSize.create(
            {
                "company_id": case["company"].id,
                "employer_size": "large",
                "date_start": date(2026, 3, 15),
                "date_end": date(2026, 3, 31),
            }
        )
        RiskClass = self.env["l10n.id.bpjs.ket.risk.class"].with_company(
            case["company"]
        )
        risk_class = RiskClass.search([("company_id", "=", case["company"].id)])
        risk_class.date_end = date(2026, 3, 14)
        reviewed_risk_class = RiskClass.create(
            {
                "company_id": case["company"].id,
                "risk_class": "4",
                "date_start": date(2026, 3, 15),
                "date_end": date(2026, 3, 31),
            }
        )

        with self.assertRaisesRegex(
            UserError, "Payroll Manager must record a contribution-month review"
        ):
            case["payslip"].compute_sheet()

        CompanyReview = self.env["l10n.id.bpjs.ket.company.month.review"].with_company(
            case["company"]
        )
        with Form(CompanyReview) as form:
            form.contribution_month = date(2026, 3, 1)
            form.employer_size_id = later_size
            form.risk_class_id = reviewed_risk_class
            form.parameter_id = self.env.ref(
                "l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03"
            )
            form.reason = "Use BPJS risk class 4 for this contribution month."
        company_review = form.record

        case["payslip"].compute_sheet()
        jkk_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
        )
        self.assertEqual(jkk_line.total, 127_000)
        case["payslip"].action_payslip_done()
        snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].search(
            [
                ("payslip_id", "=", case["payslip"].id),
            ],
            order="id desc",
            limit=1,
        )
        self.assertEqual(snapshot.company_review_id, company_review)
        self.assertEqual(
            snapshot.source_values["company"]["employer_size"]["value"], "large"
        )
        self.assertEqual(snapshot.source_values["company"]["risk_class"]["value"], "4")
        self.assertEqual(snapshot.rates["jkk_employer"], 1.27)

        self.assertEqual(first_size.employer_size, "small")

    def test_payroll_manager_review_selects_midmonth_statutory_parameter_values(self):
        case = self._make_case(fixed_allowance=0)
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        march_parameter = self.env.ref(
            "l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03"
        )
        march_parameter.write(
            {
                "date_end": date(2026, 3, 14),
                "change_reason": "Split the March test period for a mid-month review.",
            }
        )
        later_parameter = Parameter.create(
            {
                "date_start": date(2026, 3, 15),
                "date_end": date(2026, 12, 31),
                "jkk_standard_rate_class_2": 0.60,
                "jp_wage_ceiling": 11_086_300,
                "change"
                "_reaso"
                "n": "Test a statutory rate update within the contribution month.",
            }
        )

        with self.assertRaisesRegex(
            UserError, "Payroll Manager must record a contribution-month review"
        ):
            case["payslip"].compute_sheet()

        with Form(
            self.env["l10n.id.bpjs.ket.company.month.review"].with_company(
                case["company"]
            )
        ) as form:
            form.contribution_month = date(2026, 3, 1)
            form.risk_class_id = self.env["l10n.id.bpjs.ket.risk.class"].search(
                [
                    ("company_id", "=", case["company"].id),
                ]
            )
            form.parameter_id = later_parameter
            form.reason = "Apply the reviewed JKK rate for the full contribution month."
        company_review = form.record

        case["payslip"].compute_sheet()
        jkk_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
        )
        self.assertEqual(jkk_line.total, 60_000)
        case["payslip"].action_payslip_done()
        snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].search(
            [
                ("payslip_id", "=", case["payslip"].id),
            ],
            order="id desc",
            limit=1,
        )
        self.assertEqual(snapshot.company_review_id, company_review)
        self.assertEqual(snapshot.rates["jkk_employer"], 0.60)
        self.assertEqual(
            snapshot.source_values["company"]["parameter"]["id"], later_parameter.id
        )

    def test_midmonth_jkp_registration_uses_exact_registration_date_and_reviewed_month_state(  # noqa: E501
        self,
    ):
        case = self._make_case(risk_class="1", fixed_allowance=0)
        case["employee"].birthday = date(1972, 3, 16)
        indonesia = self.env["res.country"].search([("code", "=", "ID")], limit=1)
        case["version"].country_id = indonesia
        self.env["l10n.id.bpjs.ket.employer.size"].with_company(case["company"]).create(
            {
                "company_id": case["company"].id,
                "employer_size": "medium",
                "date_start": date(2026, 3, 1),
                "date_end": date(2026, 3, 31),
            }
        )
        self.env["l10n.id.bpjs.ket.jkn.enrollment"].with_company(
            case["company"]
        ).create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "status": "applicable",
                "date_start": date(2026, 3, 1),
                "date_end": date(2026, 3, 31),
            }
        )
        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(
            case["company"]
        )
        jkp_not_applicable = Participation.search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("program", "=", "jkp"),
            ]
        )
        jkp_not_applicable.date_end = date(2026, 3, 14)
        jkp_active = Participation.create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "program": "jkp",
                "status": "applicable",
                "date_start": date(2026, 3, 15),
                "date_end": date(2026, 3, 31),
                "registration_date": date(2026, 3, 15),
            }
        )

        with self.assertRaisesRegex(
            UserError, "HR must record a contribution-month review"
        ):
            case["payslip"].compute_sheet()

        with Form(
            self.env["l10n.id.bpjs.ket.employee.month.review"]
            .with_company(case["company"])
            .with_context(
                default_employee_id=case["employee"].id,
                default_company_id=case["company"].id,
            )
        ) as form:
            form.contribution_month = date(2026, 3, 1)
            form.version_id = case["version"]
            form.jht_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jht"),
                ]
            )
            form.jkk_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkk"),
                ]
            )
            form.jkm_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jkm"),
                ]
            )
            form.jp_participation_id = Participation.search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("program", "=", "jp"),
                ]
            )
            form.jkp_participation_id = jkp_active
            form.jkn_enrollment_id = self.env["l10n.id.bpjs.ket.jkn.enrollment"].search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                ]
            )
            form.reason = (
                "Recognize the JKP registration from 15 March for the full "
                "monthly contribution state."
            )
        month_review = form.record

        case["payslip"].compute_sheet()
        lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in case["payslip"].line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        self.assertEqual(lines["jkk_employer"].total, 10_000)
        self.assertEqual(lines["jkm_employer"].total, 20_000)
        case["payslip"].action_payslip_done()
        snapshot = self.env["l10n.id.bpjs.ket.calculation.snapshot"].search(
            [
                ("payslip_id", "=", case["payslip"].id),
            ],
            order="id desc",
            limit=1,
        )
        self.assertEqual(snapshot.employee_review_id, month_review)
        self.assertEqual(
            snapshot.source_values["employee"]["participation"]["jkp"][
                "registration_date"
            ],
            "2026-03-15",
        )

    def test_month_review_roles_and_company_scope_are_enforced(self):
        case = self._make_case(fixed_allowance=0)
        company = case["company"]
        other_company = (
            self.env["res.company"]
            .sudo()
            .create({"name": "BPJS Review Restricted Company"})
        )
        other_employee = (
            self.env["hr.employee"]
            .with_company(other_company)
            .create(
                {
                    "name": "BPJS Review Restricted Employee",
                    "company_id": other_company.id,
                }
            )
        )
        hr_user = new_test_user(
            self.env,
            login="bpjs_ket_month_review_hr",
            groups="hr.group_hr_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        payroll_manager = new_test_user(
            self.env,
            login="bpjs_ket_month_review_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()

        manager_employee_review = (
            self.env["l10n.id.bpjs.ket.employee.month.review"]
            .with_user(payroll_manager)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        manager_employee_review_record = manager_employee_review.create(
            {
                "employee_id": case["employee"].id,
                "company_id": company.id,
                "contribution_month": date(2026, 3, 1),
                "version_id": case["version"].id,
                "reason": "A Payroll Manager records an employee review through the "
                "implied HR role.",
            }
        )
        self.assertEqual(manager_employee_review_record.reviewed_by_id, payroll_manager)

        hr_company_review = (
            self.env["l10n.id.bpjs.ket.company.month.review"]
            .with_user(hr_user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            hr_company_review.create(
                {
                    "company_id": company.id,
                    "contribution_month": date(2026, 3, 1),
                    "risk_class_id": self.env["l10n.id.bpjs.ket.risk.class"]
                    .search(
                        [
                            ("company_id", "=", company.id),
                        ]
                    )
                    .id,
                    "parameter_id": self.env.ref(
                        "l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03"
                    ).id,
                    "rea"
                    "son": "An HR user cannot record a Payroll Manager company review.",
                }
            )

        payroll_company_review = (
            self.env["l10n.id.bpjs.ket.company.month.review"]
            .with_user(payroll_manager)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        risk_class = self.env["l10n.id.bpjs.ket.risk.class"].search(
            [
                ("company_id", "=", company.id),
            ]
        )
        accepted_review = payroll_company_review.create(
            {
                "company_id": company.id,
                "contribution_month": date(2026, 3, 1),
                "risk_class_id": risk_class.id,
                "parameter_id": self.env.ref(
                    "l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03"
                ).id,
                "r"
                "e"
                "a"
                "s"
                "o"
                "n": "Review company contribution settings within the allowed company.",
            }
        )
        self.assertEqual(accepted_review.reviewed_by_id, payroll_manager)

        other_risk_class = (
            self.env["l10n.id.bpjs.ket.risk.class"]
            .with_company(other_company)
            .create(
                {
                    "company_id": other_company.id,
                    "risk_class": "2",
                    "date_start": date(2026, 3, 1),
                    "date_end": date(2026, 3, 31),
                }
            )
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            payroll_company_review.create(
                {
                    "company_id": other_company.id,
                    "contribution_month": date(2026, 3, 1),
                    "risk_class_id": other_risk_class.id,
                    "parameter_id": self.env.ref(
                        "l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03"
                    ).id,
                    "reason": "A Payroll Manager cannot review another company.",
                }
            )

        restricted_employee_review = (
            self.env["l10n.id.bpjs.ket.employee.month.review"]
            .with_user(hr_user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted_employee_review.create(
                {
                    "employee_id": other_employee.id,
                    "company_id": other_company.id,
                    "contribution_month": date(2026, 3, 1),
                    "version_id": other_employee.version_id.id,
                    "reaso"
                    "n": "An HR user cannot review an employee in another company.",
                }
            )
