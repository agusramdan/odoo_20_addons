from datetime import date

from odoo import Command
from odoo.exceptions import UserError
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsAccountingBridge(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "account.group_account_manager",
    )

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.idr = cls.env.ref("base.IDR")
        cls.idr.active = True
        cls.company = cls.env["res.company"].create(
            {
                "name": "BPJS Accounting Bridge Company",
                "currency_id": cls.idr.id,
            }
        )
        cls.location = (
            cls.env["hr.work.location"]
            .with_company(cls.company)
            .create(
                {
                    "name": "BPJS Accounting Bridge Workplace",
                    "company_id": cls.company.id,
                }
            )
        )
        cls.employee = (
            cls.env["hr.employee"]
            .with_company(cls.company)
            .create(
                {
                    "name": "BPJS Accounting Bridge Employee",
                    "company_id": cls.company.id,
                }
            )
        )
        cls.version = cls.employee.version_id
        cls.version.write(
            {
                "contract_date_start": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 31),
                "wage": 10_000_000,
                "work_location_id": cls.location.id,
            }
        )
        cls.version.l10n_id_bpjs_kes_wage_reviewed = True
        cls.env["l10n.id.bpjs.kes.participation"].with_company(cls.company).create(
            {
                "employee_id": cls.employee.id,
                "company_id": cls.company.id,
                "status": "applicable",
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        cls.env["l10n.id.payroll.minimum.wage"].with_company(cls.company).create(
            {
                "company_id": cls.company.id,
                "work_location_id": cls.location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        cls.env["l10n.id.bpjs.kes.floor.policy"].with_company(cls.company).create(
            {
                "company_id": cls.company.id,
                "floor_type": "regional",
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        cls.structure = (
            cls.env["payroll.structure"]
            .with_company(cls.company)
            .create(
                {
                    "name": "BPJS Accounting Bridge Structure",
                    "rule_ids": [
                        Command.set(
                            [
                                cls.env.ref(
                                    "l10n_id_payroll.salary_rule_standard_employee"
                                ).id,
                                cls.env.ref(
                                    "l10n_id_payroll.salary_rule_standard_employer"
                                ).id,
                            ]
                        )
                    ],
                }
            )
        )
        cls.journal = (
            cls.env["account.journal"]
            .with_company(cls.company)
            .create(
                {
                    "name": "BPJS Accounting Bridge Journal",
                    "code": "BPA",
                    "type": "general",
                    "company_id": cls.company.id,
                }
            )
        )

    def _allow_company(self, company):
        self.env.user.sudo().write({"company_ids": [Command.link(company.id)]})

    def _new_payslip(self):
        self._allow_company(self.company)
        return (
            self.env["payroll.payslip"]
            .with_context(allowed_company_ids=[self.company.id])
            .with_company(self.company)
            .create(
                {
                    "employee_id": self.employee.id,
                    "contract_id": self.version.id,
                    "struct_id": self.structure.id,
                    "journal_id": self.journal.id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )

    def _create_account(self, sequence, account_type, company=None):
        company = company or self.company
        self._allow_company(company)
        owner_id = self.employee.id if company == self.company else company.id
        return (
            self.env["account.account"]
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
            .create(
                {
                    "name": f"BPJS Accounting Bridge {sequence}",
                    "code": f"B{owner_id:06d}{sequence}",
                    "account_type": account_type,
                    "company_ids": [Command.set([company.id])],
                }
            )
        )

    def _configure_rule_accounts(self, rule, sequence, company=None):
        company = company or self.company
        debit_account = self._create_account(f"D{sequence}", "expense", company)
        credit_account = self._create_account(
            f"C{sequence}", "liability_current", company
        )
        mapping = (
            self.env["l10n.id.bpjs.kes.account.mapping"]
            .with_company(company)
            .create(
                {
                    "company_id": company.id,
                    "salary_rule_id": rule.id,
                    "debit_account_id": debit_account.id,
                    "credit_account_id": credit_account.id,
                }
            )
        )
        return mapping

    def _new_company_payslip(self, name):
        company = self.env["res.company"].create(
            {
                "name": name,
                "currency_id": self.idr.id,
            }
        )
        self._allow_company(company)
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
                "contract_date_start": date(2026, 12, 1),
                "contract_date_end": date(2026, 12, 31),
                "wage": 10_000_000,
                "work_location_id": location.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.bpjs.kes.participation"].with_company(company).create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "status": "applicable",
                "date_start": date(2026, 12, 1),
                "date_end": date(2026, 12, 31),
            }
        )
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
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
        rules = self.env["payroll.salary.rule"].search(
            [
                (
                    "l10n_id_bpjs_kes_result_kind",
                    "in",
                    ["standard_employee", "standard_employer"],
                ),
            ]
        )
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Structure",
                    "rule_ids": [Command.set(rules.ids)],
                }
            )
        )
        journal = (
            self.env["account.journal"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Journal",
                    "code": f"B{company.id:02d}",
                    "type": "general",
                    "company_id": company.id,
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
                    "journal_id": journal.id,
                    "date_from": date(2026, 12, 1),
                    "date_to": date(2026, 12, 31),
                }
            )
        )
        return company, payslip

    def _add_other_accounted_payroll_rules(self):
        expense_account = self._create_account("E", "expense")
        net_pay_account = self._create_account("N", "liability_current")
        adjustment_account = self._create_account("A", "liability_current")
        self.journal.with_context(allowed_company_ids=[self.company.id]).with_company(
            self.company
        ).default_account_id = adjustment_account
        gross_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(self.company)
            .create(
                {
                    "name": "BPJS Bridge Test Gross",
                    "code": f"BPJS_BRIDGE_GROSS_{self.employee.id}",
                }
            )
        )
        net_category = (
            self.env["payroll.salary.rule.category"]
            .with_company(self.company)
            .create(
                {
                    "name": "BPJS Bridge Test Net",
                    "code": f"BPJS_BRIDGE_NET_{self.employee.id}",
                }
            )
        )
        gross_rule = (
            self.env["payroll.salary.rule"]
            .with_company(self.company)
            .create(
                {
                    "name": "BPJS Bridge Test Gross Pay",
                    "code": f"BPJS_BRIDGE_GROSS_RULE_{self.employee.id}",
                    "category_id": gross_category.id,
                    "sequence": 1,
                    "condition_select": "none",
                    "amount_select": "fix",
                    "amount_fix": 10_000_000,
                    "account_debit": expense_account.id,
                }
            )
        )
        net_rule = (
            self.env["payroll.salary.rule"]
            .with_company(self.company)
            .create(
                {
                    "name": "BPJS Bridge Test Net Pay",
                    "code": f"BPJS_BRIDGE_NET_RULE_{self.employee.id}",
                    "category_id": net_category.id,
                    "sequence": 250,
                    "condition_select": "none",
                    "amount_select": "code",
                    "amount_python_compute": (
                        f"result = categories.{gross_category.code} "
                        "+ categories.BPJS_EMPLOYEE"
                    ),
                    "account_credit": net_pay_account.id,
                }
            )
        )
        self.structure.write(
            {"rule_ids": [Command.link(gross_rule.id), Command.link(net_rule.id)]}
        )
        return expense_account, net_pay_account

    def test_unset_company_mode_blocks_bpjs_confirmation(self):
        payslip = self._new_payslip()

        with self.assertRaisesRegex(
            UserError, "Select whether BPJS Kesehatan accounting is posted"
        ):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")

    def test_enabled_mode_requires_an_account_pair_for_each_result_rule(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        payslip = self._new_payslip()

        with self.assertRaisesRegex(
            UserError, "Configure both debit and credit accounts"
        ):
            payslip.action_payslip_done()

        self.assertEqual(payslip.state, "draft")

    def test_enabled_mode_posts_company_mapped_bpjs_lines(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        employee_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_standard_employee"
        )
        employer_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_standard_employer"
        )
        employee_mapping = self._configure_rule_accounts(employee_rule, "01")
        employer_mapping = self._configure_rule_accounts(employer_rule, "02")
        payslip = self._new_payslip()

        payslip.action_payslip_done()

        bpjs_move = payslip.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        self.assertEqual(len(bpjs_move), 1)
        self.assertEqual(bpjs_move.state, "posted")
        self.assertEqual(bpjs_move.l10n_id_bpjs_kes_payslip_id, payslip)
        self.assertEqual(
            {
                (line.account_id.id, line.debit, line.credit)
                for line in bpjs_move.line_ids
            },
            {
                (employee_mapping.debit_account_id.id, 0, 100_000),
                (employee_mapping.credit_account_id.id, 100_000, 0),
                (employer_mapping.debit_account_id.id, 400_000, 0),
                (employer_mapping.credit_account_id.id, 0, 400_000),
            },
        )

    def test_disabled_mode_keeps_other_payroll_accounting_without_bpjs_lines(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "disabled"
        employee_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_standard_employee"
        )
        employer_rule = self.env.ref(
            "l10n_id_payroll.salary_rule_standard_employer"
        )
        mappings = self._configure_rule_accounts(employee_rule, "01")
        mappings |= self._configure_rule_accounts(employer_rule, "02")
        expense_account, net_pay_account = self._add_other_accounted_payroll_rules()
        payslip = self._new_payslip()

        payslip.action_payslip_done()

        self.assertEqual(payslip.move_id.state, "posted")
        self.assertEqual(
            payslip.l10n_id_bpjs_kes_account_move_ids.filtered(
                "l10n_id_bpjs_kes_is_specific_move"
            ),
            self.env["account.move"],
        )
        self.assertIn(expense_account, payslip.move_id.line_ids.account_id)
        self.assertIn(net_pay_account, payslip.move_id.line_ids.account_id)
        bpjs_accounts = mappings.mapped("debit_account_id") | mappings.mapped(
            "credit_account_id"
        )
        self.assertFalse(payslip.move_id.line_ids.account_id & bpjs_accounts)
        net_line = payslip.line_ids.filtered(
            lambda line: line.salary_rule_id.code.startswith("BPJS_BRIDGE_NET_RULE")
        )
        self.assertEqual(net_line.total, 9_900_000)

    def test_enabled_mode_keeps_regular_and_bpjs_accounting_entries(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        employee_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        employer_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        expense_account, net_pay_account = self._add_other_accounted_payroll_rules()
        payslip = self._new_payslip()

        payslip.action_payslip_done()

        bpjs_move = payslip.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        self.assertEqual(payslip.move_id.state, "posted")
        self.assertEqual(len(bpjs_move), 1)
        self.assertEqual(bpjs_move.state, "posted")
        self.assertIn(expense_account, payslip.move_id.line_ids.account_id)
        self.assertIn(net_pay_account, payslip.move_id.line_ids.account_id)
        self.assertEqual(
            set(bpjs_move.line_ids.account_id.ids),
            {
                employee_mapping.debit_account_id.id,
                employee_mapping.credit_account_id.id,
                employer_mapping.debit_account_id.id,
                employer_mapping.credit_account_id.id,
            },
        )

    def test_refund_reverses_original_accounts_after_mapping_and_mode_change(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        employee_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        employer_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        original = self._new_payslip()
        original.action_payslip_done()
        original_move = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )

        employee_mapping.write(
            {
                "debit_account_id": self._create_account("D03", "expense").id,
                "credit_account_id": self._create_account(
                    "C03", "liability_current"
                ).id,
            }
        )
        employer_mapping.write(
            {
                "debit_account_id": self._create_account("D04", "expense").id,
                "credit_account_id": self._create_account(
                    "C04", "liability_current"
                ).id,
            }
        )
        self.company.l10n_id_bpjs_kes_accounting_mode = "disabled"

        original.refund_sheet()
        refund = original.refunded_id
        reversal = refund.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: move.l10n_id_bpjs_kes_reversal_of_id == original_move
        )

        self.assertEqual(refund.state, "done")
        self.assertEqual(len(reversal), 1)
        self.assertEqual(reversal.state, "posted")
        self.assertEqual(reversal.reversed_entry_id, original_move)
        self.assertTrue(reversal.l10n_id_bpjs_kes_is_specific_move)
        self.assertEqual(
            {
                (line.account_id.id, line.debit, line.credit)
                for line in reversal.line_ids
            },
            {
                (line.account_id.id, line.credit, line.debit)
                for line in original_move.line_ids
            },
        )

    def test_cancel_refund_reverses_the_bpjs_refund_move(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        original = self._new_payslip()
        original.action_payslip_done()
        original_move = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: (
                move.l10n_id_bpjs_kes_is_specific_move
                and not move.l10n_id_bpjs_kes_reversal_of_id
            )
        )
        self.assertEqual(len(original_move), 1)

        original.refund_sheet()
        refund = original.refunded_id
        refund_moves = refund.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: (
                move.l10n_id_bpjs_kes_is_specific_move
                and move.l10n_id_bpjs_kes_reversal_of_id
            )
        )
        self.assertEqual(len(refund_moves), len(original_move))
        self.assertTrue(all(move.state == "posted" for move in refund_moves))

        refund.action_payslip_cancel()

        undo_moves = refund.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: (
                move.l10n_id_bpjs_kes_is_specific_move
                and move.l10n_id_bpjs_kes_reversal_of_id in refund_moves
            )
        )
        self.assertEqual(len(undo_moves), len(refund_moves))
        self.assertTrue(all(move.state == "posted" for move in undo_moves))
        self.assertTrue(
            all(
                refund._l10n_id_bpjs_kes_move_is_fully_reversed(move)
                for move in refund_moves
            )
        )
        self.assertFalse(
            any(
                original._l10n_id_bpjs_kes_move_is_fully_reversed(move)
                for move in original_move
            )
        )

    def test_refund_of_unposted_contribution_does_not_create_bpjs_reversal(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "disabled"
        original = self._new_payslip()
        original.action_payslip_done()
        self.assertFalse(
            original.l10n_id_bpjs_kes_account_move_ids.filtered(
                "l10n_id_bpjs_kes_is_specific_move"
            )
        )

        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        original.refund_sheet()

        self.assertFalse(
            original.refunded_id.l10n_id_bpjs_kes_account_move_ids.filtered(
                "l10n_id_bpjs_kes_is_specific_move"
            )
        )

    def test_recalculation_and_replacement_wait_for_posted_reversal(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        original = self._new_payslip()
        original.action_payslip_done()
        original_move = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )

        with self.assertRaisesRegex(UserError, "fully reverse and post"):
            original.compute_sheet()
        self.assertEqual(original.state, "done")

        original.action_payslip_cancel()
        reversal = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: move.l10n_id_bpjs_kes_reversal_of_id == original_move
        )
        self.assertEqual(len(reversal), 1)
        self.assertEqual(reversal.state, "posted")

        original.action_payslip_draft()
        original.compute_sheet()
        original.action_payslip_done()
        recalculated_moves = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        self.assertEqual(original.state, "done")
        self.assertEqual(len(recalculated_moves), 3)
        self.assertEqual(
            len(
                recalculated_moves.filtered(
                    lambda move: not move.l10n_id_bpjs_kes_reversal_of_id
                )
            ),
            2,
        )
        self.assertTrue(all(move.state == "posted" for move in recalculated_moves))

        original.action_payslip_cancel()
        history_reversals = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: (
                move.l10n_id_bpjs_kes_is_specific_move and move.reversed_entry_id
            )
        )
        self.assertEqual(len(history_reversals), 2)
        self.assertFalse(
            history_reversals.filtered(
                lambda move: move.reversed_entry_id.reversed_entry_id
            )
        )
        replacement = self._new_payslip()
        replacement.action_payslip_done()
        self.assertEqual(replacement.state, "done")

    def test_hash_restricted_journal_posts_reversal_before_replacement(self):
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        self._add_other_accounted_payroll_rules()
        self.journal.restrict_mode_hash_table = True
        self.assertTrue(self.journal.restrict_mode_hash_table)
        original = self._new_payslip()
        original.action_payslip_done()
        payroll_move = original.move_id
        bpjs_move = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        self.assertEqual(payroll_move.state, "posted")
        self.assertEqual(bpjs_move.state, "posted")

        original.action_payslip_cancel()

        payroll_reversal = self.env["account.move"].search(
            [
                ("reversed_entry_id", "=", payroll_move.id),
                ("state", "=", "posted"),
            ]
        )
        bpjs_reversal = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            lambda move: move.l10n_id_bpjs_kes_reversal_of_id == bpjs_move
        )
        self.assertFalse(original.move_id)
        self.assertEqual(len(payroll_reversal), 1)
        self.assertEqual(len(bpjs_reversal), 1)
        self.assertEqual(payroll_reversal.state, "posted")
        self.assertEqual(bpjs_reversal.state, "posted")

        replacement = self._new_payslip()
        replacement.action_payslip_done()
        self.assertEqual(replacement.state, "done")

    def test_draft_reversal_does_not_allow_cancellation_or_replacement(self):
        self._allow_company(self.company)
        self.env["ir.config_parameter"].sudo().set_bool(
            "payroll.allow_cancel_payslips", True
        )
        journal = self.journal.with_context(
            allowed_company_ids=[self.company.id]
        ).with_company(self.company)
        journal.restrict_mode_hash_table = True
        self.assertTrue(journal.restrict_mode_hash_table)
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        original = self._new_payslip()
        original.action_payslip_done()
        bpjs_move = original.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        reversal_wizard = (
            self.env["account.move.reversal"]
            .with_context(
                active_model="account.move",
                active_ids=bpjs_move.ids,
            )
            .create(
                {
                    "move_ids": [Command.set(bpjs_move.ids)],
                    "date": date(2027, 1, 1),
                    "journal_id": journal.id,
                }
            )
        )
        reversal_wizard.refund_moves()
        draft_reversal = reversal_wizard.new_move_ids
        self.assertEqual(draft_reversal.state, "draft")

        with self.assertRaisesRegex(UserError, "Post or cancel the draft reversal"):
            original.action_payslip_cancel()
        self.assertEqual(original.state, "done")

        replacement = self._new_payslip()
        with (
            mute_logger("odoo.sql_db"),
            self.assertRaisesRegex(UserError, "active BPJS contribution"),
        ):
            replacement.action_payslip_done()
        self.assertEqual(replacement.state, "draft")

    def test_company_mode_and_account_mapping_are_isolated(self):
        self.company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        employee_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"), "01"
        )
        employer_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"), "02"
        )
        second_company, second_payslip = self._new_company_payslip(
            "BPJS Second Accounting Company"
        )
        second_company.l10n_id_bpjs_kes_accounting_mode = "enabled"
        second_employee_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employee"),
            "03",
            second_company,
        )
        second_employer_mapping = self._configure_rule_accounts(
            self.env.ref("l10n_id_payroll.salary_rule_standard_employer"),
            "04",
            second_company,
        )
        first_payslip = self._new_payslip()

        first_payslip.action_payslip_done()
        second_payslip.action_payslip_done()

        first_move = first_payslip.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        second_move = second_payslip.l10n_id_bpjs_kes_account_move_ids.filtered(
            "l10n_id_bpjs_kes_is_specific_move"
        )
        self.assertEqual(len(first_move), 1)
        self.assertEqual(len(second_move), 1)
        self.assertEqual(first_move.company_id, self.company)
        self.assertEqual(second_move.company_id, second_company)
        self.assertEqual(
            set(first_move.line_ids.account_id.ids),
            {
                employee_mapping.debit_account_id.id,
                employee_mapping.credit_account_id.id,
                employer_mapping.debit_account_id.id,
                employer_mapping.credit_account_id.id,
            },
        )
        self.assertEqual(
            set(second_move.line_ids.account_id.ids),
            {
                second_employee_mapping.debit_account_id.id,
                second_employee_mapping.credit_account_id.id,
                second_employer_mapping.debit_account_id.id,
                second_employer_mapping.credit_account_id.id,
            },
        )
        self.assertFalse(
            set(first_move.line_ids.account_id.ids)
            & set(second_move.line_ids.account_id.ids)
        )
