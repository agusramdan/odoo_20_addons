from odoo import api, fields, models
from odoo.exceptions import UserError

from .pph21_calculation_snapshot import _PPH21_SNAPSHOT_CREATE_TOKEN


class L10nIdPayrollPph21CalculationSnapshotCertificate(models.Model):
    _name = "l10n.id.payroll.pph21.calculation.snapshot.certificate"
    _description = "PPh 21 Snapshot Prior-Employer Certificate"
    _order = "prior_employer_npwp, certificate_type, certificate_number, id"

    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    source_certificate_id = fields.Many2one(
        "l10n.id.payroll.pph21.prior.employer.certificate",
        ondelete="set null",
        index=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    certificate_type = fields.Selection(
        [("bpa1", "BPA1"), ("bpa2", "BPA2")],
        required=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    certificate_number = fields.Char(
        required=True, groups="l10n_id_payroll_pph21.group_pph21_user"
    )
    prior_employer_npwp = fields.Char(
        required=True, index=True, groups="l10n_id_payroll_pph21.group_pph21_user"
    )
    tax_year = fields.Integer(
        required=True, index=True, groups="l10n_id_payroll_pph21.group_pph21_user"
    )
    net_income_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    pph21_withheld_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    combine_choice = fields.Selection(
        [
            ("include", "Include in Final Reconciliation"),
            ("exclude", "Exclude from Final Reconciliation"),
        ],
        required=True,
        groups="l10n_id_payroll_pph21.group_pph21_user",
    )
    special_facility_manual_review = fields.Boolean(
        groups="l10n_id_payroll_pph21.group_pph21_user"
    )
    currency_id = fields.Many2one(related="snapshot_id.currency_id", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph21_snapshot_create_token")
            is not _PPH21_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 21 snapshot certificates can only be created when a payslip "
                    "is confirmed."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 21 snapshot certificates are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 21 snapshot certificates cannot be deleted.")
        )
