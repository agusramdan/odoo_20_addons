from odoo import api, fields, models
from odoo.exceptions import ValidationError


class Bp21Outcome(models.Model):
    _name = "l10n.id.bp21.outcome"
    _inherit = "l10n.id.bp21.history"
    _description = "Manual Coretax BP21 Outcome"
    _order = "id desc"
    _rec_name = "state"

    batch_id = fields.Many2one(
        "l10n.id.bp21.batch", required=True, ondelete="restrict", index=True
    )
    eligible_snapshot_ids = fields.Many2many(
        related="batch_id.snapshot_ids", string="Batch Snapshots", compute_sudo=False
    )
    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot", ondelete="restrict"
    )
    state = fields.Selection(
        [
            ("imported", "Imported"),
            ("rejected", "Rejected"),
            ("issued", "Issued"),
            ("corrected", "Corrected in Coretax"),
            ("cancelled", "Cancelled in Coretax"),
        ],
        required=True,
    )
    document_reference = fields.Char(string="Coretax Document ID")
    action_reference = fields.Char(string="Import, Error or Action Reference")
    details = fields.Text(string="Error Details or Notes")

    @api.constrains(
        "batch_id",
        "snapshot_id",
        "state",
        "document_reference",
        "action_reference",
        "details",
    )
    def _check_outcome(self):
        for entry in self:
            entry.batch_id.check_access("read")
            if entry.snapshot_id and (
                entry.snapshot_id not in entry.batch_id.snapshot_ids
            ):
                raise ValidationError(self.env._("Select a snapshot from this batch."))
            if entry.state in ("issued", "corrected", "cancelled") and not (
                entry.snapshot_id and (entry.document_reference or "").strip()
            ):
                raise ValidationError(
                    self.env._("Select the snapshot and enter its document ID.")
                )
            if entry.state in ("corrected", "cancelled") and not (
                entry.action_reference or ""
            ).strip():
                raise ValidationError(
                    self.env._(
                        "Enter the Coretax correction or cancellation reference."
                    )
                )
            if entry.state == "rejected" and not (
                (entry.details or "").strip() or (entry.action_reference or "").strip()
            ):
                raise ValidationError(
                    self.env._("Enter the error details or reference.")
                )
