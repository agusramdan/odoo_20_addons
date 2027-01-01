from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError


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
    name = fields.Char(compute="_compute_name")
    tax_id_state = fields.Selection(
        [
            ("not_reviewed", "Not Reviewed"),
            ("valid", "Valid NIK/NPWP"),
            ("no_valid_tax_id", "No Valid Tax ID"),
        ],
        string="Tax ID Review",
        default="not_reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_type = fields.Selection(
        [("nik", "NIK"), ("npwp", "NPWP")],
        string="Tax ID Type",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_number = fields.Char(
        string="NIK/NPWP",
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_source = fields.Char(
        string="Tax ID Evidence",
        groups="l10n_id_payroll.group_pph21_user",
    )
    former_employee_id = fields.Many2one(
        "hr.employee",
        string="Former Employee",
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
        check_company=False,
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
            ("pph26_nonmonthly_employee", "Use Non-Monthly Employee PPh 26 Route"),
            ("pph26_commissioner", "Use Commissioner or Supervisor PPh 26 Route"),
            ("pph26_bukan_pegawai", "Use Bukan Pegawai PPh 26 Route"),
            ("pph26_activity_participant", "Use Activity Participant PPh 26 Route"),
            ("pph26_periodic_pension", "Use Periodic Pension PPh 26 Route"),
            ("pph26_pension_withdrawal", "Use Pension Withdrawal PPh 26 Route"),
            ("pph26_former_employee", "Use Former Employee PPh 26 Route"),
            ("commissioner_monthly_ter", "Commissioner Monthly TER"),
            ("unsupported", "Unsupported Route"),
            ("bukan_pegawai_service_payment", "Bukan Pegawai Service Payment"),
            ("activity_participant", "Activity Participant"),
            ("periodic_pension", "Periodic Pension Payment"),
            ("pension_withdrawal", "Pension Benefit Withdrawal"),
            ("former_employee_irregular_payment", "Former Employee Irregular Payment"),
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

    @api.depends("partner_id.name", "employer_id.name", "tax_year")
    def _compute_name(self):
        for classification in self:
            classification.name = self.env._(
                "%(recipient)s - %(employer)s - %(year)s",
                recipient=classification.partner_id.display_name,
                employer=classification.employer_id.display_name,
                year=classification.tax_year,
            )

    @api.depends(
        "former_employee_id",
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
                elif (
                    classification.recipient_category == "non_permanent_employee"
                    and classification.payment_pattern
                    in supported_payment_patterns - {"monthly"}
                ):
                    classification.route_state = "pph26_nonmonthly_employee"
                    classification.block_reason = (
                        "Use the non-permanent employee payslip route for this "
                        "PPh 26 payment pattern."
                    )
                elif (
                    classification.recipient_category == "commissioner_supervisor"
                    and classification.payment_pattern == "irregular"
                ):
                    classification.route_state = "pph26_commissioner"
                    classification.block_reason = (
                        "Use the commissioner or supervisor payslip route for "
                        "irregular PPh 26 income."
                    )
                elif classification.recipient_category == "bukan_pegawai":
                    classification.route_state = "pph26_bukan_pegawai"
                    classification.block_reason = (
                        "Use a Bukan Pegawai service-payment record for PPh 26."
                    )
                elif classification.recipient_category == "activity_participant":
                    classification.route_state = "pph26_activity_participant"
                    classification.block_reason = (
                        "Use an activity-participant payment record for PPh 26."
                    )
                elif (
                    classification.recipient_category == "ongoing_pension_income"
                    and classification.payment_pattern == "monthly"
                ):
                    classification.route_state = "pph26_periodic_pension"
                    classification.block_reason = (
                        "Use the periodic pension payment workflow for PPh 26."
                    )
                elif (
                    classification.recipient_category
                    == "pension_benefit_withdrawal_during_employment"
                    and classification.payment_pattern == "one_time"
                ):
                    classification.route_state = "pph26_pension_withdrawal"
                    classification.block_reason = (
                        "Use the current-employee pension withdrawal workflow "
                        "for PPh 26."
                    )
                elif (
                    classification.recipient_category == "former_employee"
                    and classification.payment_pattern == "irregular"
                    and classification.former_employee_id
                ):
                    classification.route_state = "pph26_former_employee"
                    classification.block_reason = (
                        "Use a former-employee irregular payment record for PPh 26."
                    )
                else:
                    classification.route_state = "unsupported"
                    classification.block_reason = (
                        "This non-resident recipient category and payment pattern "
                        "has no supported PPh 26 route."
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
                classification._set_payment_route()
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

    def _get_route_state(self):
        self.ensure_one()
        # Recompute on use so new routes work on existing databases without -u.
        self._compute_route_state()
        return self.route_state

    def _set_payment_route(self):
        self.ensure_one()
        if self.recipient_category == "bukan_pegawai":
            self.route_state = "bukan_pegawai_service_payment"
            self.block_reason = (
                "Use a Bukan Pegawai service-payment record for the "
                "supported Article 17 route."
            )
        elif self.recipient_category == "activity_participant":
            self.route_state = "activity_participant"
            self.block_reason = (
                "Use an activity-participant payment record with documented "
                "activity and award evidence."
            )
        elif self.recipient_category == "ongoing_pension_income":
            if self.payment_pattern == "monthly":
                self.route_state = "periodic_pension"
                self.block_reason = (
                    "Use the periodic pension payment workflow for a reviewed "
                    "domestic-resident pensioner."
                )
            else:
                self.route_state = "unsupported"
                self.block_reason = (
                    "Periodic pension income is supported only for a monthly "
                    "payment pattern."
                )
        elif (
            self.recipient_category
            == "pension_benefit_withdrawal_during_employment"
        ):
            if self.payment_pattern == "one_time":
                self.route_state = "pension_withdrawal"
                self.block_reason = (
                    "Use the employee pension-benefit withdrawal workflow with "
                    "the full withdrawal gross."
                )
            else:
                self.route_state = "unsupported"
                self.block_reason = (
                    "A pension-benefit withdrawal is supported only as a "
                    "one-time payment."
                )
        elif self.recipient_category == "former_employee":
            if self.payment_pattern == "irregular" and self.former_employee_id:
                self.route_state = "former_employee_irregular_payment"
                self.block_reason = (
                    "Use a former-employee irregular payment record. "
                    "Monthly TER is not supported for former employees."
                )
            else:
                self.route_state = "needs_review"
                if not self.former_employee_id:
                    self.block_reason = (
                        "Record the former employee identity before withholding."
                    )
                else:
                    self.block_reason = (
                        "Monthly TER is not supported for former employees; "
                        "review an explicitly supported irregular payment."
                    )
        else:
            self.route_state = "unsupported"
            self.block_reason = (
                "Withholding for this recipient category is not supported yet."
            )

    def _get_pph26_result_values(self, payment_date, gross_amount, currency):
        self.ensure_one()
        payment_date = fields.Date.to_date(payment_date)
        gross_amount = currency.round(gross_amount)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 26 payment date before calculating withholding."
                )
            )
        if self.residency_scope != "non_resident":
            raise UserError(
                self.env._("PPh 26 requires an explicitly classified non-resident.")
            )
        if not (self.residency_source or "").strip():
            raise UserError(
                self.env._("Record tax residency evidence before calculating PPh 26.")
            )
        rate_percent = 20.0
        withholding_amount = currency.round(gross_amount * rate_percent / 100)
        return {
            "calculation_method": "pph26",
            "taxable_base": gross_amount,
            "tax_id_multiplier": 1.0,
            "statutory_version_id": False,
            "statutory_version_code": False,
            "tax_amount_before_multiplier": withholding_amount,
            "withholding_amount": withholding_amount,
            "result_amount": -withholding_amount,
            "legal_basis_snapshot": (
                "PMK 168/2023 Article 14; final PPh 26 on gross at 20% under "
                "domestic law."
            ),
        }

    @api.constrains("tax_year")
    def _check_tax_year(self):
        for classification in self:
            if not 1900 <= classification.tax_year <= 9999:
                raise ValidationError(
                    self.env._("The PPh 21 tax year must be a valid calendar year.")
                )

    @api.constrains("tax_id_state", "tax_id_type", "tax_id_number")
    def _check_tax_id_review(self):
        for classification in self:
            has_tax_id_type = bool(classification.tax_id_type)
            has_tax_id_number = bool(
                classification.tax_id_number
                and classification.tax_id_number.strip()
            )
            if classification.tax_id_state == "valid" and not (
                has_tax_id_type and has_tax_id_number
            ):
                raise ValidationError(
                    self.env._(
                        "A valid recipient tax ID review requires its type and "
                        "number."
                    )
                )
            if classification.tax_id_state in ("not_reviewed", "no_valid_tax_id") and (
                has_tax_id_type or has_tax_id_number
            ):
                raise ValidationError(
                    self.env._(
                        "Clear the recipient tax ID type and number unless the "
                        "review state is valid."
                    )
                )

    def write(self, values):
        # The stored payment recipient and employer follow this classification.
        identity_fields = {"partner_id", "employer_id"}.intersection(values)
        if identity_fields:
            changed = self.filtered(
                lambda record: any(
                    record[key].id != values[key] for key in identity_fields
                )
            )
            # A hidden branch payment must also keep its confirmed identity.
            if changed and self.env[
                "l10n.id.payroll.pph21.former.employee.payment"
            ].sudo().search_count(
                [("classification_id", "in", changed.ids), ("state", "=", "confirmed")],
                limit=1,
            ):
                raise UserError(
                    self.env._(
                        "A confirmed former-employee payment fixes the recipient "
                        "and employer of its classification."
                    )
                )
        return super().write(values)
