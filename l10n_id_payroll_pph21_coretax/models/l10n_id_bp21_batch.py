from odoo import api, fields, models
from odoo.exceptions import AccessError


class Bp21Batch(models.Model):
    _name = "l10n.id.bp21.batch"
    _inherit = "l10n.id.bp21.history"
    _description = "Coretax BP21 Export Batch"
    _order = "id desc"
    _rec_name = "filename"

    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    tax_period = fields.Date(required=True, index=True)
    snapshot_ids = fields.Many2many(
        "l10n.id.payroll.pph21.calculation.snapshot",
        relation="bp21_batch_snapshot_rel",
        string="Source PPh 21 Snapshots",
    )
    filename = fields.Char(required=True)
    xml_file = fields.Binary(attachment=False, required=True)
    file_checksum = fields.Char(string="XML SHA-256", required=True)
    template_id = fields.Many2one(
        "l10n.id.bp21.template", required=True, ondelete="restrict"
    )
    template_identity = fields.Char(required=True)
    template_checksum = fields.Char(string="Template SHA-256", required=True)
    converter_checksum = fields.Char(string="Converter SHA-256", required=True)
    generated_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, ondelete="restrict"
    )
    generated_at = fields.Datetime(required=True, readonly=True)
    blocked_rows = fields.Text()
    is_partial = fields.Boolean()
    outcome_ids = fields.One2many("l10n.id.bp21.outcome", "batch_id")

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("Generate BP21 batches through the export form."))

    @api.model
    def _create_export(self, values):
        batch = super(Bp21Batch, self.with_context({}).sudo()).create([{
            **values,
            "generated_by_id": self.env.uid,
            "generated_at": fields.Datetime.now(),
        }])
        return batch.with_env(self.env)

    def action_record_outcome(self):
        self.ensure_one()
        self.check_access("read")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Record Manual Coretax Outcome"),
            "res_model": "l10n.id.bp21.outcome",
            "views": [(False, "form")],
            "context": {"default_batch_id": self.id},
            "target": "new",
        }
