from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestHistoricalReviews(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _make_case(self, name, wage):
        idr = self.env.ref("base.IDR")
        idr.active = True
        company = self.env["res.company"].create(
            {
                "name": f"{name} Company",
                "currency_id": idr.id,
            }
        )
        workplace = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Workplace",
                    "company_id": company.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 31),
                "wage": wage,
                "work_location_id": workplace.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True
        with Form(
            self.env["l10n.id.bpjs.kes.participation"].with_company(company)
        ) as form:
            form.employee_id = employee
            form.company_id = company
            form.status = "applicable"
            form.date_start = date(2026, 12, 1)
            form.date_end = date(2026, 12, 31)
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": workplace.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company).create(
            {
                "company_id": company.id,
                "floor_type": "regional",
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        rules = [
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"),
            self.env.ref("l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"),
        ]
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Structure",
                    "rule_ids": [Command.set([rule.id for rule in rules])],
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
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        return {
            "company": company,
            "workplace": workplace,
            "employee": employee,
            "version": version,
            "payslip": payslip,
        }

    def _bpjs_lines(self, payslip):
        return (
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employee"
            ),
            payslip.line_ids.filtered(
                lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employer"
            ),
        )

    def test_midmonth_wage_review_selects_a_version_and_calculates_once(self):
        case = self._make_case("Reviewed Midmonth Wage", 10_000_000)
        first_version = case["version"]
        first_version.write(
            {"date_version": date(2026, 12, 1), "contract_date_end": date(2026, 12, 14)}
        )
        selected_version = case["employee"].create_version(
            {
                "date_version": date(2026, 12, 15),
                "contract_date_start": date(2026, 12, 15),
                "contract_date_end": date(2026, 12, 31),
                "wage": 11_000_000,
                "work_location_id": case["workplace"].id,
            }
        )
        selected_version.l10n_id_bpjs_kes_wage_reviewed = True
        case["payslip"].contract_id = False

        with (
            self.assertRaisesRegex(UserError, "review the period"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

        hr_user = new_test_user(
            self.env,
            login="bpjs_review_hr_month",
            groups="hr.group_hr_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()
        hr_group = self.env.ref("hr.group_hr_user")
        hr_review_access = (
            self.env["ir.access"]
            .sudo()
            .search(
                [
                    (
                        "model_id",
                        "=",
                        self.env["ir.model"]._get_id("l10n.id.bpjs.kes.month.review"),
                    ),
                    ("group_id", "=", hr_group.id),
                ],
                limit=1,
            )
        )
        self.assertTrue(hr_review_access)
        self.assertIn("r", hr_review_access.operation)
        self.assertIn(hr_group, hr_user.all_group_ids)
        other_employee = (
            self.env["hr.employee"]
            .with_company(case["company"])
            .create(
                {
                    "name": "Other Employee Outside This Review",
                    "company_id": case["company"].id,
                }
            )
        )
        other_version = other_employee.version_id
        other_version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 31),
                "wage": 15_000_000,
                "work_location_id": case["workplace"].id,
            }
        )
        other_version.l10n_id_bpjs_kes_wage_reviewed = True
        with self.assertRaises(AccessError), self.cr.savepoint():
            _ = other_version.with_user(hr_user).wage
        with (
            self.assertRaisesRegex(
                ValidationError, "Choose BPJS review source versions"
            ),
            self.cr.savepoint(),
        ):
            self.env["l10n.id.bpjs.kes.month.review"].with_user(hr_user).with_company(
                case["company"]
            ).create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "contribution_month": date(2026, 12, 1),
                    "wage_version_id": other_version.id,
                    "floor_version_id": first_version.id,
                    "reason": "Try a version from another employee.",
                }
            )
        hr_employee = (
            case["employee"]
            .with_user(hr_user)
            .with_context(allowed_company_ids=[case["company"].id])
            .with_company(case["company"])
        )
        with (
            Form(hr_employee) as employee_form,
            employee_form.l10n_id_bpjs_kes_month_review_ids.new() as form,
        ):
            form.company_id = case["company"]
            form.contribution_month = date(2026, 12, 1)
            form.wage_version_id = selected_version
            form.floor_version_id = first_version
            form.reason = "Use the revised full monthly wage for December."
        review = case["payslip"].l10n_id_bpjs_kes_month_review_ids
        payroll_values = case["payslip"].get_payroll_dict(case["employee"].version_ids)

        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(len(employee_line), 1)
        self.assertEqual(len(employer_line), 1)
        self.assertEqual(employee_line.total, -110_000)
        self.assertEqual(employer_line.total, 440_000)
        self.assertEqual(employee_line.contract_id, first_version)
        self.assertEqual(payroll_values["bpjs_standard_contribution_base"], 11_000_000)
        self.assertEqual(payroll_values["bpjs_standard_additional_family_rate"], 1.0)
        self.assertEqual(review.wage_version_id, selected_version)
        self.assertEqual(review.floor_version_id, first_version)
        self.assertEqual(
            review.reason, "Use the revised full monthly wage for December."
        )
        self.assertEqual(review.reviewed_by_id, hr_user)

    def test_hr_selects_wage_and_floor_from_different_versions(self):
        case = self._make_case("Independent Wage and Floor", 4_000_000)
        wage_version = case["version"]
        wage_version.write(
            {"date_version": date(2026, 12, 1), "contract_date_end": date(2026, 12, 14)}
        )
        floor_workplace = (
            self.env["hr.work.location"]
            .with_company(case["company"])
            .create(
                {
                    "name": "December Midmonth Workplace",
                    "company_id": case["company"].id,
                }
            )
        )
        floor_version = case["employee"].create_version(
            {
                "date_version": date(2026, 12, 15),
                "contract_date_start": date(2026, 12, 15),
                "contract_date_end": date(2026, 12, 31),
                "wage": 12_000_000,
                "work_location_id": floor_workplace.id,
            }
        )
        floor_version.l10n_id_bpjs_kes_wage_reviewed = True
        minimum_wage = (
            self.env["l10n.id.payroll.minimum.wage"]
            .with_company(case["company"])
            .create(
                {
                    "company_id": case["company"].id,
                    "work_location_id": floor_workplace.id,
                    "reference_type": "umk",
                    "amount": 6_000_000,
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2026, 12, 31),
                }
            )
        )
        case["payslip"].contract_id = False

        with Form(
            self.env["l10n.id.bpjs.kes.month.review"].with_company(case["company"])
        ) as form:
            form.employee_id = case["employee"]
            form.company_id = case["company"]
            form.contribution_month = date(2026, 12, 1)
            form.wage_version_id = wage_version
            form.floor_version_id = floor_version
            form.reason = (
                "Use the first version's full monthly wage and the later "
                "workplace floor."
            )
        month_review = case["payslip"].l10n_id_bpjs_kes_month_review_ids

        with (
            self.assertRaisesRegex(UserError, "Payroll Manager must review"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

        manager = new_test_user(
            self.env,
            login="bpjs_review_floor_manager",
            groups="payroll.group_payroll_manager",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()
        parameter = self.env.ref("l10n_id_payroll_bpjs_kes.bpjs_parameters_2026_12")
        floor_policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        with Form(
            self.env["l10n.id.bpjs.kes.parameter.review"]
            .with_user(manager)
            .with_company(case["company"])
        ) as form:
            form.payslip_id = case["payslip"]
            form.month_review_id = month_review
            form.parameter_id = parameter
            form.floor_version_id = floor_version
            form.floor_policy_id = floor_policy
            form.minimum_wage_id = minimum_wage
            form.reason = "Confirm the selected workplace's six-million-rupiah floor."

        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        parameter_review = case["payslip"].l10n_id_bpjs_kes_parameter_review_ids
        self.assertEqual(len(employee_line), 1)
        self.assertEqual(len(employer_line), 1)
        self.assertEqual(employee_line.total, -60_000)
        self.assertEqual(employer_line.total, 240_000)
        self.assertEqual(month_review.wage_version_id, wage_version)
        self.assertEqual(month_review.floor_version_id, floor_version)
        self.assertEqual(parameter_review.minimum_wage_id, minimum_wage)
        self.assertEqual(parameter_review.floor_amount, 6_000_000)
        self.assertEqual(parameter_review.reviewed_by_id, manager)

    def test_only_payroll_manager_can_review_midmonth_parameters(self):
        case = self._make_case("Manager Parameter Review", 10_000_000)
        parameter = self.env.ref("l10n_id_payroll_bpjs_kes.bpjs_parameters_2026_12")
        parameter.write(
            {
                "date_end": date(2026, 12, 15),
                "ch"
                "an"
                "ge"
                "_r"
                "ea"
                "so"
                "n": "Prepare a new rate and ceiling for the second half of December.",
            }
        )
        self.env.invalidate_all()
        self.assertEqual(parameter.date_end, date(2026, 12, 15))
        next_parameter = self.env["l10n.id.bpjs.kes.parameter"].create(
            {
                "date_start": date(2026, 12, 16),
                "date_end": date(2026, 12, 31),
                "employee_rate": 2.0,
                "employer_rate": 5.0,
                "additional_family_rate": 1.0,
                "wage_ceiling": 8_000_000,
                "change_reason": "Use the test rates and ceiling from December 16.",
            }
        )
        with (
            self.assertRaisesRegex(UserError, "Payroll Manager must review"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

        hr_user = new_test_user(
            self.env,
            login="bpjs_review_hr_only",
            groups="hr.group_hr_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        unauthorized = (
            self.env["l10n.id.bpjs.kes.parameter.review"]
            .with_user(hr_user)
            .with_company(case["company"])
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            unauthorized.create(
                {
                    "payslip_id": case["payslip"].id,
                    "parameter_id": next_parameter.id,
                    "floor_version_id": case["version"].id,
                    "floor_policy_id": self.env["l10n.id.bpjs.kes.floor.policy"]
                    .search(
                        [
                            ("company_id", "=", case["company"].id),
                        ]
                    )
                    .id,
                    "minimum_wage_id": self.env["l10n.id.payroll.minimum.wage"]
                    .search(
                        [
                            ("company_id", "=", case["company"].id),
                        ]
                    )
                    .id,
                    "reason": "HR cannot approve statutory contribution parameters.",
                }
            )

        manager = new_test_user(
            self.env,
            login="bpjs_review_rate_manager",
            groups="payroll.group_payroll_manager",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()
        floor_policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        minimum_wage = self.env["l10n.id.payroll.minimum.wage"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        with Form(
            self.env["l10n.id.bpjs.kes.parameter.review"]
            .with_user(manager)
            .with_company(case["company"])
        ) as form:
            form.payslip_id = case["payslip"]
            form.parameter_id = next_parameter
            form.floor_version_id = case["version"]
            form.floor_policy_id = floor_policy
            form.minimum_wage_id = minimum_wage
            form.reason = (
                "Select the effective second-half rates and ceiling for December."
            )

        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        parameter_review = case["payslip"].l10n_id_bpjs_kes_parameter_review_ids
        self.assertEqual(len(employee_line), 1)
        self.assertEqual(len(employer_line), 1)
        self.assertEqual(employee_line.total, -160_000)
        self.assertEqual(employer_line.total, 400_000)
        self.assertEqual(parameter_review.parameter_id, next_parameter)
        self.assertEqual(parameter_review.wage_ceiling, 8_000_000)
        self.assertEqual(parameter_review.reviewed_by_id, manager)
        self.assertEqual(
            parameter_review.reason,
            "Select the effective second-half rates and ceiling for December.",
        )

    def test_finalized_payslip_stays_stable_until_manager_reopens_and_reviews(self):
        case = self._make_case("Historical Recalculation", 10_000_000)
        case["payslip"].compute_sheet()
        case["payslip"].action_payslip_done()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)

        parameter = self.env.ref("l10n_id_payroll_bpjs_kes.bpjs_parameters_2026_12")
        parameter.write(
            {
                "employee_rate": 2.0,
                "employer_rate": 5.0,
                "change_reason": (
                    "Verify the finalized December payslip retains its original "
                    "contribution values."
                ),
            }
        )
        self.env.invalidate_all()
        snapshots_before_recompute = case["payslip"].l10n_id_bpjs_kes_snapshot_ids.ids
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(case["payslip"].state, "done")
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)
        self.assertEqual(
            case["payslip"].l10n_id_bpjs_kes_snapshot_ids.ids,
            snapshots_before_recompute,
        )

        manager = new_test_user(
            self.env,
            login="bpjs_review_reopen_manager",
            groups="payroll.group_payroll_manager",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()
        case["payslip"].with_user(manager).with_context(
            allowed_company_ids=[case["company"].id]
        ).action_l10n_id_bpjs_kes_reopen()
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, -100_000)
        self.assertEqual(employer_line.total, 400_000)
        case["payslip"].action_payslip_draft()

        floor_policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        minimum_wage = self.env["l10n.id.payroll.minimum.wage"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        with Form(
            self.env["l10n.id.bpjs.kes.parameter.review"]
            .with_user(manager)
            .with_company(case["company"])
        ) as form:
            form.payslip_id = case["payslip"]
            form.parameter_id = parameter
            form.floor_version_id = case["version"]
            form.floor_policy_id = floor_policy
            form.minimum_wage_id = minimum_wage
            form.reason = (
                "Explicitly recalculate December using the selected reviewed "
                "parameter values."
            )
        case["payslip"].compute_sheet()
        employee_line, employer_line = self._bpjs_lines(case["payslip"])
        self.assertEqual(employee_line.total, -200_000)
        self.assertEqual(employer_line.total, 500_000)
        self.assertEqual(
            case["payslip"].l10n_id_bpjs_kes_snapshot_ids[0].employee_rate, 2.0
        )
        self.assertEqual(
            case["payslip"].l10n_id_bpjs_kes_parameter_review_ids[0].reviewed_by_id,
            manager,
        )
