from odoo import api, fields, models
from odoo.exceptions import AccessError


class Bpa1Batch(models.Model):
    _name = "l10n.id.bpa1.batch"
    _inherit = "l10n.id.bpa1.history"
    _description = "Coretax BPA1 Export Batch"
    _rec_name = "filename"
    _order = "id desc"

    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    final_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
    )
    snapshot_ids = fields.Many2many(
        "l10n.id.payroll.pph21.calculation.snapshot",
        relation="bpa1_batch_snapshot_rel",
        string="Source Snapshots",
    )
    tax_year = fields.Integer(required=True)
    filename = fields.Char(required=True)
    xml_file = fields.Binary(attachment=False, required=True)
    file_checksum = fields.Char(string="XML SHA-256", required=True)
    template_id = fields.Many2one(
        "l10n.id.bpa1.template", required=True, ondelete="restrict"
    )
    template_identity = fields.Char(required=True)
    template_checksum = fields.Char(string="Template SHA-256", required=True)
    converter_checksum = fields.Char(string="Converter SHA-256", required=True)
    row_values = fields.Json(required=True)
    resolved_line_ids = fields.One2many(
        "l10n.id.bpa1.batch.line", "batch_id", string="Frozen Source Rule Mapping"
    )
    outcome_ids = fields.One2many("l10n.id.bpa1.outcome", "batch_id")

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("Generate BPA1 batches through the export form."))

    @api.model
    def _create_export(self, values, line_values):
        # The wizard has checked the source snapshots and employer assignment.
        batch = super(Bpa1Batch, self.with_context({}).sudo()).create([values])
        self.env["l10n.id.bpa1.batch.line"]._create_for_batch([
            dict(line, batch_id=batch.id) for line in line_values
        ])
        return batch.with_env(self.env)

    def copy(self, default=None):
        raise AccessError(self.env._("BPA1 batches cannot be copied."))

    def action_record_outcome(self):
        self.ensure_one()
        self.check_access("read")
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Record Manual Coretax Outcome"),
            "res_model": "l10n.id.bpa1.outcome",
            "views": [(False, "form")],
            "context": {"default_batch_id": self.id},
            "target": "new",
        }


class Bpa1BatchLine(models.Model):
    _name = "l10n.id.bpa1.batch.line"
    _description = "Frozen BPA1 Source Rule Mapping"
    _order = "batch_id, snapshot_id, source_line_id, id"

    batch_id = fields.Many2one(
        "l10n.id.bpa1.batch", required=True, ondelete="restrict", index=True
    )
    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
    )
    source_line_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot.line",
        required=True,
        ondelete="restrict",
        index=True,
    )
    mapping_id = fields.Many2one(
        "l10n.id.bpa1.rule.mapping", required=True, ondelete="restrict", index=True
    )
    rule_code = fields.Char(required=True)
    source_amount = fields.Monetary(required=True, currency_field="currency_id")
    mapping_type = fields.Selection(
        [("component", "Mapped to Component"), ("exclude", "Explicitly Excluded")],
        required=True,
    )
    component = fields.Selection(related="mapping_id.component", readonly=True)
    amount_multiplier = fields.Selection(
        [("1", "Keep source sign"), ("-1", "Reverse source sign")], required=True
    )
    resolved_amount = fields.Monetary(required=True, currency_field="currency_id")
    exclusion_reason = fields.Text()
    currency_id = fields.Many2one(related="snapshot_id.currency_id", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(
            self.env._("BPA1 source lines can only be frozen in a batch.")
        )

    @api.model
    def _create_for_batch(self, vals_list):
        return super(Bpa1BatchLine, self.with_context({}).sudo()).create(vals_list)

    def write(self, vals):
        raise AccessError(self.env._("BPA1 batch source lines cannot be modified."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_uninstall(self):
        raise AccessError(self.env._("BPA1 batch source lines cannot be deleted."))
