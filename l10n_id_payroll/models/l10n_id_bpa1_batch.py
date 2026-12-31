from odoo import api, fields, models
from odoo.exceptions import AccessError


class Bpa1Batch(models.Model):
    _name = "l10n.id.bpa1.batch"
    _inherit = "l10n.id.bpa1.history"
    _description = "Coretax BPA1 Export Batch"
    _rec_name = "filename"
    _order = "id desc"

    employer_id = fields.Many2one("l10n.id.payroll.pph21.employer", required=True, ondelete="restrict", index=True)
    tax_year = fields.Integer(required=True, index=True)
    generated_by_id = fields.Many2one("res.users", required=True, readonly=True, ondelete="restrict")
    generated_at = fields.Datetime(required=True, readonly=True)
    final_snapshot_ids = fields.Many2many(
        "l10n.id.payroll.pph21.calculation.snapshot", relation="bpa1_batch_final_snapshot_rel",
        string="Final Snapshots", readonly=True,
    )
    snapshot_ids = fields.Many2many(
        "l10n.id.payroll.pph21.calculation.snapshot", relation="bpa1_batch_snapshot_rel",
        string="Source Snapshots", readonly=True,
    )
    filename = fields.Char(required=True)
    xml_file = fields.Binary(attachment=False, required=True)
    file_checksum = fields.Char(string="XML SHA-256", required=True)
    template_id = fields.Many2one("l10n.id.bpa1.template", required=True, ondelete="restrict")
    template_identity = fields.Char(required=True)
    template_checksum = fields.Char(string="Template SHA-256", required=True)
    converter_checksum = fields.Char(string="Converter SHA-256", required=True)
    is_partial = fields.Boolean()
    blocked_rows = fields.Text()
    row_ids = fields.One2many("l10n.id.bpa1.batch.row", "batch_id", string="Recipient Rows")
    resolved_line_ids = fields.One2many("l10n.id.bpa1.batch.line", "batch_id", string="Frozen Source Rule Mapping")
    outcome_ids = fields.One2many("l10n.id.bpa1.outcome", "batch_id")

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("Generate BPA1 batches through the export form."))

    @api.model
    def _create_export(self, values, row_values, line_values):
        batch = super(Bpa1Batch, self.with_context({}).sudo()).create([values])
        super(Bpa1BatchRow, self.env["l10n.id.bpa1.batch.row"].with_context({}).sudo()).create([
            dict(row, batch_id=batch.id) for row in row_values
        ])
        super(Bpa1BatchLine, self.env["l10n.id.bpa1.batch.line"].with_context({}).sudo()).create([
            dict(line, batch_id=batch.id) for line in line_values
        ])
        return batch.with_env(self.env)

    def copy(self, default=None):
        raise AccessError(self.env._("BPA1 batches cannot be copied."))

    def action_record_outcome(self):
        self.ensure_one()
        self.check_access("read")
        return {
            "type": "ir.actions.act_window", "name": self.env._("Record Manual Coretax Outcome"),
            "res_model": "l10n.id.bpa1.outcome", "views": [(False, "form")],
            "context": {"default_batch_id": self.id}, "target": "new",
        }


class Bpa1BatchRow(models.Model):
    _name = "l10n.id.bpa1.batch.row"
    _description = "Frozen BPA1 Recipient Row"
    _order = "batch_id, final_snapshot_id, id"

    batch_id = fields.Many2one("l10n.id.bpa1.batch", required=True, ondelete="restrict", index=True)
    final_snapshot_id = fields.Many2one("l10n.id.payroll.pph21.calculation.snapshot", required=True, ondelete="restrict", index=True)
    status_of_withholding = fields.Selection([
        ("FullYear", "Full Year"), ("PartialYear", "Partial Year"), ("Annualized", "Annualized"),
    ], required=True)
    tax_period_month_start = fields.Integer(required=True)
    tax_period_month_end = fields.Integer(required=True)
    number_of_months = fields.Integer(required=True)
    work_for_second_employer = fields.Selection([("Yes", "Yes"), ("No", "No")], required=True)
    gross_up_opt = fields.Selection([("Yes", "Yes"), ("No", "No")], required=True)
    tax_certificate = fields.Selection([("N/A", "No Special Tax Certificate"), ("DTP", "DTP"), ("ETC", "ETC")], required=True)
    tax_object_code = fields.Char(required=True)
    metadata_confirmed = fields.Boolean(required=True)
    review_evidence = fields.Text(required=True)
    reviewed_by_id = fields.Many2one("res.users", required=True, ondelete="restrict")
    reviewed_at = fields.Datetime(required=True)
    row_values = fields.Json(required=True)

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("BPA1 recipient rows can only be frozen in a batch."))

    def write(self, vals):
        raise AccessError(self.env._("BPA1 recipient rows cannot be modified."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_uninstall(self):
        raise AccessError(self.env._("BPA1 recipient rows cannot be deleted."))


class Bpa1BatchLine(models.Model):
    _name = "l10n.id.bpa1.batch.line"
    _description = "Frozen BPA1 Source Rule Mapping"
    _order = "batch_id, final_snapshot_id, snapshot_id, source_line_id, id"

    batch_id = fields.Many2one("l10n.id.bpa1.batch", required=True, ondelete="restrict", index=True)
    final_snapshot_id = fields.Many2one("l10n.id.payroll.pph21.calculation.snapshot", required=True, ondelete="restrict", index=True)
    snapshot_id = fields.Many2one("l10n.id.payroll.pph21.calculation.snapshot", required=True, ondelete="restrict", index=True)
    source_line_id = fields.Many2one("l10n.id.payroll.pph21.calculation.snapshot.line", required=True, ondelete="restrict", index=True)
    mapping_id = fields.Many2one("l10n.id.bpa1.rule.mapping", required=True, ondelete="restrict", index=True)
    rule_code = fields.Char(required=True)
    source_amount = fields.Monetary(required=True, currency_field="currency_id")
    mapping_type = fields.Selection([("component", "Mapped to Component"), ("exclude", "Explicitly Excluded")], required=True)
    component = fields.Selection(related="mapping_id.component", readonly=True)
    amount_multiplier = fields.Selection([("1", "Keep source sign"), ("-1", "Reverse source sign")], required=True)
    resolved_amount = fields.Monetary(required=True, currency_field="currency_id")
    exclusion_reason = fields.Text()
    currency_id = fields.Many2one(related="snapshot_id.currency_id", readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        raise AccessError(self.env._("BPA1 source lines can only be frozen in a batch."))

    def write(self, vals):
        raise AccessError(self.env._("BPA1 batch source lines cannot be modified."))

    @api.ondelete(at_uninstall=False)
    def _unlink_except_uninstall(self):
        raise AccessError(self.env._("BPA1 batch source lines cannot be deleted."))
