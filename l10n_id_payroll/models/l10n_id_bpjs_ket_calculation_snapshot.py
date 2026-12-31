from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError


class L10nIdBpjsKetCalculationSnapshot(models.Model):
    _name = "l10n.id.bpjs.ket.calculation.snapshot"
    _description = "BPJS Ketenagakerjaan Payslip Calculation Snapshot"
    _order = "calculated_at desc, id desc"

    state = fields.Selection(
        [("draft", "Calculated"), ("finalized", "Finalized")],
        required=True,
        default="draft",
        index=True,
    )
    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )
    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    contribution_month = fields.Date(required=True, index=True)
    currency_id = fields.Many2one(
        related="company_id.currency_id", related_sudo=False, readonly=True
    )
    employee_review_id = fields.Many2one(
        "l10n.id.bpjs.ket.employee.month.review", ondelete="restrict"
    )
    company_review_id = fields.Many2one(
        "l10n.id.bpjs.ket.company.month.review", ondelete="restrict"
    )
    version_id = fields.Many2one("hr.version", ondelete="restrict")
    employer_size_id = fields.Many2one(
        "l10n.id.bpjs.ket.employer.size",
        string="Employer Size Source",
        ondelete="restrict",
    )
    risk_class_id = fields.Many2one(
        "l10n.id.bpjs.ket.risk.class",
        string="JKK Risk Class Source",
        ondelete="restrict",
    )
    parameter_id = fields.Many2one("l10n.id.bpjs.ket.parameter", ondelete="restrict")
    monthly_basic_wage = fields.Monetary(currency_field="currency_id")
    fixed_allowance_total = fields.Monetary(currency_field="currency_id")
    contribution_wage = fields.Monetary(currency_field="currency_id")
    employer_size = fields.Selection(
        [
            ("micro", "Micro"),
            ("small", "Small"),
            ("medium", "Medium"),
            ("large", "Large"),
        ]
    )
    risk_class = fields.Selection(
        [
            ("1", "Class 1"),
            ("2", "Class 2"),
            ("3", "Class 3"),
            ("4", "Class 4"),
            ("5", "Class 5"),
        ]
    )
    jp_wage_ceiling = fields.Monetary(currency_field="currency_id")
    rates = fields.Json(required=True, readonly=True)
    contribution_bases = fields.Json(required=True, readonly=True)
    amounts = fields.Json(required=True, readonly=True)
    source_values = fields.Json(required=True, readonly=True)
    line_ids = fields.One2many(
        "l10n.id.bpjs.ket.calculation.snapshot.line", "snapshot_id", readonly=True
    )
    created_by_id = fields.Many2one("res.users", required=True, readonly=True)
    calculated_at = fields.Datetime(required=True, readonly=True)
    finalized_by_id = fields.Many2one("res.users", readonly=True)
    finalized_at = fields.Datetime(readonly=True)

    _one_snapshot_per_payslip = models.UniqueIndex(
        "(payslip_id)",
        "A payslip can have only one BPJS Ketenagakerjaan calculation snapshot.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.su:
            raise AccessError(
                self.env._(
                    "Payslip calculation snapshots are created by payroll finalization "
                    "only."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        if not self.env.su or any(snapshot.state == "finalized" for snapshot in self):
            raise UserError(
                self.env._(
                    "Finalized BPJS Ketenagakerjaan calculation snapshots cannot be "
                    "changed."
                )
            )
        if values.get("state") not in (None, "finalized"):
            raise UserError(
                self.env._(
                    "BPJS Ketenagakerjaan calculation snapshots have a one-way "
                    "finalization state."
                )
            )
        return super().write(values)

    @api.ondelete(at_uninstall=False)
    def _prevent_snapshot_deletion(self):
        raise UserError(
            self.env._("BPJS Ketenagakerjaan calculation snapshots cannot be deleted.")
        )


class L10nIdBpjsKetCalculationSnapshotLine(models.Model):
    _name = "l10n.id.bpjs.ket.calculation.snapshot.line"
    _description = "BPJS Ketenagakerjaan Payslip Calculation Snapshot Line"
    _order = "program, share, id"

    snapshot_id = fields.Many2one(
        "l10n.id.bpjs.ket.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
    )
    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    source_line_id = fields.Many2one(
        "payroll.payslip.line", ondelete="set null", index=True
    )
    program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        required=True,
        index=True,
    )
    share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")], required=True, index=True
    )
    contribution_base = fields.Monetary(currency_field="currency_id")
    rate = fields.Float()
    amount = fields.Monetary(currency_field="currency_id")
    currency_id = fields.Many2one(
        related="company_id.currency_id", related_sudo=False, readonly=True
    )

    _one_line_per_program_share = models.UniqueIndex(
        "(snapshot_id, program, share)",
        "A BPJS Ketenagakerjaan snapshot can have one result per program and share.",
    )

    def write(self, values):
        if not self.env.su or any(
            line.snapshot_id.state == "finalized" for line in self
        ):
            raise UserError(
                self.env._(
                    "Finalized BPJS Ketenagakerjaan calculation snapshot lines cannot "
                    "be changed."
                )
            )
        return super().write(values)

    def unlink(self):
        if not self.env.su or any(
            line.snapshot_id.state == "finalized" for line in self
        ):
            raise UserError(
                self.env._(
                    "Finalized BPJS Ketenagakerjaan calculation snapshot lines cannot "
                    "be deleted."
                )
            )
        return super().unlink()

    @api.ondelete(at_uninstall=False)
    def _prevent_snapshot_line_deletion(self):
        if any(line.snapshot_id.state == "finalized" for line in self):
            raise UserError(
                self.env._(
                    "Finalized BPJS Ketenagakerjaan calculation snapshot lines cannot "
                    "be deleted."
                )
            )
