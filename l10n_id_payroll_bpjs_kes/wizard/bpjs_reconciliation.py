from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class L10nIdBpjsKesReconciliationWizard(models.TransientModel):
    _name = "l10n.id.bpjs.kes.reconciliation.wizard"
    _description = "BPJS Kesehatan Reconciliation Summary"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
    )
    reporting_month = fields.Date(
        string="Reporting Month",
        required=True,
        default=lambda self: fields.Date.context_today(self).replace(day=1),
    )
    allowed_company_ids = fields.Many2many(
        "res.company",
        compute="_compute_allowed_company_ids",
    )

    @api.depends_context("uid")
    def _compute_allowed_company_ids(self):
        for wizard in self:
            wizard.allowed_company_ids = self.env.user.company_ids

    @api.constrains("company_id")
    def _check_company_access(self):
        for wizard in self:
            if wizard.company_id not in self.env.user.company_ids:
                raise AccessError(
                    self.env._("Select a company you are allowed to access.")
                )

    @api.constrains("reporting_month")
    def _check_reporting_month(self):
        for wizard in self:
            if wizard.reporting_month and wizard.reporting_month.day != 1:
                raise ValidationError(
                    self.env._("Select the first day of the BPJS reporting month.")
                )

    @api.onchange("reporting_month")
    def _onchange_reporting_month(self):
        for wizard in self:
            if wizard.reporting_month:
                wizard.reporting_month = wizard.reporting_month.replace(day=1)

    def action_print(self):
        self.ensure_one()
        if self.company_id not in self.env.user.company_ids:
            raise AccessError(self.env._("Select a company you are allowed to access."))
        return self.env.ref(
            "l10n_id_payroll_bpjs_kes.l10n_id_bpjs_kes_reconciliation_report_action"
        ).report_action(self)
