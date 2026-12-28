from odoo import api, fields, models
from odoo.exceptions import ValidationError


class L10nIdBpjsKesAccountMapping(models.Model):
    _name = "l10n.id.bpjs.kes.account.mapping"
    _description = "BPJS Kesehatan Payroll Account Mapping"
    _order = "company_id, salary_rule_id, id"
    _check_company_auto = True

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    salary_rule_id = fields.Many2one(
        "payroll.salary.rule",
        string="BPJS Salary Rule",
        required=True,
        ondelete="restrict",
        index=True,
        domain=[("l10n_id_bpjs_kes_result_kind", "!=", False)],
    )
    debit_account_id = fields.Many2one(
        "account.account",
        string="Debit Account",
        required=True,
        ondelete="restrict",
        check_company=True,
    )
    credit_account_id = fields.Many2one(
        "account.account",
        string="Credit Account",
        required=True,
        ondelete="restrict",
        check_company=True,
    )

    _one_mapping_per_company_rule = models.UniqueIndex(
        "(company_id, salary_rule_id)",
        "A BPJS salary rule can have only one account mapping per company.",
    )

    @api.constrains(
        "company_id", "salary_rule_id", "debit_account_id", "credit_account_id"
    )
    def _check_bpjs_rule_company_accounts(self):
        for mapping in self:
            rule_company = mapping.salary_rule_id.company_id
            if not mapping.salary_rule_id.l10n_id_bpjs_kes_result_kind:
                raise ValidationError(
                    self.env._("Select a BPJS Kesehatan salary rule.")
                )
            if rule_company and rule_company != mapping.company_id:
                raise ValidationError(
                    self.env._("The BPJS salary rule belongs to another company.")
                )
