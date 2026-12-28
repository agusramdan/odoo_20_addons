from odoo import api, fields, models


class HrVersion(models.Model):
    _inherit = "hr.version"

    l10n_id_fixed_allowance_ids = fields.One2many(
        "l10n.id.payroll.fixed.allowance",
        "version_id",
        string="Fixed Allowance Entitlements",
        help="Full monthly entitlements before proration. The wage is the basic wage, "
        "excluding these allowances.",
        copy=True,
        groups="hr.group_hr_manager",
    )
    l10n_id_fixed_allowance_total = fields.Monetary(
        string="Full Monthly Fixed Allowances",
        compute="_compute_l10n_id_fixed_allowance_total",
        groups="hr.group_hr_manager",
    )

    @api.depends(
        "wage",
        "l10n_id_fixed_allowance_ids.amount_type",
        "l10n_id_fixed_allowance_ids.amount",
        "l10n_id_fixed_allowance_ids.percentage",
    )
    def _compute_l10n_id_fixed_allowance_total(self):
        for version in self:
            readable_version = version.sudo(False)
            readable_version.check_access("read")
            if readable_version.employee_id:
                readable_version.employee_id.check_access("read")
            version.l10n_id_fixed_allowance_total = sum(
                version.l10n_id_fixed_allowance_ids.mapped("monthly_amount")
            )
