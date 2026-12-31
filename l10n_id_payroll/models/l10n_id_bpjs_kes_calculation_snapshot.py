from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class L10nIdBpjsKesCalculationSnapshot(models.Model):
    _name = "l10n.id.bpjs.kes.calculation.snapshot"
    _description = "BPJS Kesehatan Payslip Calculation Snapshot"
    _order = "id desc"

    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )
    employee_id = fields.Many2one(
        related="payslip_id.employee_id", related_sudo=False, readonly=True
    )
    company_id = fields.Many2one(
        related="payslip_id.company_id", related_sudo=False, readonly=True, index=True
    )
    contribution_month = fields.Date(
        related="payslip_id.date_from", related_sudo=False, readonly=True, index=True
    )
    currency_id = fields.Many2one(
        related="payslip_id.company_id.currency_id", related_sudo=False, readonly=True
    )
    month_review_id = fields.Many2one(
        "l10n.id.bpjs.kes.month.review", ondelete="restrict"
    )
    parameter_review_id = fields.Many2one(
        "l10n.id.bpjs.kes.parameter.review", ondelete="restrict"
    )
    wage_version_id = fields.Many2one("hr.version", ondelete="restrict")
    floor_version_id = fields.Many2one("hr.version", ondelete="restrict")
    parameter_id = fields.Many2one("l10n.id.bpjs.kes.parameter", ondelete="restrict")
    floor_policy_id = fields.Many2one(
        "l10n.id.bpjs.kes.floor.policy", ondelete="restrict"
    )
    minimum_wage_id = fields.Many2one(
        "l10n.id.payroll.minimum.wage", ondelete="restrict"
    )
    participation_applicable = fields.Boolean()
    eligible_wage = fields.Monetary(currency_field="currency_id")
    floor_amount = fields.Monetary(currency_field="currency_id")
    wage_ceiling = fields.Monetary(currency_field="currency_id")
    contribution_base = fields.Monetary(currency_field="currency_id")
    employee_rate = fields.Float()
    employer_rate = fields.Float()
    additional_family_rate = fields.Float()
    employee_amount = fields.Integer()
    employer_amount = fields.Integer()
    created_by_id = fields.Many2one("res.users", required=True, readonly=True)
    calculated_at = fields.Datetime(required=True, readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            raise AccessError(
                self.env._(
                    "Payslip calculation snapshots are created by payroll calculation "
                    "only."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("BPJS payslip calculation snapshots cannot be changed.")
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_snapshot_deletion(self):
        raise UserError(
            self.env._("BPJS payslip calculation snapshots cannot be deleted.")
        )
