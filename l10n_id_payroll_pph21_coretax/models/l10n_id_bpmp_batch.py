from odoo import api, fields, models
from odoo.exceptions import AccessError


class BpmpBatch(models.Model):
    _name = "l10n.id.bpmp.batch"
    _inherit = "l10n.id.bpmp.history"
    _description = "Coretax BPMP Export Batch"
    _order = "id desc"
    _rec_name = "filename"

    employer_id = fields.Many2one("l10n.id.payroll.pph21.employer", required=True,
                                  ondelete="restrict", index=True)
    company_id = fields.Many2one("res.company", required=True, ondelete="restrict")
    tax_period = fields.Date(required=True)
    snapshot_ids = fields.Many2many("l10n.id.payroll.pph21.calculation.snapshot",
                                    relation="bpmp_batch_snapshot_rel")
    filename = fields.Char(required=True)
    xml_file = fields.Binary(attachment=False, required=True)
    file_checksum = fields.Char(string="XML SHA-256", required=True)
    template_id = fields.Many2one("l10n.id.bpmp.template", required=True,
                                  ondelete="restrict")
    template_identity = fields.Char(required=True)
    template_checksum = fields.Char(string="Template SHA-256", required=True)
    converter_checksum = fields.Char(string="Converter SHA-256", required=True)
    blocked_rows = fields.Text()
    is_partial = fields.Boolean()
    outcome_ids = fields.One2many("l10n.id.bpmp.outcome", "batch_id")

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("Generate BPMP batches through the export form."))

    @api.model
    def _create_export(self, values):
        # Only the validated export action supplies these fields. Discard RPC defaults.
        batch = super(BpmpBatch, self.with_context({}).sudo()).create([values])
        return batch.with_env(self.env)

    def action_record_outcome(self):
        self.ensure_one()
        self.check_access("read")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Record Manual Coretax Outcome"),
            "res_model": "l10n.id.bpmp.outcome",
            "views": [(False, "form")],
            "context": {"default_batch_id": self.id},
            "target": "new",
        }
