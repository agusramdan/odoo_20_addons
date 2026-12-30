import hashlib

from odoo import Command, api, fields, models
from odoo.exceptions import AccessError, UserError
from odoo.tools.binary import BinaryBytes

from ..models.l10n_id_bp21_template import IDENTITY


class Bp21Export(models.TransientModel):
    _name = "l10n.id.bp21.export"
    _description = "Prepare BP21 Export"

    employer_id = fields.Many2one("l10n.id.payroll.pph21.employer", required=True)
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company
    )
    tax_period = fields.Date(required=True)
    line_ids = fields.One2many(
        "l10n.id.bp21.export.line", "wizard_id", string="BP21 Rows"
    )
    ready_count = fields.Integer(compute="_compute_preview")
    blocked_rows = fields.Text(compute="_compute_preview")
    allow_partial = fields.Boolean(string="Export eligible rows only (partial)")
    verified = fields.Boolean(compute="_compute_verified")

    @api.model_create_multi
    def create(self, vals_list):
        wizards = super().create(vals_list)
        for wizard in wizards:
            wizard._populate_lines()
        return wizards

    @api.depends("line_ids.document_type", "line_ids.document_number",
                 "line_ids.document_date", "employer_id", "company_id", "tax_period")
    def _compute_preview(self):
        for wizard in self:
            snapshots, blocked = wizard._preflight()
            lines = wizard.line_ids
            eligible = 0
            problems = [problem for problem in blocked.splitlines() if problem]
            for source in snapshots:
                matching = lines.filtered(lambda row: row.snapshot_id == source)
                if len(matching) != 1:
                    problems.append(wizard.env._(
                        "Snapshot %(id)s - Add exactly one BP21 reference document row.",
                        id=source.id,
                    ))
                    continue
                if not matching._has_reference_document():
                    problems.append(wizard.env._(
                        "Snapshot %(id)s - Complete the BP21 reference document.",
                        id=source.id,
                    ))
                    continue
                eligible += 1
            wizard.ready_count = eligible
            wizard.blocked_rows = "\n".join(problems)

    def _compute_verified(self):
        release = self.env["l10n.id.bp21.template"].search([], limit=1)
        for wizard in self:
            wizard.verified = bool(release and release.officially_verified)

    @api.onchange("employer_id", "company_id", "tax_period")
    def _onchange_period(self):
        for wizard in self:
            wizard._populate_lines()

    def _populate_lines(self):
        self.ensure_one()
        snapshots, _blocked = self._preflight()
        self.line_ids = [
            Command.clear(),
            *[Command.create({"snapshot_id": source.id}) for source in snapshots],
        ]

    def _preflight(self):
        if not self.employer_id or not self.company_id or not self.tax_period:
            return self.env["l10n.id.payroll.pph21.calculation.snapshot"], ""
        self.employer_id.check_access("read")
        if self.company_id not in self.env.companies:
            raise UserError(self.env._("Select an active company."))
        if self.tax_period.day != 1:
            return [], self.env._("Select the first day of a BP21 month.")
        snapshots = self.env["l10n.id.payroll.pph21.calculation.snapshot"].search([
            ("employer_id", "=", self.employer_id.id),
            ("paying_company_id", "=", self.company_id.id),
            ("tax_period", "=", self.tax_period),
            ("employee_category", "=", "non_permanent"),
        ], order="id")
        active = snapshots.sudo().filtered(
            lambda source: source.payslip_id.state == "done"
            and source.payslip_id.refunded_id.state != "done"
        )
        snapshots = active.with_env(self.env)
        eligible = []
        blocked = []
        for source in snapshots:
            errors = source._bp21_errors()
            if errors:
                blocked.append(self.env._(
                    "Snapshot %(id)s - %(errors)s",
                    id=source.id,
                    errors=", ".join(errors),
                ))
            else:
                eligible.append(source.id)
        return snapshots.browse(eligible), "\n".join(blocked)

    def action_generate(self):
        self.ensure_one()
        self.check_access("read")
        self.employer_id.check_access("read")
        snapshots, blocked = self._preflight()
        problems = [problem for problem in blocked.splitlines() if problem]
        by_id = {}
        for line in self.line_ids:
            if line.snapshot_id.id in by_id:
                problems.append(self.env._(
                    "Snapshot %(id)s - Duplicate BP21 reference rows.",
                    id=line.snapshot_id.id,
                ))
                continue
            by_id[line.snapshot_id.id] = line
        eligible = []
        reference_documents = {}
        for source in snapshots:
            line = by_id.get(source.id)
            if not line or not line._has_reference_document():
                problems.append(self.env._(
                    "Snapshot %(id)s - Complete the BP21 reference document.",
                    id=source.id,
                ))
                continue
            eligible.append(source.id)
            reference_documents[source.id] = {
                "document_type": line.document_type,
                "document_number": line.document_number.strip(),
                "document_date": line.document_date,
            }
        snapshots = snapshots.browse(eligible)
        blocked = "\n".join(problems)
        if not snapshots:
            raise UserError(self.env._(
                "No eligible BP21 snapshots for this period. %s", blocked
            ))
        release = self.env["l10n.id.bp21.template"].search([], limit=1)
        if not release or release.state != "reviewed":
            raise UserError(self.env._(
                "A reviewed current BP21 template is required."
            ))
        if blocked and not self.allow_partial:
            raise UserError(self.env._("Review and confirm the partial export."))
        xml = release._render(snapshots, reference_documents)
        batch = self.env["l10n.id.bp21.batch"]._create_export({
            "employer_id": self.employer_id.id,
            "company_id": self.company_id.id,
            "tax_period": self.tax_period,
            "snapshot_ids": [Command.set(snapshots.ids)],
            "blocked_rows": blocked,
            "is_partial": bool(blocked),
            "filename": (
                f"BP21-{self.tax_period:%Y-%m}"
                f"{'-partial' if blocked else ''}.xml"
            ),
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


class Bp21ExportLine(models.TransientModel):
    _name = "l10n.id.bp21.export.line"
    _description = "BP21 Export Reference Document"
    _order = "id"

    wizard_id = fields.Many2one(
        "l10n.id.bp21.export", required=True, ondelete="cascade"
    )
    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        required=True,
        readonly=True,
        ondelete="cascade",
    )
    employee_id = fields.Many2one(
        related="snapshot_id.employee_id", readonly=True,
        related_sudo=False,
    )
    payment_method = fields.Selection(
        related="snapshot_id.payment_method", readonly=True, related_sudo=False
    )
    payment_date = fields.Date(
        related="snapshot_id.payment_date", readonly=True,
        related_sudo=False,
    )
    document_type = fields.Selection([
        ("TaxInvoice", "Tax Invoice"),
        ("CommercialInvoice", "Commercial Invoice"),
        ("Announchment", "Announcement"),
        ("Contract", "Contract"),
        ("PaymentProof", "Payment Proof"),
        ("DeedofEngangemen", "Deed of Engagement"),
        ("DeedofGeneralMeetingStakeholder", "Deed of General Meeting Stakeholder"),
        ("StatementLetter", "Statement Letter"),
        ("BankAccountNumber", "Bank Account Number"),
    ])
    document_number = fields.Char()
    document_date = fields.Date()

    def _has_reference_document(self):
        self.ensure_one()
        return bool(
            self.document_type
            and (self.document_number or "").strip()
            and self.document_date
        )

    @api.model
    def _prepare_create_values(self, vals_list):
        values = super()._prepare_create_values(vals_list)
        eligible_by_wizard = {}
        Wizard = self.env["l10n.id.bp21.export"]
        for vals in values:
            wizard_id = vals.get("wizard_id")
            snapshot_id = vals.get("snapshot_id")
            if not wizard_id or not snapshot_id:
                raise AccessError(
                    self.env._(
                        "A BP21 row must belong to an export and source snapshot."
                    )
                )
            if wizard_id not in eligible_by_wizard:
                wizard = Wizard.browse(wizard_id)
                wizard.check_access("read")
                snapshots, _blocked = wizard._preflight()
                eligible_by_wizard[wizard_id] = set(snapshots.ids)
            if snapshot_id not in eligible_by_wizard[wizard_id]:
                raise AccessError(
                    self.env._(
                        "Choose a snapshot eligible for this BP21 export."
                    )
                )
        return values

    def write(self, vals):
        self.check_access("write")
        if {"wizard_id", "snapshot_id"} & vals.keys():
            Wizard = self.env["l10n.id.bp21.export"]
            eligible_by_wizard = {}
            for line in self:
                wizard_id = vals.get("wizard_id", line.wizard_id.id)
                snapshot_id = vals.get("snapshot_id", line.snapshot_id.id)
                if not wizard_id or not snapshot_id:
                    raise AccessError(
                        self.env._(
                            "A BP21 row must belong to an export and source snapshot."
                        )
                    )
                if wizard_id not in eligible_by_wizard:
                    wizard = Wizard.browse(wizard_id)
                    wizard.check_access("read")
                    snapshots, _blocked = wizard._preflight()
                    eligible_by_wizard[wizard_id] = set(snapshots.ids)
                if snapshot_id not in eligible_by_wizard[wizard_id]:
                    raise AccessError(
                        self.env._(
                            "Choose a snapshot eligible for this BP21 export."
                        )
                    )
        return super().write(vals)
