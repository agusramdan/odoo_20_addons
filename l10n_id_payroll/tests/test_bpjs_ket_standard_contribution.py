import threading
from datetime import date
from queue import Queue
from uuid import uuid4

from dateutil.relativedelta import relativedelta

from odoo import SUPERUSER_ID, Command, api
from odoo.exceptions import UserError
from odoo.tests import Form

from odoo.addons.base.tests.common import BaseCommon


class TestStandardContribution(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "hr.group_hr_user",
        "hr.group_hr_manager",
        "payroll.group_payroll_user",
        "payroll.group_payroll_manager",
    )

    def _make_case(
        self,
        *,
        risk_class="2",
        wage=10_000_000,
        fixed_allowance=1_200_000,
        month_start=date(2026, 3, 1),
        company_name=None,
    ):
        month_end = month_start + relativedelta(months=1, days=-1)
        idr = self.env.ref("base.IDR")
        if company_name is None:
            company_name = f"BPJS Ketenagakerjaan Standard Company {uuid4().hex}"
        company = (
            self.env["res.company"]
            .sudo()
            .create(
                {
                    "name": company_name,
                    "currency_id": idr.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Standard Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": month_start,
                "wage": wage,
            }
        )
        if fixed_allowance:
            self.env["l10n.id.payroll.fixed.allowance"].create(
                {
                    "name": "Fixed Monthly Allowance",
                    "version_id": version.id,
                    "amount_type": "fixed",
                    "amount": fixed_allowance,
                }
            )
        else:
            version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed = True
        version.l10n_id_bpjs_ket_wage_reviewed = True

        Participation = self.env["l10n.id.bpjs.ket.participation"].with_company(company)
        for program, status in (
            ("jht", "applicable"),
            ("jkk", "applicable"),
            ("jkm", "applicable"),
            ("jp", "applicable"),
            ("jkp", "not_applicable"),
        ):
            with Form(Participation) as form:
                form.employee_id = employee
                form.program = program
                form.status = status
                form.date_start = month_start
                form.date_end = month_end

        self.env["l10n.id.bpjs.ket.risk.class"].with_company(company).create(
            {
                "company_id": company.id,
                "risk_class": risk_class,
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        rules = [
            self.env.ref(f"l10n_id_payroll.salary_rule_{name}")
            for name in (
                "jht_employee",
                "jht_employer",
                "jkk_employer",
                "jkm_employer",
                "jp_employee",
                "jp_employer",
            )
        ]
        gross_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Test Earnings",
                    "code": "KET_GROSS_TEST",
                }
            )
        )
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Test Net",
                    "code": "KET_NET_TEST",
                }
            )
        )
        gross_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "Prorated Test Earnings",
                    "code": "KET_GROSS_TEST",
                    "category_id": gross_category.id,
                    "sequence": 10,
                    "condition_select": "none",
                    "amount_select": "fix",
                    "amount_fix": 5_600_000,
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(company)
            .create(
                {
                    "name": "Test Net Pay",
                    "code": "KET_NET_TEST",
                    "category_id": net_category.id,
                    "sequence": 200,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": "result = categories.KET_GROSS_TEST + "
                    "categories.BPJS_KET_EMPLOYEE",
                }
            )
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": "BPJS Ketenagakerjaan Standard Structure",
                    "rule_ids": [
                        Command.set(
                            [*(rule.id for rule in rules), gross_rule.id, net_rule.id]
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
            "version": version,
            "payslip": payslip,
            "gross_rule": gross_rule,
            "net_rule": net_rule,
        }

    def _prepare_jkp_sources(self, case):
        month_start = case["payslip"].date_from
        month_end = month_start + relativedelta(months=1, days=-1)
        case["employee"].birthday = date(1990, 3, 1)
        indonesia = self.env["res.country"].search([("code", "=", "ID")], limit=1)
        case["version"].country_id = indonesia
        self.env["l10n.id.bpjs.ket.employer.size"].with_company(case["company"]).create(
            {
                "company_id": case["company"].id,
                "employer_size": "medium",
                "date_start": month_start,
                "date_end": month_end,
            }
        )
        jkn_model = self.env["l10n.id.bpjs.ket.jkn.enrollment"].with_company(
            case["company"]
        )
        with Form(jkn_model) as form:
            form.employee_id = case["employee"]
            form.status = "applicable"
            form.date_start = month_start
            form.date_end = month_end
        return self.env["l10n.id.bpjs.ket.participation"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
                ("program", "=", "jkp"),
                ("date_start", "=", month_start),
            ]
        )

    def _activate_jkp(self, case, registration_date=date(2026, 3, 1)):
        participation = self._prepare_jkp_sources(case)
        participation.write(
            {
                "status": "applicable",
                "registration_date": registration_date,
            }
        )
        return participation

    def test_get_lines_dict_handles_multiple_payslips(self):
        cases = [
            self._make_case(
                wage=9_000_000,
                fixed_allowance=0,
                company_name="BPJS Ketenagakerjaan Multi Payslip Company A",
            ),
            self._make_case(
                wage=12_000_000,
                fixed_allowance=0,
                company_name="BPJS Ketenagakerjaan Multi Payslip Company B",
            ),
        ]
        payslips = cases[0]["payslip"] | cases[1]["payslip"]
        payslips = payslips.with_context(
            allowed_company_ids=[case["company"].id for case in cases]
        )

        lines = payslips.get_lines_dict()

        for case in cases:
            key = f"BPJS_KET_JHT_EMPLOYEE-{case['version'].id}"
            line = lines[key]
            self.assertEqual(line["l10n_id_bpjs_ket_result_kind"], "jht_employee")
            self.assertEqual(line["l10n_id_bpjs_ket_program"], "jht")
            self.assertEqual(line["l10n_id_bpjs_ket_share"], "employee")
            self.assertEqual(line["l10n_id_bpjs_ket_company_id"], case["company"].id)
            self.assertEqual(
                line["l10n_id_bpjs_ket_contribution_month"], date(2026, 3, 1)
            )

    def test_regular_monthly_payslip_shows_separate_standard_program_shares(self):
        case = self._make_case()
        payslip = case["payslip"]

        payslip.action_payslip_done()

        lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in payslip.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
        }
        self.assertEqual(lines["jht_employee"].total, -224_000)
        self.assertEqual(lines["jht_employer"].total, 414_400)
        self.assertEqual(lines["jkk_employer"].total, 60_480)
        self.assertEqual(lines["jkm_employer"].total, 33_600)
        self.assertEqual(lines["jp_employee"].total, -110_863)
        self.assertEqual(lines["jp_employer"].total, 221_726)
        self.assertEqual(
            lines["jht_employee"].l10n_id_bpjs_ket_program,
            "jht",
        )
        self.assertEqual(lines["jht_employee"].l10n_id_bpjs_ket_share, "employee")
        self.assertEqual(
            lines["jht_employee"].l10n_id_bpjs_ket_company_id, case["company"]
        )
        self.assertEqual(
            lines["jht_employee"].l10n_id_bpjs_ket_contribution_month, date(2026, 3, 1)
        )
        net_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id == case["net_rule"]
        )
        self.assertEqual(net_line.total, 5_265_137)
        self.assertEqual(payslip.state, "done")

    def test_all_five_jkk_risk_classes_use_their_standard_rates(self):
        expected_amounts = {
            "1": 24_000,
            "2": 54_000,
            "3": 89_000,
            "4": 127_000,
            "5": 174_000,
        }
        for risk_class, expected_amount in expected_amounts.items():
            with self.subTest(risk_class=risk_class):
                case = self._make_case(risk_class=risk_class, fixed_allowance=0)
                case["payslip"].compute_sheet()
                jkk_line = case["payslip"].line_ids.filtered(
                    lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
                )
                self.assertEqual(jkk_line.total, expected_amount)

    def test_all_five_jkk_risk_classes_use_adjusted_rates_for_active_jkp(self):
        expected_jkk_amounts = {
            "1": 10_000,
            "2": 40_000,
            "3": 75_000,
            "4": 113_000,
            "5": 160_000,
        }
        for risk_class, expected_jkk_amount in expected_jkk_amounts.items():
            with self.subTest(risk_class=risk_class):
                case = self._make_case(risk_class=risk_class, fixed_allowance=0)
                self._activate_jkp(case)
                case["payslip"].compute_sheet()
                lines = {
                    line.l10n_id_bpjs_ket_result_kind: line
                    for line in case["payslip"].line_ids.filtered(
                        "l10n_id_bpjs_ket_result_kind"
                    )
                }
                self.assertEqual(lines["jkk_employer"].total, expected_jkk_amount)
                self.assertEqual(lines["jkm_employer"].total, 20_000)
                self.assertEqual(lines["jht_employee"].total, -200_000)
                self.assertEqual(lines["jht_employer"].total, 370_000)
                self.assertEqual(lines["jp_employee"].total, -100_000)
                self.assertEqual(lines["jp_employer"].total, 200_000)
                self.assertEqual(
                    set(lines),
                    {
                        "jht_employee",
                        "jht_employer",
                        "jkk_employer",
                        "jkm_employer",
                        "jp_employee",
                        "jp_employer",
                    },
                )

    def test_missing_jkp_registration_blocks_an_otherwise_eligible_employee(self):
        case = self._make_case(fixed_allowance=0)
        self._prepare_jkp_sources(case).unlink()

        with self.assertRaisesRegex(UserError, "record or correct the JKP enrollment"):
            case["payslip"].compute_sheet()

    def test_not_applicable_jkp_status_blocks_an_otherwise_eligible_employee(self):
        case = self._make_case(fixed_allowance=0)
        self._prepare_jkp_sources(case)

        with self.assertRaisesRegex(UserError, "record or correct the JKP enrollment"):
            case["payslip"].compute_sheet()

    def test_active_jkp_rechecks_same_employer_jkn_eligibility(self):
        case = self._make_case(fixed_allowance=0)
        self._activate_jkp(case)
        jkn = self.env["l10n.id.bpjs.ket.jkn.enrollment"].search(
            [
                ("employee_id", "=", case["employee"].id),
                ("company_id", "=", case["company"].id),
            ]
        )
        jkn.status = "not_applicable"

        with self.assertRaisesRegex(
            UserError, "JKN PPU enrollment through this employer"
        ):
            case["payslip"].compute_sheet()

    def test_registration_age_is_checked_on_the_actual_jkp_registration_date(self):
        case = self._make_case(risk_class="1", fixed_allowance=0)
        self._activate_jkp(case, registration_date=date(2026, 3, 2))
        case["employee"].birthday = date(1972, 3, 3)

        case["payslip"].compute_sheet()

        jkk_line = case["payslip"].line_ids.filtered(
            lambda line: line.l10n_id_bpjs_ket_result_kind == "jkk_employer"
        )
        self.assertEqual(jkk_line.total, 10_000)

    def test_february_uses_the_previous_jp_ceiling(self):
        case = self._make_case(month_start=date(2026, 2, 1))
        case["payslip"].compute_sheet()
        lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in case["payslip"].line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        self.assertEqual(lines["jp_employee"].total, -105_474)
        self.assertEqual(lines["jp_employer"].total, 210_948)

    def test_each_share_uses_half_up_whole_rupiah_rounding(self):
        case = self._make_case(risk_class="1", wage=250, fixed_allowance=0)
        case["payslip"].compute_sheet()
        amounts = {
            line.l10n_id_bpjs_ket_result_kind: line.total
            for line in case["payslip"].line_ids.filtered(
                "l10n_id_bpjs_ket_result_kind"
            )
        }
        self.assertEqual(
            amounts,
            {
                "jht_employee": -5,
                "jht_employer": 9,
                "jkk_employer": 1,
                "jkm_employer": 1,
                "jp_employee": -3,
                "jp_employer": 5,
            },
        )

    def test_non_calendar_payslip_and_non_idr_company_are_rejected(self):
        case = self._make_case()
        case["payslip"].write({"date_to": date(2026, 3, 30)})
        with self.assertRaisesRegex(UserError, "calendar-month"):
            case["payslip"].compute_sheet()

        usd = self.env.ref("base.USD")
        non_idr_case = self._make_case()
        non_idr_case["company"].currency_id = usd
        with self.assertRaisesRegex(UserError, "IDR company"):
            non_idr_case["payslip"].compute_sheet()

    def test_duplicate_active_monthly_contribution_is_rejected(self):
        case = self._make_case()
        case["payslip"].action_payslip_done()
        duplicate = (
            self.env["payroll.payslip"]
            .with_company(case["company"])
            .create(
                {
                    "employee_id": case["employee"].id,
                    "contract_id": case["version"].id,
                    "struct_id": case["payslip"].struct_id.id,
                    "date_from": date(2026, 3, 1),
                    "date_to": date(2026, 3, 31),
                }
            )
        )
        with self.assertRaisesRegex(
            UserError, "active BPJS Ketenagakerjaan contribution"
        ):
            duplicate.action_payslip_done()

    def test_missing_risk_class_participation_wage_review_and_parameters_are_rejected(
        self,
    ):
        missing_risk = self._make_case()
        self.env["l10n.id.bpjs.ket.risk.class"].search(
            [
                ("company_id", "=", missing_risk["company"].id),
            ]
        ).unlink()
        with self.assertRaisesRegex(UserError, "JKK risk class"):
            missing_risk["payslip"].compute_sheet()

        missing_participation = self._make_case()
        self.env["l10n.id.bpjs.ket.participation"].search(
            [
                ("employee_id", "=", missing_participation["employee"].id),
                ("program", "=", "jp"),
            ]
        ).unlink()
        with self.assertRaisesRegex(UserError, "Record one BPJS JP participation"):
            missing_participation["payslip"].compute_sheet()

        unreviewed_wage = self._make_case()
        unreviewed_wage["version"].l10n_id_bpjs_ket_wage_reviewed = False
        with self.assertRaisesRegex(
            UserError, "Review the employee's monthly basic wage"
        ):
            unreviewed_wage["payslip"].compute_sheet()

        missing_parameters = self._make_case(month_start=date(2025, 12, 1))
        with self.assertRaisesRegex(UserError, "statutory parameters"):
            missing_parameters["payslip"].compute_sheet()

    def test_concurrent_confirmation_keeps_one_active_monthly_contribution(self):
        registry = self.env.registry
        suffix = uuid4().hex[:8]
        with registry.cursor() as setup_cr:
            setup_env = api.Environment(setup_cr, SUPERUSER_ID, {})
            idr = setup_env.ref("base.IDR")
            calendar = setup_env.ref("base.main_company").resource_calendar_id
            company_name = f"BPJS Ketenagakerjaan Concurrent Company {suffix}"
            partner = (
                setup_env["res.partner"]
                .sudo()
                .create(
                    {
                        "name": company_name,
                        "is_company": True,
                    }
                )
            )
            # Direct SQL avoids changing company_ids on the test user and superuser.
            setup_cr.execute(
                """
                INSERT INTO res_company (
                    name, partner_id, currency_id, resource_calendar_id,
                    sequence, parent_path,
                    create_date, write_date, create_uid, write_uid, active
                )
                VALUES (%s, %s, %s, %s, 10, '', now(), now(), %s, %s, TRUE)
                RETURNING id
                """,
                (
                    company_name,
                    partner.id,
                    idr.id,
                    calendar.id,
                    SUPERUSER_ID,
                    SUPERUSER_ID,
                ),
            )
            company_id = setup_cr.fetchone()[0]
            setup_cr.execute(
                "UPDATE res_company SET parent_path = %s WHERE id = %s",
                (f"{company_id}/", company_id),
            )
            setup_env.transaction.invalidate_ormcache("stable")
            company = setup_env["res.company"].browse(company_id)
            company._init_company_defaults()
            employee = (
                setup_env["hr.employee"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Ketenagakerjaan Concurrent Employee {suffix}",
                        "company_id": company.id,
                    }
                )
            )
            version = employee.version_id
            version.write(
                {
                    "contract_date_start": date(2026, 3, 1),
                    "contract_date_end": date(2026, 3, 31),
                    "wage": 10_000_000,
                }
            )
            version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed = True
            version.l10n_id_bpjs_ket_wage_reviewed = True
            for program in ("jht", "jkk", "jkm", "jp", "jkp"):
                setup_env["l10n.id.bpjs.ket.participation"].with_company(
                    company
                ).create(
                    {
                        "employee_id": employee.id,
                        "company_id": company.id,
                        "program": program,
                        "status": "not_applicable"
                        if program == "jkp"
                        else "applicable",
                        "date_start": date(2026, 3, 1),
                        "date_end": date(2026, 3, 31),
                    }
                )
            setup_env["l10n.id.bpjs.ket.risk.class"].with_company(company).create(
                {
                    "company_id": company.id,
                    "risk_class": "2",
                    "date_start": date(2026, 3, 1),
                    "date_end": date(2026, 3, 31),
                }
            )
            structure = (
                setup_env["payroll.structure"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Ketenagakerjaan Concurrent Structure {suffix}",
                        "rule_ids": [
                            Command.set(
                                [
                                    setup_env.ref(
                                        f"l10n_id_payroll.salary_rule_{kind}"
                                    ).id
                                    for kind in (
                                        "jht_employee",
                                        "jht_employer",
                                        "jkk_employer",
                                        "jkm_employer",
                                        "jp_employee",
                                        "jp_employer",
                                    )
                                ]
                            )
                        ],
                    }
                )
            )
            payslips = (
                setup_env["payroll.payslip"]
                .with_company(company)
                .create(
                    [
                        {
                            "employee_id": employee.id,
                            "contract_id": version.id,
                            "struct_id": structure.id,
                            "date_from": date(2026, 3, 1),
                            "date_to": date(2026, 3, 31),
                        },
                        {
                            "employee_id": employee.id,
                            "contract_id": version.id,
                            "struct_id": structure.id,
                            "date_from": date(2026, 3, 1),
                            "date_to": date(2026, 3, 31),
                        },
                    ]
                )
            )
            fixture = {
                "payslip_ids": payslips.ids,
            }
            setup_cr.commit()

        cursors = [registry.cursor(), registry.cursor()]
        threads = []
        completions = Queue()
        try:
            envs = [api.Environment(cr, SUPERUSER_ID, {}) for cr in cursors]
            barrier = threading.Barrier(2)

            def confirm(env, payslip_id):
                try:
                    payslip = env["payroll.payslip"].browse(payslip_id)
                    _ = payslip.state
                    barrier.wait(timeout=30)
                    payslip.action_payslip_done()
                    completions.put((env.cr, "confirmed", None))
                except UserError as error:
                    completions.put((env.cr, "blocked", str(error)))
                except BaseException as error:  # noqa: BLE001 -- relay worker failures
                    completions.put((env.cr, "failed", error))

            threads = [
                threading.Thread(
                    target=confirm, args=(envs[index], fixture["payslip_ids"][index])
                )
                for index in range(2)
            ]
            results = []
            for thread in threads:
                thread.start()
            for _thread in threads:
                cursor, status, error = completions.get(timeout=60)
                results.append((status, error))
                if status == "confirmed":
                    cursor.commit()
                else:
                    cursor.rollback()
            for thread in threads:
                thread.join(timeout=30)
            self.assertFalse(any(thread.is_alive() for thread in threads))
            self.assertFalse(
                [error for status, error in results if status == "failed"], results
            )
            self.assertCountEqual(
                [status for status, _error in results],
                ["confirmed", "blocked"],
                results,
            )

            with registry.cursor() as check_cr:
                check_env = api.Environment(check_cr, SUPERUSER_ID, {})
                confirmed = (
                    check_env["payroll.payslip"]
                    .browse(fixture["payslip_ids"])
                    .filtered(lambda payslip: payslip.state == "done")
                )
                self.assertEqual(len(confirmed), 1)
        finally:
            for thread in threads:
                if thread.is_alive():
                    thread.join(timeout=30)
            for cursor in cursors:
                cursor.close()
            with registry.cursor() as cleanup_cr:
                cleanup_env = api.Environment(cleanup_cr, SUPERUSER_ID, {})
                cleanup_env["payroll.payslip"].browse(fixture["payslip_ids"]).write(
                    {"state": "cancel"}
                )
                cleanup_cr.commit()

    def test_2027_period_is_blocked_until_an_official_jp_ceiling_is_reviewed(self):
        parameter_model = self.env["l10n.id.bpjs.ket.parameter"]
        march_2026 = parameter_model._get_for_period(
            date(2026, 3, 1), date(2026, 3, 31)
        )
        self.assertEqual(march_2026.jp_wage_ceiling, 11_086_300)

        with self.assertRaisesRegex(UserError, "contribution month"):
            parameter_model._get_for_period(date(2027, 1, 1), date(2027, 1, 31))
