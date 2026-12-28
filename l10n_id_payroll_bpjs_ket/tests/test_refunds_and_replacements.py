import threading
from contextlib import suppress
from datetime import date
from queue import Queue
from uuid import uuid4

from odoo import SUPERUSER_ID, Command, api
from odoo.exceptions import AccessError, UserError
from odoo.tests.common import new_test_user

from .test_standard_contribution import TestStandardContribution


class TestRefundsAndReplacements(TestStandardContribution):
    def _add_adjustment_rules(self, payslip, kinds):
        rules = [
            self.env.ref(f"l10n_id_payroll_bpjs_ket.salary_rule_{kind}")
            for kind in kinds
        ]
        payslip.struct_id.write({"rule_ids": [Command.link(rule.id) for rule in rules]})
        return rules

    def _create_replacement(self, case):
        return (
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

    def test_refund_copies_finalized_results_and_adjustments_without_recalculation(
        self,
    ):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        self._add_adjustment_rules(
            payslip,
            [
                "jht_employee_adjustment",
                "jkk_employer_adjustment",
            ],
        )
        original_adjustments = (
            self.env["l10n.id.bpjs.ket.contribution.adjustment"]
            .with_company(case["company"])
            .create(
                [
                    {
                        "payslip_id": payslip.id,
                        "program": "jht",
                        "share": "employee",
                        "amount": 12_000,
                        "contribution_month": date(2026, 2, 1),
                        "reason": "Correct the prior employee JHT amount.",
                    },
                    {
                        "payslip_id": payslip.id,
                        "program": "jkk",
                        "share": "employer",
                        "amount": -4_000,
                        "contribution_month": date(2026, 2, 1),
                        "reason": "Credit the prior JKK overcharge.",
                    },
                ]
            )
        )
        payslip.action_payslip_done()
        original_lines = {
            line.l10n_id_bpjs_ket_result_kind: (
                line.total,
                line.l10n_id_bpjs_ket_program,
                line.l10n_id_bpjs_ket_share,
                line.l10n_id_bpjs_ket_company_id,
                line.l10n_id_bpjs_ket_contribution_month,
            )
            for line in payslip.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
        }
        original_snapshot = payslip.l10n_id_bpjs_ket_snapshot_ids
        self.assertEqual(len(original_snapshot), 1)

        parameter = self.env["l10n.id.bpjs.ket.parameter"].search(
            [
                ("date_start", "<=", payslip.date_from),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", payslip.date_to),
            ],
            limit=1,
        )
        parameter.write(
            {
                "jkk_standard_rate_class_2": 1.74,
                "c"
                "h"
                "a"
                "n"
                "g"
                "e"
                "_"
                "r"
                "e"
                "a"
                "s"
                "o"
                "n": "Statutory rate changed after the original payroll was finalized.",
            }
        )
        standard_rules = payslip._get_salary_rules().filtered(
            lambda rule: (
                rule.l10n_id_bpjs_ket_result_kind
                and not rule.l10n_id_bpjs_ket_result_kind.endswith("_adjustment")
            )
        )
        payslip.struct_id.write(
            {
                "rule_ids": [Command.unlink(rule.id) for rule in standard_rules],
            }
        )

        payslip.refund_sheet()
        refund = payslip.refunded_id
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.state, "done")
        self.assertEqual(refund.l10n_id_bpjs_ket_refund_original_id, payslip)
        refund_lines = {
            line.l10n_id_bpjs_ket_result_kind: line
            for line in refund.line_ids.filtered("l10n_id_bpjs_ket_result_kind")
        }
        self.assertEqual(
            {
                kind: (
                    line.total,
                    line.l10n_id_bpjs_ket_program,
                    line.l10n_id_bpjs_ket_share,
                    line.l10n_id_bpjs_ket_company_id,
                    line.l10n_id_bpjs_ket_contribution_month,
                )
                for kind, line in refund_lines.items()
            },
            original_lines,
        )
        self.assertFalse(refund.l10n_id_bpjs_ket_snapshot_ids)

        reversals = refund.l10n_id_bpjs_ket_contribution_adjustment_ids
        self.assertEqual(len(reversals), len(original_adjustments))
        self.assertCountEqual(
            reversals.mapped("reversal_of_id").ids, original_adjustments.ids
        )
        self.assertTrue(
            all(adjustment.payslip_id == refund for adjustment in reversals)
        )
        self.assertTrue(
            all(
                adjustment.employee_id == case["employee"]
                and adjustment.company_id == case["company"]
                for adjustment in reversals
            )
        )
        self.assertEqual(
            sorted(
                (
                    item.program,
                    item.share,
                    item.amount,
                    item.contribution_month,
                    item.reason,
                )
                for item in reversals
            ),
            sorted(
                (
                    item.program,
                    item.share,
                    item.amount,
                    item.contribution_month,
                    item.reason,
                )
                for item in original_adjustments
            ),
        )
        for line in refund_lines.values():
            if line.l10n_id_bpjs_ket_result_kind.endswith("_adjustment"):
                self.assertTrue(line.l10n_id_bpjs_ket_adjustment_ids)
                self.assertTrue(
                    all(
                        item.reversal_of_id
                        for item in line.l10n_id_bpjs_ket_adjustment_ids
                    )
                )

        with (
            self.assertRaisesRegex(UserError, "cannot be recalculated"),
            self.cr.savepoint(),
        ):
            refund.compute_sheet()
        with self.assertRaisesRegex(UserError, "only once"), self.cr.savepoint():
            payslip.refund_sheet()

    def test_replacement_activates_after_refund_and_unsafe_refund_undo_is_blocked(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        payslip.action_payslip_done()
        payslip.refund_sheet()
        refund = payslip.refunded_id
        replacement = self._create_replacement(case)
        replacement.action_payslip_done()

        claims = (
            self.env["l10n.id.bpjs.ket.active.contribution"]
            .sudo()
            .search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("contribution_month", "=", date(2026, 3, 1)),
                ]
            )
        )
        self.assertEqual(claims.mapped("payslip_id"), replacement)
        with (
            self.assertRaisesRegex(UserError, "replacement contribution is active"),
            self.cr.savepoint(),
        ):
            refund.action_payslip_cancel()
        self.assertEqual(refund.state, "done")

        replacement.action_payslip_cancel()
        refund.action_payslip_cancel()
        claims = (
            self.env["l10n.id.bpjs.ket.active.contribution"]
            .sudo()
            .search(
                [
                    ("employee_id", "=", case["employee"].id),
                    ("company_id", "=", case["company"].id),
                    ("contribution_month", "=", date(2026, 3, 1)),
                ]
            )
        )
        self.assertEqual(claims.mapped("payslip_id"), payslip)

    def test_canceled_original_can_be_replaced_but_not_reactivated_beside_replacement(
        self,
    ):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        payslip.action_payslip_done()
        payslip.action_payslip_cancel()
        replacement = self._create_replacement(case)
        replacement.action_payslip_done()

        with self.assertRaisesRegex(UserError, "cannot be reactivated"):
            payslip.action_payslip_done()
        with self.assertRaisesRegex(UserError, "cannot be reopened"):
            payslip.action_payslip_draft()

    def test_refund_claim_and_refund_context_are_protected(self):
        case = self._make_case(fixed_allowance=0)
        payslip = case["payslip"]
        payslip.action_payslip_done()
        payslip.refund_sheet()
        refund = payslip.refunded_id
        payroll_user = new_test_user(
            self.env,
            login=f"bpjs_ket_refund_access_{uuid4().hex}",
            groups="payroll.group_payroll_manager",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        self.env.invalidate_all()

        refund_claims = self.env["l10n.id.bpjs.ket.refund.claim"].with_user(
            payroll_user
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            refund_claims.with_context(allowed_company_ids=[case["company"].id]).search(
                []
            )
        with (
            self.assertRaisesRegex(UserError, "managed by the payslip refund workflow"),
            self.cr.savepoint(),
        ):
            refund.with_user(payroll_user).with_context(
                allowed_company_ids=[case["company"].id]
            ).write({"l10n_id_bpjs_ket_refund_original_id": False})

    def test_concurrent_refund_and_replacement_keep_one_active_contribution(self):  # noqa: C901
        registry = self.env.registry
        suffix = uuid4().hex[:8]
        with registry.cursor() as setup_cr:
            setup_env = api.Environment(setup_cr, SUPERUSER_ID, {})
            idr = setup_env.ref("base.IDR")
            calendar = setup_env.ref("base.main_company").resource_calendar_id
            company_name = f"BPJS Ketenagakerjaan Refund Race Company {suffix}"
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
            # Odoo's res.company.create writes company_ids on the current user and
            # superuser.
            # Provisioning a separate company avoids those test-held user rows and
            # leaves
            # base.main_company.currency_id untouched.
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
            refund_user = new_test_user(
                setup_env,
                login=f"bpjs_ket_race_refund_{suffix}",
                groups="payroll.group_payroll_manager",
                company_id=company.id,
                company_ids=[Command.set([company.id])],
            )
            replacement_user = new_test_user(
                setup_env,
                login=f"bpjs_ket_race_replacement_{suffix}",
                groups="payroll.group_payroll_manager",
                company_id=company.id,
                company_ids=[Command.set([company.id])],
            )
            worker_user_ids = [refund_user.id, replacement_user.id]
            employee = (
                setup_env["hr.employee"]
                .with_company(company)
                .create(
                    {
                        "name": f"BPJS Ketenagakerjaan Refund Race Employee {suffix}",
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
                    "l10n_id_bpjs_ket_no_fixed_allowances_confirmed": True,
                }
            )
            version.l10n_id_bpjs_ket_wage_reviewed = True
            Participation = setup_env["l10n.id.bpjs.ket.participation"].with_company(
                company
            )
            for program in ("jht", "jkk", "jkm", "jp", "jkp"):
                Participation.create(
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
                        "name": f"BPJS Ketenagakerjaan Refund Race Structure {suffix}",
                        "rule_ids": [
                            Command.set(
                                [
                                    setup_env.ref(
                                        f"l10n_id_payroll_bpjs_ket.salary_rule_{kind}"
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
            slips = (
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
            original, replacement = slips
            original.with_user(refund_user).with_context(
                allowed_company_ids=[company.id]
            ).action_payslip_done()
            setup_cr.commit()

        def refund_original(payslip):
            payslip.refund_sheet()

        def confirm_replacement(payslip):
            payslip.action_payslip_done()

        completions = Queue()
        worker_cursors = []
        barrier = threading.Barrier(2)
        threads = []
        try:
            worker_specs = [
                (original.id, refund_original, "refund", worker_user_ids[0]),
                (
                    replacement.id,
                    confirm_replacement,
                    "replacement",
                    worker_user_ids[1],
                ),
            ]
            worker_contexts = []
            for payslip_id, action, success_status, user_id in worker_specs:
                cr = registry.cursor()
                worker_cursors.append(cr)
                env = api.Environment(
                    cr,
                    user_id,
                    {"allowed_company_ids": [company.id]},
                )
                payslip = env["payroll.payslip"].browse(payslip_id)
                _ = payslip.state
                worker_contexts.append((env, payslip, action, success_status))
                registry = env.registry

            def run_concurrent_action(env, payslip, action, success_status):
                try:
                    barrier.wait(timeout=30)
                    action(payslip)
                    completions.put((success_status, None))
                except UserError as error:
                    completions.put((success_status, ("blocked", str(error))))
                except BaseException as error:  # noqa: BLE001 -- relay worker failures
                    completions.put((success_status, ("failed", error)))

            threads = [
                threading.Thread(
                    target=run_concurrent_action,
                    args=worker_contexts[0],
                ),
                threading.Thread(
                    target=run_concurrent_action,
                    args=worker_contexts[1],
                ),
            ]
            for thread in threads:
                thread.start()
            outcomes = []
            cursor_by_status = {
                "refund": worker_cursors[0],
                "replacement": worker_cursors[1],
            }
            thread_by_status = {
                "refund": threads[0],
                "replacement": threads[1],
            }
            for _thread in threads:
                status, result = completions.get(timeout=60)
                thread_by_status[status].join(timeout=30)
                cr = cursor_by_status[status]
                if result is None:
                    try:
                        cr.commit()
                        outcomes.append((status, None))
                    except BaseException as error:  # noqa: BLE001 -- relay commit failure
                        cr.rollback()
                        outcomes.append(("failed", error))
                else:
                    cr.rollback()
                    outcomes.append(result)
            for thread in threads:
                thread.join(timeout=30)
            self.assertFalse(any(thread.is_alive() for thread in threads))
            self.assertFalse(
                [error for status, error in outcomes if status == "failed"], outcomes
            )
            self.assertTrue(
                any(status in ("refund", "replacement") for status, _error in outcomes),
                outcomes,
            )

            with registry.cursor() as check_cr:
                check_env = api.Environment(
                    check_cr,
                    refund_user.id,
                    {"allowed_company_ids": [company.id]},
                )
                original_slip = check_env["payroll.payslip"].browse(original.id)
                replacement_slip = check_env["payroll.payslip"].browse(replacement.id)
                claims = (
                    check_env["l10n.id.bpjs.ket.active.contribution"]
                    .sudo()
                    .search(
                        [
                            ("employee_id", "=", employee.id),
                            ("company_id", "=", company.id),
                            ("contribution_month", "=", date(2026, 3, 1)),
                        ]
                    )
                )
                refund_claims = (
                    check_env["l10n.id.bpjs.ket.refund.claim"]
                    .sudo()
                    .search(
                        [
                            ("original_payslip_id", "=", original.id),
                        ]
                    )
                )
                self.assertLessEqual(len(claims), 1)
                self.assertLessEqual(len(refund_claims), 1)
                if claims:
                    self.assertIn(claims.payslip_id, original_slip | replacement_slip)
                    self.assertEqual(claims.payslip_id.state, "done")
                if refund_claims:
                    self.assertEqual(refund_claims.refund_payslip_id.state, "done")
        finally:
            if any(thread.is_alive() for thread in threads):
                for cr in worker_cursors:
                    with suppress(Exception):
                        cr.connection.cancel()
            for thread in threads:
                if thread.is_alive():
                    thread.join(timeout=30)
            for cr in worker_cursors:
                with suppress(Exception):
                    cr.close()
