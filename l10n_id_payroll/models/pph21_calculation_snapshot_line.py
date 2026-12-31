from odoo import api, fields, models
from odoo.exceptions import UserError

from .pph21_calculation_snapshot import _PPH21_SNAPSHOT_CREATE_TOKEN


class L10nIdPayrollPph21CalculationSnapshotLine(models.Model):
    _name = "l10n.id.payroll.pph21.calculation.snapshot.line"
    _description = "PPh 21 Snapshot Source Result"
    _order = "sequence, id"

    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
    )
    contract_id = fields.Many2one("hr.version", ondelete="set null", index=True)
    salary_rule_id = fields.Many2one(
        "payroll.salary.rule", ondelete="set null", index=True
    )
    rule_code = fields.Char(required=True)
    rule_name = fields.Char(required=True)
    classification = fields.Selection(
        [
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
            ("permitted_deduction", "Legally Permitted Deduction"),
            ("outside_pph21", "Outside PPh 21"),
        ]
    )
    amount = fields.Monetary(required=True, currency_field="currency_id")
    sequence = fields.Integer(required=True)
    currency_id = fields.Many2one(related="snapshot_id.currency_id", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph21_snapshot_create_token")
            is not _PPH21_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 21 snapshot source results can only be created at payslip "
                    "confirmation."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 21 snapshot source results are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 21 snapshot source results cannot be deleted.")
        )
