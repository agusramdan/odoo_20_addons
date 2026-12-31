from odoo import api, fields, models
from odoo.exceptions import ValidationError


class L10nIdPayrollPph21RecipientClassification(models.Model):
    _name = "l10n.id.payroll.pph21.recipient.classification"
    _description = "PPh 21 Recipient Classification"
    _order = "tax_year desc, partner_id, id"

    partner_id = fields.Many2one(
        "res.partner",
        string="Recipient",
        required=True,
        ondelete="restrict",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_year = fields.Integer(required=True, index=True)
    residency_scope = fields.Selection(
        [
            ("domestic_resident", "Domestic Resident Individual"),
            ("non_resident", "Non-Resident Individual"),
        ],
        string="Tax Residency",
        help="Record tax residency explicitly. Never infer it from nationality.",
    )
    recipient_category = fields.Selection(
        [
            ("permanent_employee", "Permanent Employee"),
            ("non_permanent_employee", "Non-Permanent Employee"),
            ("commissioner_supervisor", "Commissioner or Supervisor"),
            ("bukan_pegawai", "Bukan Pegawai"),
            ("activity_participant", "Activity Participant"),
            ("ongoing_pension_income", "Ongoing Pension Income"),
            (
                "pension_benefit_withdrawal_during_employment",
                "Pension Benefit Withdrawal During Employment",
            ),
            ("former_employee", "Former Employee"),
        ],
        string="Recipient Category",
    )
    payment_pattern = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("unit", "By Unit"),
            ("job_completion", "By Job Completion"),
            ("one_time", "One-Time Payment"),
            ("irregular", "Irregular"),
        ],
        string="Payment Pattern",
        help="Payment pattern is separate from recipient category and tax method.",
    )
    residency_source = fields.Char(
        string="Tax Residency Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_category_source = fields.Char(
        string="Recipient Category Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_pattern_source = fields.Char(
        string="Payment Pattern Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    review_state = fields.Selection(
        [
            ("needs_review", "Needs Review"),
            ("reviewed", "Reviewed"),
        ],
        compute="_compute_route_state",
        store=True,
    )
    route_state = fields.Selection(
        [
            ("needs_review", "Needs Review"),
            ("employee_profile", "Use Employee PPh 21 Profile"),
            ("pph26_monthly", "Use Monthly PPh 26 Employee Route"),
            ("commissioner_monthly_ter", "Commissioner Monthly TER"),
            ("unsupported", "Unsupported Route"),
        ],
        compute="_compute_route_state",
        store=True,
    )
    block_reason = fields.Char(compute="_compute_route_state", store=True)

    _unique_recipient_year = models.Constraint(
        "UNIQUE(partner_id, company_id, employer_id, tax_year)",
        "A recipient can have only one PPh 21 classification per employer "
        "and tax year.",
    )
    _valid_tax_year = models.Constraint(
        "CHECK (tax_year >= 1900 AND tax_year <= 9999)",
        "The PPh 21 tax year must be a valid calendar year.",
    )

    @api.depends(
        "residency_scope",
        "recipient_category",
        "payment_pattern",
        "residency_source",
        "recipient_category_source",
        "payment_pattern_source",
    )
    def _compute_route_state(self):
        employee_categories = {
            "permanent_employee",
            "non_permanent_employee",
        }
        supported_payment_patterns = {
            "monthly",
            "daily",
            "weekly",
            "unit",
            "job_completion",
        }
        for classification in self:
            evidence_complete = all(
                (
                    (classification.residency_source or "").strip(),
                    (classification.recipient_category_source or "").strip(),
                    (classification.payment_pattern_source or "").strip(),
                )
            )
            classification.review_state = (
                "reviewed"
                if (
                    classification.residency_scope
                    and classification.recipient_category
                    and classification.payment_pattern
                    and evidence_complete
                )
                else "needs_review"
            )
            if classification.review_state != "reviewed":
                classification.route_state = "needs_review"
                classification.block_reason = (
                    "Record tax residency, recipient category, payment pattern, "
                    "and evidence sources before calculating withholding."
                )
            elif classification.residency_scope == "non_resident":
                if (
                    classification.recipient_category in employee_categories
                    and classification.payment_pattern == "monthly"
                ):
                    classification.route_state = "pph26_monthly"
                    classification.block_reason = (
                        "Use the employee PPh 26 profile and monthly payment method."
                    )
                else:
                    classification.route_state = "unsupported"
                    classification.block_reason = (
                        "PPh 26 supports monthly payments to permanent or "
                        "non-permanent employees only."
                    )
            elif classification.residency_scope != "domestic_resident":
                classification.route_state = "unsupported"
                classification.block_reason = (
                    "Non-resident withholding is not supported by this payroll route."
                )
            elif (
                classification.recipient_category == "commissioner_supervisor"
                and classification.payment_pattern == "irregular"
            ):
                classification.route_state = "commissioner_monthly_ter"
                classification.block_reason = (
                    "Use monthly TER for irregular commissioner or supervisor income."
                )
            elif classification.recipient_category == "commissioner_supervisor":
                classification.route_state = "unsupported"
                classification.block_reason = (
                    "Commissioner or supervisor income is supported only for an "
                    "irregular payment pattern."
                )
            elif classification.recipient_category not in employee_categories:
                classification.route_state = "unsupported"
                classification.block_reason = (
                    "Withholding for this recipient category is not supported yet."
                )
            elif classification.payment_pattern not in supported_payment_patterns:
                classification.route_state = "unsupported"
                classification.block_reason = (
                    "This payment pattern has no supported employee withholding route."
                )
            else:
                classification.route_state = "employee_profile"
                classification.block_reason = (
                    "Use the employee PPh 21 profile and payslip payment method "
                    "for the existing employee route."
                )

    @api.constrains("tax_year")
    def _check_tax_year(self):
        for classification in self:
            if not 1900 <= classification.tax_year <= 9999:
                raise ValidationError(
                    self.env._("The PPh 21 tax year must be a valid calendar year.")
                )


class ResPartner(models.Model):
    _inherit = "res.partner"

    l10n_id_pph21_recipient_classification_ids = fields.One2many(
        "l10n.id.payroll.pph21.recipient.classification",
        "partner_id",
        string="PPh 21 Recipient Classifications",
        groups="l10n_id_payroll.group_pph21_user",
    )
