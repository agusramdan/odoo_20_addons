from odoo import api, fields, models
from odoo.exceptions import UserError


_PPH26_SNAPSHOT_CREATE_TOKEN = object()


class L10nIdPayrollPph26CalculationSnapshot(models.Model):
    _name = "l10n.id.payroll.pph26.calculation.snapshot"
    _description = "Confirmed PPh 26 Calculation Snapshot"
    _order = "tax_period desc, id desc"

    payslip_id = fields.Many2one(
        "payroll.payslip",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_id = fields.Many2one(
        "hr.employee",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_profile_id = fields.Many2one(
        "l10n.id.payroll.pph21.employee.profile",
        required=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employer_npwp = fields.Char(
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    paying_company_id = fields.Many2one(
        "res.company",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    nitku = fields.Char(required=True, groups="l10n_id_payroll.group_pph21_user")
    payment_date = fields.Date(
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_period = fields.Date(
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_year = fields.Integer(
        required=True,
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    employee_category = fields.Selection(
        [
            ("permanent", "Permanent"),
            ("non_permanent", "Non-Permanent"),
        ],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_category = fields.Selection(
        [
            ("permanent_employee", "Permanent Employee"),
            ("non_permanent_employee", "Non-Permanent Employee"),
        ],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_method = fields.Selection(
        [("monthly", "Monthly")],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    payment_method_source = fields.Char(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    calculation_method = fields.Selection(
        [("pph26", "PPh 26 Gross Withholding")],
        required=True,
        default="pph26",
        groups="l10n_id_payroll.group_pph21_user",
    )
    residency_scope = fields.Selection(
        [("non_resident", "Non-Resident Individual")],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    residency_source = fields.Char(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    residency_country_id = fields.Many2one(
        "res.country",
        required=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_category_source = fields.Char(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_classification_residency_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_classification_category_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_classification_payment_pattern = fields.Selection(
        [("monthly", "Monthly")],
        groups="l10n_id_payroll.group_pph21_user",
    )
    recipient_classification_payment_pattern_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treatment = fields.Selection(
        [
            ("domestic_law", "Domestic Law (20%)"),
            ("treaty", "Tax Treaty Rate"),
        ],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    legal_basis = fields.Char(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_rate_percent = fields.Float(
        required=True,
        digits=(16, 4),
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_article = fields.Char(
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_document_type = fields.Selection(
        [
            ("form_dgt", "Form DGT"),
            ("skd_wpln", "SKD WPLN"),
        ],
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_document_reference = fields.Char(
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_valid_from = fields.Date(
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_valid_to = fields.Date(
        groups="l10n_id_payroll.group_pph21_user",
    )
    pph26_treaty_eligibility_reviewed = fields.Boolean(
        groups="l10n_id_payroll.group_pph21_user",
    )
    taxable_gross = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    withholding_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    result_amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    source_line_ids = fields.One2many(
        "l10n.id.payroll.pph26.calculation.snapshot.line",
        "snapshot_id",
        string="Source Payroll Lines",
        groups="l10n_id_payroll.group_pph21_user",
    )
    currency_id = fields.Many2one(
        related="payslip_id.company_id.currency_id",
        readonly=True,
    )
    created_by_id = fields.Many2one(
        "res.users",
        required=True,
        readonly=True,
        ondelete="restrict",
        groups="l10n_id_payroll.group_pph21_user",
    )
    confirmed_at = fields.Datetime(
        required=True,
        readonly=True,
        groups="l10n_id_payroll.group_pph21_user",
    )

    _one_snapshot_per_payslip = models.UniqueIndex(
        "(payslip_id)",
        "A payslip can have only one PPh 26 calculation snapshot.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph26_snapshot_create_token")
            is not _PPH26_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 26 snapshots can only be created by confirming a payslip."
                )
            )
        return super().create(vals_list)

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        payslip_ids = {
            values.get("payslip_id")
            for values in vals_list
            if values.get("payslip_id")
        }
        payslips = self.env["payroll.payslip"].browse(payslip_ids)
        payslips.check_access("read")
        if any(payslip.state != "done" for payslip in payslips):
            raise UserError(
                self.env._(
                    "A PPh 26 snapshot can only be created for a confirmed payslip."
                )
            )
        for values in vals_list:
            payment_date = fields.Date.to_date(values.get("payment_date"))
            if (
                values.get("residency_scope") != "non_resident"
                or values.get("payment_method") != "monthly"
                or not payment_date
                or payment_date.year != values.get("tax_year")
            ):
                raise UserError(
                    self.env._(
                        "A PPh 26 snapshot requires a non-resident monthly payment "
                        "with a matching tax year."
                    )
                )
            treatment = values.get("pph26_treatment")
            rate = values.get("pph26_rate_percent")
            if treatment == "domestic_law" and rate != 20:
                raise UserError(
                    self.env._(
                        "Domestic-law PPh 26 snapshots must use the 20 percent rate."
                    )
                )
            if treatment == "treaty":
                valid_from = fields.Date.to_date(
                    values.get("pph26_treaty_valid_from")
                )
                valid_to = fields.Date.to_date(values.get("pph26_treaty_valid_to"))
                if (
                    not values.get("pph26_treaty_article")
                    or not values.get("pph26_treaty_document_type")
                    or not values.get("pph26_treaty_document_reference")
                    or not values.get("pph26_treaty_eligibility_reviewed")
                    or not valid_from
                    or not valid_to
                    or valid_from > payment_date
                    or payment_date > valid_to
                    or valid_from > valid_to
                    or rate is None
                    or rate is False
                    or not 0 <= rate <= 20
                ):
                    raise UserError(
                        self.env._(
                            "A PPh 26 treaty snapshot requires reviewed, valid "
                            "treaty eligibility evidence."
                        )
                    )
        return vals_list

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 26 calculation snapshots are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 26 calculation snapshots cannot be deleted.")
        )


class L10nIdPayrollPph26CalculationSnapshotLine(models.Model):
    _name = "l10n.id.payroll.pph26.calculation.snapshot.line"
    _description = "PPh 26 Snapshot Source Payroll Line"
    _order = "sequence, id"

    snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph26.calculation.snapshot",
        required=True,
        ondelete="restrict",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    contract_id = fields.Many2one(
        "hr.version",
        ondelete="set null",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    salary_rule_id = fields.Many2one(
        "payroll.salary.rule",
        ondelete="set null",
        index=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    rule_code = fields.Char(required=True, groups="l10n_id_payroll.group_pph21_user")
    rule_name = fields.Char(required=True, groups="l10n_id_payroll.group_pph21_user")
    classification = fields.Selection(
        [
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
            ("permitted_deduction", "Legally Permitted Deduction"),
            ("outside_pph21", "Outside PPh 21"),
        ],
        groups="l10n_id_payroll.group_pph21_user",
    )
    amount = fields.Monetary(
        required=True,
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    sequence = fields.Integer(
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    currency_id = fields.Many2one(
        related="snapshot_id.currency_id",
        readonly=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph26_snapshot_create_token")
            is not _PPH26_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 26 snapshot source lines can only be created at payslip "
                    "confirmation."
                )
            )
        return super().create(vals_list)

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 26 snapshot source lines are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 26 snapshot source lines cannot be deleted.")
        )
