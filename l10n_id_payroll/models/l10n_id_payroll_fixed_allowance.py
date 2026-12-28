from odoo import api, fields, models


class L10nIdPayrollFixedAllowance(models.Model):
    _name = "l10n.id.payroll.fixed.allowance"
    _description = "Indonesian Payroll Fixed Allowance Entitlement"

    name = fields.Char(required=True, copy=True)
    version_id = fields.Many2one(
        "hr.version", required=True, ondelete="cascade", index=True
    )
    company_id = fields.Many2one(
        related="version_id.company_id", store=True, index=True
    )
    currency_id = fields.Many2one(related="version_id.currency_id")
    amount_type = fields.Selection(
        [("fixed", "Fixed Amount"), ("percentage", "Percentage of Basic Wage")],
        required=True,
        default="fixed",
    )
    amount = fields.Monetary(string="Fixed Amount")
    percentage = fields.Float(string="Percentage of Basic Wage")
    monthly_amount = fields.Monetary(compute="_compute_monthly_amount")

    @api.depends("amount_type", "amount", "percentage", "version_id.wage")
    def _compute_monthly_amount(self):
        for allowance in self:
            if allowance.amount_type == "percentage":
                allowance.monthly_amount = (
                    allowance.version_id.wage * allowance.percentage / 100
                )
            else:
                allowance.monthly_amount = allowance.amount

    def _check_version_access(self, versions):
        if versions:
            versions.check_access("write")
            if versions.employee_id:
                versions.employee_id.check_access("read")

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        versions = self.env["hr.version"].browse(
            [values["version_id"] for values in vals_list if values.get("version_id")]
        )
        self._check_version_access(versions)
        return vals_list

    def write(self, values):
        self.check_access("write")
        versions = self.version_id
        if values.get("version_id"):
            versions |= self.env["hr.version"].browse(values["version_id"])
        self._check_version_access(versions)
        return super().write(values)

    def unlink(self):
        self.check_access("unlink")
        self._check_version_access(self.version_id)
        return super().unlink()
