import threading
from datetime import date
from queue import Queue
from uuid import uuid4

from odoo import SUPERUSER_ID, Command, api
from odoo.exceptions import UserError

from odoo.addons.base.tests.common import BaseCommon


class TestSafeguardConcurrency(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_concurrent_confirmations_allow_only_one_active_contribution(self):
        registry = self.env.registry
        suffix = uuid4().hex[:8]
        with registry.cursor() as setup_cr:
            setup_env = api.Environment(setup_cr, SUPERUSER_ID, {})
            idr = setup_env.ref("base.IDR")
            company = setup_env.ref("base.main_company")
            original_currency_id = company.currency_id.id
            original_idr_active = idr.active
            # Avoid res.company.create(): its group update stales BaseCommon
            # snapshots. Reuse the main company and set its currency to IDR.
            company.write({"currency_id": idr.id})
            self.assertEqual(company.currency_id, idr)
            location = (
                setup_env["hr.work.location"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Concurrent Workplace {suffix}",
                        "company_id": company.id,
                    }
                )
            )
            employee = (
                setup_env["hr.employee"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Concurrent Employee {suffix}",
                        "company_id": company.id,
                    }
                )
            )
            version = employee.version_id
            version.write(
                {
                    "contract_date_start": date(2026, 12, 1),
                    "contract_date_end": date(2026, 12, 31),
                    "wage": 10_000_000,
                    "work_location_id": location.id,
                }
            )
            version.l10n_id_bpjs_kes_wage_reviewed = True
            setup_env["l10n.id.bpjs.kes.participation"].with_company(company).create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "status": "applicable",
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2026, 12, 31),
                }
            )
            setup_env["l10n.id.payroll.minimum.wage"].with_company(company).create(
                {
                    "company_id": company.id,
                    "work_location_id": location.id,
                    "reference_type": "ump",
                    "amount": 5_000_000,
                    "date_start": date(2026, 12, 1),
                    "date_end": date(2026, 12, 31),
                }
            )
            floor_policy_model = setup_env[
                "l10n.id.bpjs.kes.floor.policy"
            ].with_company(company)
            floor_policy = floor_policy_model.search(
                [
                    ("company_id", "=", company.id),
                    ("date_start", "=", date(2026, 12, 1)),
                    ("date_end", "=", date(2026, 12, 31)),
                ],
                limit=1,
            )
            if not floor_policy:
                floor_policy_model.create(
                    {
                        "company_id": company.id,
                        "floor_type": "regional",
                        "date_start": date(2026, 12, 1),
                        "date_end": date(2026, 12, 31),
                    }
                )
            structure = (
                setup_env["payroll.structure"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Concurrent Structure {suffix}",
                        "rule_ids": [
                            Command.set(
                                [
                                    setup_env.ref(
                                        "l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"
                                    ).id,
                                    setup_env.ref(
                                        "l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"
                                    ).id,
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
                            "date_from": date(2026, 12, 1),
                            "date_to": date(2026, 12, 31),
                        },
                        {
                            "employee_id": employee.id,
                            "contract_id": version.id,
                            "struct_id": structure.id,
                            "date_from": date(2026, 12, 1),
                            "date_to": date(2026, 12, 31),
                        },
                    ]
                )
            )
            fixture_ids = {
                "company": company.id,
                "employee": employee.id,
                "location": location.id,
                "structure": structure.id,
                "payslips": payslips.ids,
                "original_currency_id": original_currency_id,
                "original_idr_active": original_idr_active,
                "idr_id": idr.id,
            }
            setup_cr.commit()

        worker_cursors = []
        threads = []
        try:
            worker_cursors.append(registry.cursor())
            worker_cursors.append(registry.cursor())
            worker_envs = [
                api.Environment(cr, SUPERUSER_ID, {}) for cr in worker_cursors
            ]
            barrier = threading.Barrier(2)
            completions = Queue()

            def confirm(env, payslip_id):
                diagnostic = None
                try:
                    payslip = env["payroll.payslip"].browse(payslip_id)
                    _ = payslip.state
                    company = payslip.company_id
                    company.invalidate_recordset(["currency_id"])
                    diagnostic = (
                        company.id,
                        company.currency_id.id,
                        env.ref("base.IDR").id,
                    )
                    barrier.wait(timeout=30)
                    payslip.action_payslip_done()
                    completions.put((env.cr, "confirmed", None, diagnostic))
                except UserError as error:
                    completions.put((env.cr, "blocked", str(error), diagnostic))
                except BaseException as error:  # noqa: BLE001 -- relay worker failures
                    completions.put((env.cr, "failed", error, diagnostic))

            threads = [
                threading.Thread(
                    target=confirm,
                    args=(worker_envs[index], fixture_ids["payslips"][index]),
                )
                for index in range(2)
            ]
            worker_results = []
            for thread in threads:
                thread.start()
            for _thread in threads:
                cursor, status, error, diagnostic = completions.get(timeout=60)
                worker_results.append((status, error, diagnostic))
                if status == "confirmed":
                    cursor.commit()
                else:
                    cursor.rollback()
            for thread in threads:
                thread.join(timeout=30)
            self.assertFalse(
                any(thread.is_alive() for thread in threads),
                "Concurrent payslip confirmation did not finish.",
            )
            self.assertFalse(
                [
                    error
                    for status, error, _diagnostic in worker_results
                    if status == "failed"
                ],
                worker_results,
            )
            self.assertCountEqual(
                [status for status, _error, _diagnostic in worker_results],
                ["confirmed", "blocked"],
                worker_results,
            )
            idr_id = self.env.ref("base.IDR").id
            self.assertCountEqual(
                [diagnostic for _status, _error, diagnostic in worker_results],
                [(fixture_ids["company"], idr_id, idr_id)] * 2,
            )

            with registry.cursor() as check_cr:
                check_env = api.Environment(check_cr, SUPERUSER_ID, {})
                confirmed = (
                    check_env["payroll.payslip"]
                    .browse(fixture_ids["payslips"])
                    .filtered(lambda payslip: payslip.state == "done")
                )
                self.assertEqual(len(confirmed), 1)
        finally:
            for thread in threads:
                if thread.is_alive():
                    thread.join(timeout=30)
            for cursor in worker_cursors:
                cursor.close()
            try:
                with registry.cursor() as cleanup_cr:
                    cleanup_env = api.Environment(cleanup_cr, SUPERUSER_ID, {})
                    cleanup_env["payroll.payslip"].browse(
                        fixture_ids["payslips"]
                    ).write({"state": "cancel"})
                    cleanup_cr.commit()
            finally:
                with registry.cursor() as restore_cr:
                    restore_env = api.Environment(restore_cr, SUPERUSER_ID, {})
                    restore_env["res.company"].browse(fixture_ids["company"]).write(
                        {
                            "currency_id": fixture_ids["original_currency_id"],
                        }
                    )
                    restore_env["res.currency"].browse(fixture_ids["idr_id"]).write(
                        {
                            "active": fixture_ids["original_idr_active"],
                        }
                    )
                    restore_cr.commit()
