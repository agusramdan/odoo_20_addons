import hashlib

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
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

    @api.depends(
        "line_ids",
        "line_ids.document_type",
        "line_ids.document_number",
        "line_ids.document_date",
        "employer_id",
        "company_id",
        "tax_period",
    )
    def _compute_preview(self):
        for wizard in self:
            snapshots, blocked = wizard._preflight()
            problems = [problem for problem in blocked.splitlines() if problem]
            eligible = 0
            for source in snapshots:
                matches = wizard.line_ids.filtered(
                    lambda row: row.snapshot_id == source
                )
                if len(matches) != 1:
                    problems.append(
                        wizard.env._(
                            "Snapshot %(id)s - Add exactly one BP21 reference "
                            "document row.",
                            id=source.id,
                        )
                    )
                elif not matches._has_reference_document():
                    problems.append(
                        wizard.env._(
                            "Snapshot %(id)s - Complete the BP21 reference document.",
                            id=source.id,
                        )
                    )
                else:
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
        snapshot_model = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        if not self.employer_id or not self.company_id or not self.tax_period:
            return snapshot_model, ""
        self.employer_id.check_access("read")
        if self.company_id not in self.env.companies:
            raise UserError(self.env._("Select an active company."))
        if self.tax_period.day != 1:
            return snapshot_model, self.env._("Select the first day of a BP21 month.")
        candidates = snapshot_model.search(
            [
                ("employer_id", "=", self.employer_id.id),
                ("paying_company_id", "=", self.company_id.id),
                ("tax_period", "=", self.tax_period),
                ("employee_category", "=", "non_permanent"),
            ],
            order="id",
        )
        # Snapshot access is already scoped. Sudo only reads payroll state to omit
        # cancelled/refunded source records without granting payslip access.
        active = candidates.sudo().filtered(
            lambda source: source.payslip_id.state == "done"
            and source.payslip_id.refunded_id.state != "done"
        )
        candidates = active.with_env(self.env)
        eligible = []
        blocked = []
        for source in candidates:
            errors = source._bp21_errors()
            if errors:
                blocked.append(
                    self.env._(
                        "Snapshot %(id)s - %(errors)s",
                        id=source.id,
                        errors=", ".join(errors),
                    )
                )
            else:
                eligible.append(source.id)
        return candidates.browse(eligible), "\n".join(blocked)

    def action_generate(self):
        self.ensure_one()
        self.check_access("read")
        self.employer_id.check_access("read")
        snapshots, blocked = self._preflight()
        problems = [problem for problem in blocked.splitlines() if problem]
        lines_by_snapshot = {}
        candidate_ids = set(snapshots.ids)
        for line in self.line_ids:
            source_id = line.snapshot_id.id
            if source_id not in candidate_ids:
                problems.append(
                    self.env._(
                        "Snapshot %(id)s - The BP21 row is outside this employer, "
                        "company, or period.",
                        id=source_id,
                    )
                )
            elif source_id in lines_by_snapshot:
                problems.append(
                    self.env._(
                        "Snapshot %(id)s - Duplicate BP21 reference rows.", id=source_id
                    )
                )
            else:
                lines_by_snapshot[source_id] = line

        eligible = []
        reference_documents = {}
        for source in snapshots:
            line = lines_by_snapshot.get(source.id)
            if not line or not line._has_reference_document():
                problems.append(
                    self.env._(
                        "Snapshot %(id)s - Complete the BP21 reference document.",
                        id=source.id,
                    )
                )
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
            raise UserError(
                self.env._("No eligible BP21 snapshots for this period. %s", blocked)
            )
        release = self.env["l10n.id.bp21.template"].search([], limit=1)
        if not release or not release.officially_verified:
            raise UserError(
                self.env._("A reviewed current official BP21 template is required.")
            )
        if blocked and not self.allow_partial:
            raise UserError(self.env._("Review and confirm the partial export."))
        xml = release._render(snapshots, reference_documents)
        batch = self.env["l10n.id.bp21.batch"]._create_export(
            {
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
                "generated_by_id": self.env.uid,
                "generated_at": fields.Datetime.now(),
            }
        )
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
    employee_id = fields.Many2one(related="snapshot_id.employee_id", readonly=True)
    payment_method = fields.Selection(
        related="snapshot_id.payment_method", readonly=True
    )
    payment_date = fields.Date(related="snapshot_id.payment_date", readonly=True)
    document_type = fields.Selection(
        [
            ("TaxInvoice", "Tax Invoice"),
            ("CommercialInvoice", "Commercial Invoice"),
            ("Announchment", "Announcement"),
            ("Contract", "Contract"),
            ("PaymentProof", "Payment Proof"),
            ("DeedofEngangement", "Deed of Engagement"),
            ("DeedofGeneralMeetingStakeholder", "Deed of General Meeting Stakeholder"),
            ("StatementLetter", "Statement Letter"),
            ("BankAccountNumber", "Bank Account Number"),
        ]
    )
    document_number = fields.Char()
    document_date = fields.Date()

    def _has_reference_document(self):
        self.ensure_one()
        return bool(
            self.document_type
            and (self.document_number or "").strip()
            and self.document_date
        )
