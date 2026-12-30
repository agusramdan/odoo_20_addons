from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


COMPONENTS = [
    ("SalaryPensionJhtTht", "Salary, Pension or JHT/THT"),
    ("IncomeTaxBenefit", "Income Tax Benefit"),
    ("OtherBenefit", "Other Benefit or Overtime"),
    ("Honorarium", "Honorarium"),
    ("InsurancePaidByEmployer", "Insurance Paid by Employer"),
    ("Natura", "Benefits in Kind"),
    ("TantiemBonusThr", "Bonus, Gratification or THR"),
    ("PensionContributionJhtThtFee", "Pension or JHT/THT Contribution"),
    ("Zakat", "Zakat"),
]


class Bpa1RuleMapping(models.Model):
    _name = "l10n.id.bpa1.rule.mapping"
    _description = "Reviewed BPA1 Payroll Rule Mapping"
    _rec_name = "rule_code"
    _order = "employer_id, company_id, rule_code, id desc"
    _check_company_auto = True

    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    rule_code = fields.Char(required=True, index=True)
    mapping_type = fields.Selection(
        [("component", "Map to BPA1 Component"), ("exclude", "Explicitly Exclude")],
        required=True,
    )
    component = fields.Selection(COMPONENTS)
    amount_multiplier = fields.Selection(
        [("1", "Keep source sign"), ("-1", "Reverse source sign")],
        required=True,
        default="1",
    )
    exclusion_reason = fields.Text()
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")], readonly=True, default="draft"
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    reviewed_at = fields.Datetime(readonly=True)

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([
            dict(values, state="draft", reviewed_by_id=False, reviewed_at=False)
            for values in vals_list
        ])

    def write(self, values):
        if {"state", "reviewed_by_id", "reviewed_at"} & values.keys():
            raise UserError(
                self.env._("Use the review action to approve a BPA1 mapping.")
            )
        if any(mapping.state == "reviewed" for mapping in self):
            raise UserError(self.env._("Reviewed BPA1 rule mappings are immutable."))
        return super().write(values)

    @api.constrains("mapping_type", "component", "exclusion_reason")
    def _check_mapping(self):
        for mapping in self:
            if mapping.mapping_type == "component" and not mapping.component:
                raise ValidationError(
                    self.env._("Select a BPA1 component for a mapped payroll rule.")
                )
            if mapping.mapping_type == "exclude" and not (
                mapping.exclusion_reason or ""
            ).strip():
                raise ValidationError(
                    self.env._("Explain why an excluded payroll rule is outside BPA1.")
                )

    def action_review(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(self.env._("This BPA1 rule mapping was already reviewed."))
        self._check_mapping()
        return super().write({
            "state": "reviewed",
            "reviewed_by_id": self.env.uid,
            "reviewed_at": fields.Datetime.now(),
        })

    @api.ondelete(at_uninstall=False)
    def _unlink_except_draft(self):
        if any(mapping.state == "reviewed" for mapping in self):
            raise UserError(
                self.env._("Reviewed BPA1 rule mappings cannot be deleted.")
            )
