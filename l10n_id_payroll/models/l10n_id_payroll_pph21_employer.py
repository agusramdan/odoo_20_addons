from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

from .npwp import normalize_npwp


class L10nIdPayrollPph21Employer(models.Model):
    _name = "l10n.id.payroll.pph21.employer"
    _description = "PPh 21 Withholding Employer"
    _order = "name, id"

    name = fields.Char(required=True)
    npwp = fields.Char(required=True, index=True, copy=False)
    user_ids = fields.Many2many(
        "res.users",
        relation="l10n_id_payroll_pph21_employer_user_rel",
        column1="employer_id",
        column2="user_id",
        string="Assigned PPh 21 Users",
        help="Only these PPh 21 users can manage this withholding employer and its "
        "company mappings.",
    )
    mapping_ids = fields.One2many(
        "l10n.id.payroll.pph21.employer.mapping",
        "employer_id",
        string="Company and NITKU History",
    )
    active = fields.Boolean(default=True)

    _one_profile_per_npwp = models.UniqueIndex(
        "(npwp)",
        "A PPh 21 employer profile already exists for this NPWP.",
    )

    @api.model
    def _normalize_npwp(self, value):
        npwp = normalize_npwp(value)
        if not npwp:
            raise ValidationError(
                self.env._(
                    "Enter an NPWP with digits and standard separators, containing "
                    "15 or 16 digits."
                )
            )
        return npwp

    @api.model_create_multi
    def create(self, vals_list):
        values_list = [
            dict(values, npwp=self._normalize_npwp(values.get("npwp")))
            for values in vals_list
        ]
        return super().create(values_list)

    def _lock_npwp_identity(self):
        employers = self.exists()
        if not employers:
            return
        employers.flush_recordset(["npwp"])
        employers.env.cr.execute(
            "SELECT id FROM l10n_id_payroll_pph21_employer "
            "WHERE id = ANY(%s) ORDER BY id FOR UPDATE",
            [employers.ids],
        )
        employers.invalidate_recordset(["npwp"])

    def write(self, values):
        values = dict(values)
        if "npwp" in values:
            values["npwp"] = self._normalize_npwp(values["npwp"])
            self._lock_npwp_identity()
            changed = self.filtered(
                lambda employer: self._normalize_npwp(employer.npwp) != values["npwp"]
            )
            # Check only for references. Company rules may hide confirmed
            # pension and activity payments that lock the employer identity.
            if changed and self.env[
                "l10n.id.payroll.pph21.pension.payment"
            ].sudo().search_count(
                [
                    ("classification_employer_snapshot_id", "in", changed.ids),
                    ("state", "=", "confirmed"),
                ],
                limit=1,
            ):
                raise UserError(
                    self.env._(
                        "The NPWP identity cannot change after a confirmed pension "
                        "payment refers to this employer."
                    )
                )
            if changed and self.env[
                "l10n.id.payroll.pph21.activity.participant.payment"
            ].sudo().search_count(
                [
                    ("classification_employer_snapshot_id", "in", changed.ids),
                    ("state", "=", "confirmed"),
                ],
                limit=1,
            ):
                raise UserError(
                    self.env._(
                        "The NPWP identity cannot change after a confirmed "
                        "activity-participant payment refers to this employer."
                    )
                )
            # A confirmed payment at any branch fixes the NPWP used for
            # monthly aggregation, even outside the active companies.
            if changed and self.env[
                "l10n.id.payroll.pph21.former.employee.payment"
            ].sudo().search_count(
                [("employer_id", "in", changed.ids), ("state", "=", "confirmed")],
                limit=1,
            ):
                raise UserError(
                    self.env._(
                        "The NPWP identity cannot change after a confirmed "
                        "former-employee payment refers to this employer."
                    )
                )
            # Record rules must not hide snapshots and bypass this identity lock.
            has_snapshot = (
                self.env["l10n.id.payroll.pph21.calculation.snapshot"]
                .sudo()
                .search_count([("employer_id", "in", changed.ids)])
                if changed
                else False
            )
            if has_snapshot:
                raise UserError(
                    self.env._(
                        "The NPWP identity cannot change after a confirmed PPh 21 "
                        "snapshot refers to this employer. Create a separate employer "
                        "profile for a different NPWP."
                    )
                )
        return super().write(values)

    @api.constrains("user_ids")
    def _check_assigned_users(self):
        for employer in self:
            if not employer.user_ids:
                raise ValidationError(
                    self.env._(
                        "Assign at least one PPh 21 user to this employer profile."
                    )
                )
            if employer.user_ids.filtered(
                lambda user: (
                    not user.has_group("l10n_id_payroll.group_pph21_user")
                )
            ):
                raise ValidationError(
                    self.env._(
                        "Only PPh 21 users can be assigned to an employer profile."
                    )
                )

    @api.ondelete(at_uninstall=False)
    def _unlink_if_referenced(self):
        mapping_exists = self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ].sudo().search_count([("employer_id", "in", self.ids)])
        snapshot_exists = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].sudo().search_count([("employer_id", "in", self.ids)])
        if mapping_exists or snapshot_exists:
            raise UserError(
                self.env._(
                    "An employer profile referenced by mappings or confirmed "
                    "snapshots cannot be deleted."
                )
            )
