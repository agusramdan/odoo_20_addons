from odoo import api, fields, models
from odoo.exceptions import UserError

from .l10n_id_payroll_pph26_calculation_snapshot import _PPH26_SNAPSHOT_CREATE_TOKEN


class L10nIdPayrollPph26CalculationSnapshotLine(models.Model):
    _name = "l10n.id.payroll.pph26.calculation.snapshot.line"
    _description = "PPh 26 Snapshot Source Payroll Line"
    _order = "sequence, id"

    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph26.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    contract_id = fields.Many2one(
        "hr.version",
        ondelete="set null",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    salary_rule_id = fields.Many2one(
        "payroll.salary.rule",
        ondelete="set null",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    rule_code = fields.Char(required=True, groups="l10n_id_payroll.group_pph21_user")
    rule_name = fields.Char(required=True, groups="l10n_id_payroll.group_pph21_user")
    classification = fields.Selection(
        [
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
            ("permitted_deduction", "Legally Permitted Deduction"),
            ("outside_pph21", "Outside PPh 21"),
        ],
        groups="l10n_id_payroll.group_pph21_user",
    )
    amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    sequence = fields.Integer(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    currency_id = fields.Many2one(
        related="snapshot_id.currency_id",
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph26_snapshot_create_token")
            is not _PPH26_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 26 snapshot source lines can only be created at payslip "
                    "confirmation."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 26 snapshot source lines are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 26 snapshot source lines cannot be deleted.")
        )
