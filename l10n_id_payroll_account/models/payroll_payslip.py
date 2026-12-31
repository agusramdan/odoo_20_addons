from collections import defaultdict

from odoo import Command, fields, models
from odoo.exceptions import UserError

_ACCOUNTING_WORKFLOW_CONTEXT_KEY = "l10n_id_bpjs_kes_accounting_workflow"
_ACCOUNTING_WORKFLOW_CONTEXT_TOKEN = object()


class HrPayslip(models.Model):
    _inherit = "payroll.payslip"

    l10n_id_bpjs_kes_account_move_ids = fields.One2many(
        "account.move",
        "l10n_id_bpjs_kes_payslip_id",
        string="Payroll Journal Entries",
        copy=False,
    )

    def _l10n_id_bpjs_kes_accounting_moves(self):
        self.ensure_one()
        moves = self.l10n_id_bpjs_kes_account_move_ids
        if self.move_id:
            moves |= self.move_id
        return moves.exists()

    def _l10n_id_bpjs_kes_move_is_fully_reversed(self, move):
        self.ensure_one()
        if move.state == "cancel":
            return True
        if move.state != "posted":
            return False

        chain = move
        frontier = move
        while frontier:
            children = (
                self.env["account.move"].search(
                    [
                        ("reversed_entry_id", "in", frontier.ids),
                        ("state", "=", "posted"),
                    ]
                )
                - chain
            )
            chain |= children
            frontier = children

        amounts = defaultdict(lambda: [0.0, 0.0])
        for entry in chain:
            for line in entry.line_ids:
                key = (line.account_id.id, line.partner_id.id, line.currency_id.id)
                amounts[key][0] += line.balance
                amounts[key][1] += line.amount_currency
        if not amounts:
            return False
        company_currency = move.company_id.currency_id
        return all(
            company_currency.is_zero(amount[0])
            and self.env["res.currency"].browse(key[2]).is_zero(amount[1])
            for key, amount in amounts.items()
        )

    def _l10n_id_bpjs_kes_check_accounting_history(self):
        self.ensure_one()
        candidates = self._l10n_id_bpjs_kes_accounting_moves()
        prior_slips = self.env["payroll.payslip"].search(
            [
                ("id", "!=", self.id),
                ("employee_id", "=", self.employee_id.id),
                ("company_id", "=", self.company_id.id),
                ("date_from", "=", self.date_from),
                ("state", "=", "cancel"),
                ("credit_note", "=", False),
            ]
        )
        for previous in prior_slips.filtered(
            lambda payslip: payslip._l10n_id_bpjs_kes_has_regular_result_rules()
        ):
            candidates |= previous._l10n_id_bpjs_kes_accounting_moves()

        candidate_ids = set(candidates.ids)
        roots = candidates.filtered(
            lambda move: (
                not move.reversed_entry_id
                or move.reversed_entry_id.id not in candidate_ids
            )
        )
        if any(
            not self._l10n_id_bpjs_kes_move_is_fully_reversed(move) for move in roots
        ):
            raise UserError(
                self.env._(
                    "Cancel or fully reverse and post the original payroll journal "
                    "entry before recalculating or replacing this BPJS contribution."
                )
            )

    def _l10n_id_bpjs_kes_validate_company_mode(self):
        self.ensure_one()
        if self.credit_note or not self._l10n_id_bpjs_kes_has_regular_result_rules():
            return

        rules = self._get_salary_rules().filtered("l10n_id_bpjs_kes_result_kind")
        rules = rules.with_company(self.company_id)
        if rules.filtered(lambda rule: rule.account_debit or rule.account_credit):
            raise UserError(
                self.env._(
                    "Configure BPJS accounts on the company instead of directly on a "
                    "BPJS salary rule."
                )
            )

        mode = self.company_id.l10n_id_bpjs_kes_accounting_mode
        if not mode:
            raise UserError(
                self.env._(
                    "Select whether BPJS Kesehatan accounting is posted for this "
                    "company before confirming a BPJS payslip."
                )
            )
        if mode == "disabled":
            return

        lines = self.line_ids.filtered("l10n_id_bpjs_kes_result_kind").filtered(
            lambda line: (
                not self.company_id.currency_id.is_zero(
                    self.company_id.currency_id.round(line.total)
                )
            )
        )
        if not lines:
            return
        mappings = self.env["l10n.id.bpjs.kes.account.mapping"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("salary_rule_id", "in", lines.mapped("salary_rule_id").ids),
            ]
        )
        mappings_by_rule = {mapping.salary_rule_id.id: mapping for mapping in mappings}
        missing_rules = lines.mapped("salary_rule_id").filtered(
            lambda rule: rule.id not in mappings_by_rule
        )
        if missing_rules:
            raise UserError(
                self.env._(
                    "Configure both debit and credit accounts for each applicable "
                    "BPJS salary rule on company %(company)s: %(rules)s.",
                    company=self.company_id.display_name,
                    rules=", ".join(missing_rules.mapped("display_name")),
                )
            )

    def _l10n_id_bpjs_kes_account_partner(self, line, account):
        if account.account_type in ("asset_receivable", "liability_current"):
            employee = line.slip_id.employee_id
            if employee.work_contact_id:
                return employee.work_contact_id.id
            if employee.primary_bank_account_id:
                return employee.primary_bank_account_id.partner_id.id
            if employee.bank_account_ids:
                return employee.bank_account_ids[0].partner_id.id
        elif account.account_type == "liability_payable":
            register = line.salary_rule_id.register_id
            if register and register.partner_id:
                return register.partner_id.id
        return False

    def _l10n_id_bpjs_kes_post_specific_accounting(self):
        self.ensure_one()
        lines = self.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
        currency = self.company_id.currency_id
        mappings = self.env["l10n.id.bpjs.kes.account.mapping"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("salary_rule_id", "in", lines.mapped("salary_rule_id").ids),
            ]
        )
        mappings_by_rule = {mapping.salary_rule_id.id: mapping for mapping in mappings}
        move_lines = []
        for line in lines:
            amount = currency.round(line.total)
            if currency.is_zero(amount):
                continue
            mapping = mappings_by_rule[line.salary_rule_id.id]
            analytic_distribution = {}
            if self.contract_id.analytic_account_id:
                analytic_distribution[str(self.contract_id.analytic_account_id.id)] = (
                    100
                )
            elif line.salary_rule_id.analytic_account_id:
                analytic_distribution[
                    str(line.salary_rule_id.analytic_account_id.id)
                ] = 100

            debit_account = mapping.debit_account_id
            credit_account = mapping.credit_account_id
            debit_line = {
                "name": line.name,
                "account_id": debit_account.id,
                "partner_id": self._l10n_id_bpjs_kes_account_partner(
                    line, debit_account
                ),
                "date": self.date or self.date_to,
                "debit": max(0, amount),
                "credit": -amount if amount < 0 else 0,
                "analytic_distribution": analytic_distribution,
            }
            credit_line = {
                "name": line.name,
                "account_id": credit_account.id,
                "partner_id": self._l10n_id_bpjs_kes_account_partner(
                    line, credit_account
                ),
                "date": self.date or self.date_to,
                "debit": -amount if amount < 0 else 0,
                "credit": max(0, amount),
                "analytic_distribution": analytic_distribution,
            }
            move_lines.extend([Command.create(debit_line), Command.create(credit_line)])

        if not move_lines:
            return self.env["account.move"]
        if self.journal_id.company_id != self.company_id:
            raise UserError(
                self.env._(
                    "Select a payroll journal that belongs to the payslip company."
                )
            )

        move = self.env["account.move"].create(
            {
                "narration": self.env._(
                    "BPJS Kesehatan amounts for %(employee)s",
                    employee=self.employee_id.name,
                ),
                "ref": self.number,
                "journal_id": self.journal_id.id,
                "date": self.date or self.date_to,
                "l10n_id_bpjs_kes_payslip_id": self.id,
                "l10n_id_bpjs_kes_is_specific_move": True,
                "line_ids": move_lines,
            }
        )
        move.action_post()
        return move

    def _l10n_id_bpjs_kes_reverse_accounting_move(self, move):
        self.ensure_one()
        if self._l10n_id_bpjs_kes_move_is_fully_reversed(move):
            return self.env["account.move"]
        draft_reversals = self.env["account.move"].search(
            [
                ("reversed_entry_id", "=", move.id),
                ("state", "=", "draft"),
            ]
        )
        if draft_reversals:
            raise UserError(
                self.env._(
                    "Post or cancel the draft reversal before changing this BPJS "
                    "payroll entry."
                )
            )

        reversal = move._reverse_moves(
            default_values_list=[
                {
                    "date": self.date or self.date_to,
                    "ref": self.number,
                    "l10n_id_bpjs_kes_payslip_id": self.id,
                    "l10n_id_bpjs_kes_is_speci"
                    "fic_move": move.l10n_id_bpjs_kes_is_specific_move,
                    "l10n_id_bpjs_kes_reversal_of_id": move.id,
                }
            ]
        )
        reversal.action_post()
        return reversal

    def action_payslip_done(self):
        bpjs_slips = self.filtered(
            lambda slip: slip._l10n_id_bpjs_kes_has_regular_result_rules()
        )
        if not bpjs_slips:
            return super().action_payslip_done()

        with self.env.cr.savepoint():
            for slip in bpjs_slips:
                if not slip.credit_note:
                    slip._l10n_id_bpjs_kes_check_accounting_history()

            compute_slips = self.filtered(
                lambda slip: (
                    not self.env.context.get("without_compute_sheet")
                    and not slip.prevent_compute_on_confirm
                )
            )
            if compute_slips:
                compute_slips.compute_sheet()
            for slip in bpjs_slips:
                slip._l10n_id_bpjs_kes_validate_company_mode()

            workflow_slips = self.with_context(
                without_compute_sheet=True,
                **{
                    _ACCOUNTING_WORKFLOW_CONTEXT_KEY: _ACCOUNTING_WORKFLOW_CONTEXT_TOKEN
                },
            )
            result = super(HrPayslip, workflow_slips).action_payslip_done()
            for slip in self:
                if slip.move_id:
                    slip.move_id.write({"l10n_id_bpjs_kes_payslip_id": slip.id})
                if slip.credit_note and slip.l10n_id_bpjs_kes_refund_original_id:
                    original_payslip = slip.l10n_id_bpjs_kes_refund_original_id
                    account_moves = original_payslip.l10n_id_bpjs_kes_account_move_ids
                    original_moves = account_moves.filtered(
                        lambda move: (
                            move.l10n_id_bpjs_kes_is_specific_move
                            and not move.l10n_id_bpjs_kes_reversal_of_id
                        )
                    )
                    for move in original_moves:
                        slip._l10n_id_bpjs_kes_reverse_accounting_move(move)
                elif (
                    slip._l10n_id_bpjs_kes_has_regular_result_rules()
                    and slip.company_id.l10n_id_bpjs_kes_accounting_mode == "enabled"
                ):
                    slip._l10n_id_bpjs_kes_post_specific_accounting()
            return result

    def compute_sheet(self):
        for slip in self.filtered(
            lambda payslip: payslip._l10n_id_bpjs_kes_has_regular_result_rules()
        ):
            slip._l10n_id_bpjs_kes_check_accounting_history()
        return super().compute_sheet()

    def action_payslip_cancel(self):
        bpjs_slips = self.filtered(
            lambda slip: slip._l10n_id_bpjs_kes_has_regular_result_rules()
        )
        if not bpjs_slips:
            return super().action_payslip_cancel()

        account_moves = {slip.id: slip.move_id for slip in bpjs_slips if slip.move_id}
        accounting_context_key = _ACCOUNTING_WORKFLOW_CONTEXT_KEY
        accounting_context_token = _ACCOUNTING_WORKFLOW_CONTEXT_TOKEN
        accounting_context = {accounting_context_key: accounting_context_token}
        with self.env.cr.savepoint():
            for slip in bpjs_slips.filtered("move_id"):
                slip.with_context(accounting_context).write({"move_id": False})
            result = super(
                HrPayslip,
                self.with_context(accounting_context),
            ).action_payslip_cancel()

            for slip in bpjs_slips:
                source_move = account_moves.get(slip.id)
                if source_move and source_move.exists():
                    if source_move.state == "draft":
                        source_move.with_context(force_delete=True).unlink()
                    elif (
                        source_move.state == "posted"
                        and not slip._l10n_id_bpjs_kes_move_is_fully_reversed(
                            source_move
                        )
                    ):
                        slip._l10n_id_bpjs_kes_reverse_accounting_move(source_move)

                if slip.credit_note:
                    bpjs_moves = slip.l10n_id_bpjs_kes_account_move_ids.filtered(
                        lambda move, slip=slip: (
                            move.l10n_id_bpjs_kes_is_specific_move
                            and move.l10n_id_bpjs_kes_reversal_of_id
                            and move.state == "posted"
                            and not slip._l10n_id_bpjs_kes_move_is_fully_reversed(move)
                        )
                    )
                else:
                    bpjs_moves = slip.l10n_id_bpjs_kes_account_move_ids.filtered(
                        lambda move, slip=slip: (
                            move.l10n_id_bpjs_kes_is_specific_move
                            and not move.reversed_entry_id
                            and move.state == "posted"
                            and not slip._l10n_id_bpjs_kes_move_is_fully_reversed(move)
                        )
                    )
                for move in bpjs_moves:
                    slip._l10n_id_bpjs_kes_reverse_accounting_move(move)
            return result

    def write(self, values):
        internal_workflow = (
            self.env.context.get(_ACCOUNTING_WORKFLOW_CONTEXT_KEY)
            is _ACCOUNTING_WORKFLOW_CONTEXT_TOKEN
        )
        has_bpjs_slips = any(
            payslip._l10n_id_bpjs_kes_has_regular_result_rules() for payslip in self
        )
        if has_bpjs_slips and not internal_workflow:
            if values.get("state") == "done":
                raise UserError(
                    self.env._(
                        "Use the payslip confirmation workflow to confirm a BPJS "
                        "contribution."
                    )
                )
            if values.get("state") in ("draft", "cancel"):
                for payslip in self.filtered("l10n_id_bpjs_kes_account_move_ids"):
                    payslip._l10n_id_bpjs_kes_check_accounting_history()
            if "move_id" in values and any(
                move.state == "posted"
                and not self._l10n_id_bpjs_kes_move_is_fully_reversed(move)
                for payslip in self
                for move in payslip._l10n_id_bpjs_kes_accounting_moves()
            ):
                raise UserError(
                    self.env._(
                        "Cancel or fully reverse and post the payroll journal entry "
                        "before changing its payslip link."
                    )
                )
        return super().write(values)
