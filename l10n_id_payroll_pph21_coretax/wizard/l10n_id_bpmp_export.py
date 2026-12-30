import hashlib

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.binary import BinaryBytes

from ..models.l10n_id_bpmp_template import IDENTITY


class BpmpExport(models.TransientModel):
    _name = "l10n.id.bpmp.export"
    _description = "Prepare BPMP Export"

    employer_id = fields.Many2one("l10n.id.payroll.pph21.employer", required=True)
    company_id = fields.Many2one("res.company", required=True,
                                 default=lambda self: self.env.company)
    tax_period = fields.Date(required=True)

    tax_object_code = fields.Char(required=True, default="21-100-01")
    ready_count = fields.Integer(compute="_compute_preview")
    blocked_rows = fields.Text(compute="_compute_preview")
    allow_partial = fields.Boolean(string="Export eligible rows only (partial)")

    verified = fields.Boolean(compute="_compute_verified")

    def _compute_verified(self):
        release = self.env["l10n.id.bpmp.template"].search([], limit=1)
        self.verified = bool(release and release.officially_verified)

    @api.depends("employer_id", "company_id", "tax_period", "tax_object_code")
    def _compute_preview(self):
        for wizard in self:
            snapshots, blocked = wizard._preflight()
            wizard.ready_count = len(snapshots)
            wizard.blocked_rows = blocked

    def _preflight(self):
        if not self.employer_id or not self.company_id or not self.tax_period:
            return [], ""
        self.employer_id.check_access("read")
        if self.company_id not in self.env.companies:
            raise UserError(self.env._("Select an active company."))
        problems = []
        if self.tax_period.day != 1 or self.tax_period.month == 12:
            problems.append(self.env._("Select the first day of a BPMP month."))
        if self.tax_object_code != "21-100-01":
            problems.append(self.env._("BPMP requires tax code 21-100-01."))
        if problems:
            return [], "\n".join(problems)
        snapshots = self.env["l10n.id.payroll.pph21.calculation.snapshot"].search([
            ("employer_id", "=", self.employer_id.id),
            ("paying_company_id", "=", self.company_id.id),
            ("tax_period", "=", self.tax_period),
            ("employee_category", "=", "permanent"),
            ("payment_method", "=", "monthly"),
            ("calculation_method", "=", "monthly_ter"),
        ], order="id")
        # Assigned tax officers can read snapshots without general payslip access.
        active = snapshots.sudo().filtered(
            lambda s: s.payslip_id.state == "done"
            and s.payslip_id.refunded_id.state != "done"
        )
        snapshots = active.with_env(self.env)
        eligible = []
        blocked = []
        for source in snapshots:
            errors = source._bpmp_errors()
            if errors:
                blocked.append(self.env._(
                    "Snapshot %(id)s - %(errors)s", id=source.id,
                    errors=", ".join(errors)
                ))
            else:
                eligible.append(source.id)
        return snapshots.browse(eligible), "\n".join(blocked)

    def action_generate(self):
        self.ensure_one()
        self.check_access("read")
        self.employer_id.check_access("read")
        snapshots, blocked = self._preflight()
        if not snapshots:
            raise UserError(self.env._(
                "No eligible BPMP snapshots for this period. %s", blocked
            ))
        release = self.env["l10n.id.bpmp.template"].search([], limit=1)
        if not release or release.state != "reviewed":
            raise UserError(self.env._("A reviewed current BPMP template is required."))
        if blocked and not self.allow_partial:
            raise UserError(self.env._("Review and confirm the partial export."))
        xml = release._render(snapshots)
        batch = self.env["l10n.id.bpmp.batch"]._create_export({
            "employer_id": self.employer_id.id,
            "company_id": self.company_id.id,
            "tax_period": self.tax_period,
            "snapshot_ids": [Command.set(snapshots.ids)],
            "blocked_rows": blocked,
            "is_partial": bool(blocked),
            "filename": f"BPMP-{self.tax_period:%Y-%m}{'-partial' if blocked else ''}.xml",
            "xml_file": BinaryBytes(xml),
            "file_checksum": hashlib.sha256(xml).hexdigest(),
            "template_id": release.id,
            "template_identity": IDENTITY,
            "template_checksum": release.checksum,
            "converter_checksum": release.converter_checksum,
        })
        return {
            "type": "ir.actions.act_window",
            "res_model": batch._name,
            "res_id": batch.id,
            "views": [(False, "form")],
        }
