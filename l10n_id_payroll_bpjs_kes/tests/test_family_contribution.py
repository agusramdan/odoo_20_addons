from datetime import date

from psycopg2 import IntegrityError

from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import Form
from odoo.tests.common import new_test_user
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestAdditionalFamilyContribution(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _make_case(
        self,
        name,
        wage=10_000_000,
        *,
        family_count=0,
        authorized=False,
        month_start=date(2026, 12, 1),
        month_end=date(2026, 12, 31),
        floor=5_000_000,
        include_family_record=True,
    ):
        idr = self.env.ref("base.IDR")
        idr.active = True
        company = self.env["res.company"].create(
            {
                "name": f"{name} Company",
                "currency_id": idr.id,
            }
        )
        location = (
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
                "contract_date_start": month_start,
                "wage": wage,
                "work_location_id": location.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True

        with Form(
            self.env["l10n.id.bpjs.kes.participation"].with_company(company)
        ) as form:
            form.employee_id = employee
            form.company_id = company
            form.status = "applicable"
            form.date_start = month_start
            form.date_end = month_end
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": floor,
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        with Form(
            self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company)
        ) as form:
            form.company_id = company
            form.floor_type = "regional"
            form.date_start = month_start
            form.date_end = month_end
        if include_family_record:
            with Form(
                self.env["l10n.id.bpjs.kes.additional.family"].with_company(company)
            ) as form:
                form.employee_id = employee
                form.company_id = company
                form.additional_family_count = family_count
                form.written_authorization_on_file = authorized
                form.date_start = month_start
                form.date_end = month_end

        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Structure",
                    "rule_ids": [
                        Command.set(
                            [
                                self.env.ref(
                                    "l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"
                                ).id,
                                self.env.ref(
                                    "l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"
                                ).id,
                                self.env.ref(
                                    "l10n_id_payroll_bpjs_kes.salary_rule_additional_family_employee"
                                ).id,
                            ]
                        )
                    ],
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
                    "date_from": month_start,
                    "date_to": month_end,
                }
            )
        )
        return {
            "company": company,
            "employee": employee,
            "location": location,
            "version": version,
            "structure": structure,
            "payslip": payslip,
        }

    def _family_line(self, payslip):
        return payslip.line_ids.filtered(
            lambda line: (
                line.l10n_id_bpjs_kes_result_kind == "additional_family_employee"
            )
        )

    def test_zero_one_and_multiple_registered_members_have_a_separate_employee_result(
        self,
    ):
        for name, count, expected_total in (
            ("No Additional Family", 0, 0),
            ("One Additional Family", 1, -100_000),
            ("Two Additional Family", 2, -200_000),
        ):
            with self.subTest(count=count):
                case = self._make_case(name, family_count=count, authorized=count > 0)
                case["payslip"].compute_sheet()
                family_line = self._family_line(case["payslip"])
                if count:
                    self.assertEqual(len(family_line), 1)
                    self.assertEqual(family_line.total, expected_total)
                    self.assertEqual(family_line.employee_id, case["employee"])
                    self.assertEqual(
                        family_line.l10n_id_bpjs_kes_company_id, case["company"]
                    )
                    self.assertEqual(
                        family_line.l10n_id_bpjs_kes_contribution_month,
                        date(2026, 12, 1),
                    )
                    if count == 2:
                        employee_line = case["payslip"].line_ids.filtered(
                            lambda line: (
                                line.l10n_id_bpjs_kes_result_kind == "standard_employee"
                            )
                        )
                        employer_line = case["payslip"].line_ids.filtered(
                            lambda line: (
                                line.l10n_id_bpjs_kes_result_kind == "standard_employer"
                            )
                        )
                        self.assertEqual(employee_line.total, -100_000)
                        self.assertEqual(employer_line.total, 400_000)
                else:
                    self.assertFalse(family_line)

    def test_only_one_draft_can_be_confirmed_for_an_employee_company_and_month(self):
        case = self._make_case(
            "Duplicate Confirmation", family_count=1, authorized=True
        )
        duplicate = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )

        self.assertEqual(case["payslip"].state, "draft")
        self.assertEqual(duplicate.state, "draft")
        case["payslip"].action_payslip_done()

        with (
            self.assertRaisesRegex(UserError, "active BPJS contribution"),
            self.cr.savepoint(),
        ):
            duplicate.action_payslip_done()

        self.assertEqual(case["payslip"].state, "done")
        self.assertEqual(duplicate.state, "draft")

    def test_refund_copies_original_shares_and_allows_replacement(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case("Historical Refund", family_count=2, authorized=True)
        original = case["payslip"]
        original.action_payslip_done()
        original_lines = {
            line.l10n_id_bpjs_kes_result_kind: line
            for line in original.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }
        self.assertEqual(
            {kind: line.total for kind, line in original_lines.items()},
            {
                "standard_employee": -100_000,
                "standard_employer": 400_000,
                "additional_family_employee": -200_000,
            },
        )

        case["version"].write({"wage": 15_000_000})
        case["version"].l10n_id_bpjs_kes_wage_reviewed = True
        family_coverage = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("date_start", "=", date(2026, 12, 1)),
            ]
        )
        family_coverage.write({"additional_family_count": 3})
        parameter = self.env["l10n.id.bpjs.kes.parameter"].search(
            [
                ("date_start", "=", date(2026, 12, 1)),
            ]
        )
        parameter.write(
            {
                "employee_rate": 2,
                "employer_rate": 3,
                "additional_family_rate": 2,
                "change_reason": "Historical refund workflow regression.",
            }
        )
        self.env.ref(
            "l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"
        ).code = "BPJS_EMPLOYEE_RENAMED"

        original.refund_sheet()
        refund = original.refunded_id
        self.assertEqual(refund.state, "done")
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.l10n_id_bpjs_kes_refund_original_id, original)
        refund_lines = {
            line.l10n_id_bpjs_kes_result_kind: line
            for line in refund.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }
        self.assertEqual(set(refund_lines), set(original_lines))
        self.assertEqual(
            {kind: -line.total for kind, line in refund_lines.items()},
            {
                "standard_employee": 100_000,
                "standard_employer": -400_000,
                "additional_family_employee": 200_000,
            },
        )
        for kind, original_line in original_lines.items():
            refund_line = refund_lines[kind]
            self.assertEqual(refund_line.total, original_line.total)
            self.assertEqual(refund_line.employee_id, original_line.employee_id)
            self.assertEqual(refund_line.l10n_id_bpjs_kes_company_id, case["company"])
            self.assertEqual(
                refund_line.l10n_id_bpjs_kes_contribution_month, date(2026, 12, 1)
            )

        with (
            self.assertRaisesRegex(UserError, "fully refunded only once"),
            self.cr.savepoint(),
        ):
            original.refund_sheet()

        replacement = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        replacement.action_payslip_done()
        replacement_lines = {
            line.l10n_id_bpjs_kes_result_kind: line.total
            for line in replacement.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        }
        self.assertEqual(
            replacement_lines,
            {
                "standard_employee": -240_000,
                "standard_employer": 360_000,
                "additional_family_employee": -720_000,
            },
        )
        with self.assertRaisesRegex(UserError, "fully refunded BPJS contribution"):
            original.action_payslip_draft()
        self.assertEqual(original.state, "done")
        with (
            self.assertRaisesRegex(UserError, "active BPJS contribution"),
            self.cr.savepoint(),
        ):
            refund.action_payslip_cancel()
        self.assertEqual(refund.state, "done")

        replacement.action_payslip_cancel()
        refund.action_payslip_cancel()
        self.assertEqual(refund.state, "cancel")

    def test_cancelled_contribution_cannot_be_reopened_over_active_replacement(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case("Cancelled Replacement")
        original = case["payslip"]
        original.action_payslip_done()
        original.action_payslip_cancel()
        replacement = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        replacement.action_payslip_done()

        with (
            self.assertRaisesRegex(UserError, "replacement is active"),
            self.cr.savepoint(),
        ):
            original.action_payslip_draft()
        self.assertEqual(original.state, "cancel")

        replacement.action_payslip_cancel()
        original.action_payslip_draft()
        original.action_payslip_done()
        self.assertEqual(original.state, "done")

    def test_active_contribution_slots_are_scoped_by_employee_and_month(self):
        case = self._make_case("Contribution Scope")
        original = case["payslip"]
        original.action_payslip_done()

        other_employee = (
            self.env["hr.employee"]
            .with_company(case["company"])
            .create(
                {
                    "name": "BPJS Contribution Scope Other Employee",
                    "company_id": case["company"].id,
                }
            )
        )
        other_version = other_employee.version_id
        other_version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 31),
                "wage": 10_000_000,
                "work_location_id": case["location"].id,
            }
        )
        other_version.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.bpjs.kes.participation"].with_company(case["company"]).create(
            {
                "employee_id": other_employee.id,
                "company_id": case["company"].id,
                "status": "applicable",
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        self.env["l10n.id.bpjs.kes.additional.family"].with_company(
            case["company"]
        ).create(
            {
                "employee_id": other_employee.id,
                "company_id": case["company"].id,
                "additional_family_count": 0,
                "written_authorization_on_file": False,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        other_employee_slip = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": other_employee.id,
                    "contract_id": other_version.id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        other_employee_slip.action_payslip_done()

        participation = self.env["l10n.id.bpjs.kes.participation"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
            ]
        )
        family_coverage = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
            ]
        )
        minimum_wage = self.env["l10n.id.payroll.minimum.wage"].search(
            [
                ("company_id", "=", case["company"].id),
                ("work_location_id", "=", case["location"].id),
            ]
        )
        floor_policy = self.env["l10n.id.bpjs.kes.floor.policy"].search(
            [
                ("company_id", "=", case["company"].id),
            ]
        )
        period_end = date(2027, 1, 31)
        participation.write({"date_end": period_end})
        family_coverage.write({"date_end": period_end})
        minimum_wage.write({"date_end": period_end})
        floor_policy.write({"date_end": period_end})
        case["version"].write({"contract_date_end": period_end})
        case["version"].l10n_id_bpjs_kes_wage_reviewed = True
        next_month_slip = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2027, 1, 1),
                    "date_to": period_end,
                }
            )
        )
        next_month_slip.action_payslip_done()

        self.assertEqual(original.state, "done")
        self.assertEqual(other_employee_slip.state, "done")
        self.assertEqual(next_month_slip.state, "done")

    def test_family_employee_deduction_can_be_included_in_net_pay(self):
        case = self._make_case(
            "Family Net Pay",
            family_count=2,
            authorized=True,
        )
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(case["company"])
            .create(
                {
                    "name": "Family Net Pay Test",
                    "code": f"FAMILY_NET_{case['employee'].id}",
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(case["company"])
            .create(
                {
                    "name": "Family Net Pay Test Rule",
                    "code": f"FAMILY_NET_PAY_{case['employee'].id}",
                    "category_id": net_category.id,
                    "sequence": 200,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": (
                        "result = 10000000 + categories.BPJS_EMPLOYEE "
                        "+ categories.BPJS_ADDITIONAL_FAMILY"
                    ),
                }
            )
        )
        case["structure"].write({"rule_ids": [Command.link(net_rule.id)]})
        case["payslip"].compute_sheet()

        self.assertEqual(self._family_line(case["payslip"]).total, -200_000)
        net_line = case["payslip"].line_ids.filtered(
            lambda line: line.salary_rule_id == net_rule
        )
        self.assertEqual(net_line.total, 9_700_000)

    def test_family_rate_is_rounded_per_person_before_multiplication(self):
        case = self._make_case(
            "Per Person Rounding",
            wage=5_000_050,
            family_count=2,
            authorized=True,
        )
        case["payslip"].compute_sheet()

        family_line = self._family_line(case["payslip"])
        employee_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employee"
        )
        employer_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_kes_result_kind == "standard_employer"
        )
        self.assertEqual(family_line.total, -100_002)
        self.assertEqual(employee_line.total, -50_001)
        self.assertEqual(employer_line.total, 200_002)

    def test_positive_count_requires_written_deduction_authorization(self):
        case = self._make_case(
            "Missing Family Authorization",
            family_count=1,
            authorized=False,
        )

        with (
            self.assertRaisesRegex(
                UserError, "written additional-family deduction authorization"
            ),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

    def test_missing_family_count_stops_calculation(self):
        case = self._make_case("Missing Family Count", include_family_record=False)

        with (
            self.assertRaisesRegex(UserError, "Record the additional-family count"),
            self.cr.savepoint(),
        ):
            case["payslip"].compute_sheet()

    def test_an_authorized_parent_needs_no_spouse_or_child_identity_records(self):
        case = self._make_case(
            "Registered Parent",
            wage=5_000_000,
            family_count=1,
            authorized=True,
        )
        case["payslip"].compute_sheet()

        self.assertEqual(self._family_line(case["payslip"]).total, -50_000)

    def test_negative_family_count_is_rejected(self):
        case = self._make_case("Invalid Family Count", include_family_record=False)

        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            self.env["l10n.id.bpjs.kes.additional.family"].with_company(
                case["company"]
            ).create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": -1,
                    "written_authorization_on_file": True,
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2026, 12, 31),
                }
            )

    def test_family_period_values_are_stored_for_each_effective_month(self):
        case = self._make_case(
            "Stored Family Period Values",
            family_count=1,
            authorized=True,
        )
        january = (
            self.env["l10n.id.bpjs.kes.additional.family"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": 2,
                    "written_authorization_on_file": False,
                    "date_start": date(2027, 1, 1),
                    "date_end": date(2027, 1, 31),
                }
            )
        )
        december = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("date_start", "=", date(2026, 12, 1)),
            ]
        )

        self.assertEqual(december.additional_family_count, 1)
        self.assertTrue(december.written_authorization_on_file)
        self.assertEqual(december.date_start, date(2026, 12, 1))
        self.assertEqual(december.date_end, date(2026, 12, 31))
        self.assertEqual(january.additional_family_count, 2)
        self.assertFalse(january.written_authorization_on_file)
        self.assertEqual(january.date_start, date(2027, 1, 1))
        self.assertEqual(january.date_end, date(2027, 1, 31))

    def test_family_count_and_authorization_are_effective_dated(self):
        case = self._make_case(
            "Effective Family Count",
            family_count=1,
            authorized=True,
        )
        case["payslip"].compute_sheet()
        family = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
            ]
        )
        january = (
            self.env["l10n.id.bpjs.kes.additional.family"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": 2,
                    "written_authorization_on_file": False,
                    "date_start": date(2027, 1, 1),
                    "date_end": date(2027, 1, 31),
                }
            )
        )
        self.env["l10n.id.bpjs.kes.participation"].with_company(case["company"]).create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "status": "applicable",
                "date_start": date(2027, 1, 1),
                "date_end": date(2027, 1, 31),
            }
        )
        self.env["l10n.id.payroll.minimum.wage"].with_company(case["company"]).create(
            {
                "company_id": case["company"].id,
                "work_location_id": case["location"].id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2027, 1, 1),
                "date_end": date(2027, 1, 31),
            }
        )
        with Form(
            self.env["l10n.id.bpjs.kes.floor.policy"].with_company(case["company"])
        ) as form:
            form.company_id = case["company"]
            form.floor_type = "regional"
            form.date_start = date(2027, 1, 1)
            form.date_end = date(2027, 1, 31)
        january_payslip = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["structure"].id,
                    "date_from": date(2027, 1, 1),
                    "date_to": date(2027, 1, 31),
                }
            )
        )
        with (
            self.assertRaisesRegex(
                UserError, "written additional-family deduction authorization"
            ),
            self.cr.savepoint(),
        ):
            january_payslip.compute_sheet()
        case["payslip"].compute_sheet()

        self.assertEqual(family.additional_family_count, 1)
        self.assertTrue(family.written_authorization_on_file)
        self.assertEqual(january.additional_family_count, 2)
        self.assertFalse(january.written_authorization_on_file)
        self.assertEqual(self._family_line(case["payslip"]).total, -100_000)
        self.assertFalse(self._family_line(january_payslip))

    def test_family_periods_reject_overlap_and_accept_adjacent_months(self):
        case = self._make_case(
            "Family Period Boundaries", family_count=1, authorized=True
        )
        family_model = self.env["l10n.id.bpjs.kes.additional.family"].with_company(
            case["company"]
        )

        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            family_model.create(
                {
                    "employee_id": case["employee"].id,
                    "company_id": case["company"].id,
                    "additional_family_count": 0,
                    "written_authorization_on_file": False,
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2027, 1, 31),
                }
            )

        january = family_model.create(
            {
                "employee_id": case["employee"].id,
                "company_id": case["company"].id,
                "additional_family_count": 0,
                "written_authorization_on_file": False,
                "date_start": date(2027, 1, 1),
                "date_end": date(2027, 1, 31),
            }
        )
        self.assertEqual(january.date_start, date(2027, 1, 1))

    def test_payroll_user_can_only_read_family_records_in_accessible_companies(self):
        own = self._make_case("Family Access Own", family_count=0)
        other = self._make_case("Family Access Other", family_count=0)
        own_family = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", own["employee"].id),
            ]
        )
        other_family = self.env["l10n.id.bpjs.kes.additional.family"].search(
            [
                ("employee_id", "=", other["employee"].id),
            ]
        )
        user = new_test_user(
            self.env,
            login="bpjs_family_company_user",
            groups="payroll.group_payroll_user",
            company_id=own["company"].id,
            company_ids=[Command.set([own["company"].id])],
        )
        self.env.invalidate_all()
        restricted = (
            self.env["l10n.id.bpjs.kes.additional.family"]
            .with_user(user)
            .with_context(allowed_company_ids=[own["company"].id])
        )

        self.assertEqual(
            restricted.search([("id", "in", own_family.ids + other_family.ids)]).ids,
            own_family.ids,
        )
        self.assertEqual(restricted.browse(own_family.id).additional_family_count, 0)
        with self.assertRaises(AccessError):
            restricted.browse(other_family.id).read(["additional_family_count"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(other_family.id).write({"additional_family_count": 1})
