from odoo import api, fields, models
from odoo.exceptions import UserError

_PPH21_SNAPSHOT_CREATE_TOKEN = object()


class L10nIdPayrollPph21CalculationSnapshot(models.Model):
    _name = "l10n.id.payroll.pph21.calculation.snapshot"
    _description = "Confirmed PPh 21 Calculation Snapshot"
    _order = "tax_period desc, id desc"

    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )
    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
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
    employer_npwp = fields.Char(required=True, index=True)
    paying_company_id = fields.Many2one(
        "res.company", required=True, ondelete="restrict", index=True
    )
    nitku = fields.Char(required=True)
    payment_date = fields.Date(required=True, index=True)
    tax_period = fields.Date(required=True, index=True)
    tax_year = fields.Integer(required=True, index=True)
    tax_subject_start_date = fields.Date(required=True, index=True)
    tax_subject_end_date = fields.Date(required=True, index=True)
    employee_category = fields.Selection(
        [("permanent", "Permanent"), ("non_permanent", "Non-Permanent")],
    )
    payment_method = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("unit", "By Unit"),
            ("job_completion", "By Job Completion"),
        ],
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
        groups="l10n_id_payroll.group_pph21_user",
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
        groups="l10n_id_payroll.group_pph21_user",
    )
    residency_scope = fields.Selection(
        [
            ("domestic_resident", "Domestic Resident Individual"),
            ("non_resident", "Non-Resident Individual"),
        ],
        groups="l10n_id_payroll.group_pph21_user",
    )
    residency_source = fields.Char(groups="l10n_id_payroll.group_pph21_user")
    recipient_category_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user"
    )
    payment_method_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user"
    )
    payment_pattern_source = fields.Char(
        groups="l10n_id_payroll.group_pph21_user"
    )
    ptkp_code = fields.Char(required=True)
    ptkp_amount = fields.Monetary(required=True, currency_field="currency_id")
    tax_id_state = fields.Selection(
        [("valid", "Valid NIK/NPWP"), ("no_valid_tax_id", "No Valid Tax ID")],
        required=True,
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_type = fields.Selection(
        [("nik", "NIK"), ("npwp", "NPWP")],
        groups="l10n_id_payroll.group_pph21_user",
    )
    tax_id_number = fields.Char(groups="l10n_id_payroll.group_pph21_user")
    bp21_recipient_nitku = fields.Char(
        string="BP21 Recipient NITKU",
        groups="l10n_id_payroll.group_pph21_user",
    )
    bp21_recipient_nitku_source = fields.Char(
        string="BP21 Recipient NITKU Source Record",
        groups="l10n_id_payroll.group_pph21_user",
    )
    bp21_recipient_nitku_reviewed = fields.Boolean(
        string="BP21 Recipient NITKU Reviewed",
        groups="l10n_id_payroll.group_pph21_user",
    )
    statutory_version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version", required=True, ondelete="restrict"
    )
    statutory_version_code = fields.Char(required=True)
    ter_category = fields.Selection(
        [("a", "A"), ("b", "B"), ("c", "C"), ("daily", "Daily")], required=True
    )
    ter_rate_percent = fields.Float(required=True, digits=(16, 4))
    calculation_method = fields.Selection(
        [
            ("monthly_ter", "Monthly TER"),
            ("daily_ter", "Daily TER"),
            ("article17_half", "Article 17 on Half Payment Gross"),
            ("final_reconciliation", "Final Period Reconciliation"),
        ],
        required=True,
    )
    taxable_gross = fields.Monetary(required=True, currency_field="currency_id")
    taxable_base = fields.Monetary(required=True, currency_field="currency_id")
    taxable_amount = fields.Monetary(currency_field="currency_id")
    tax_amount_before_multiplier = fields.Monetary(
        required=True, currency_field="currency_id"
    )
    withholding_multiplier = fields.Float(required=True, digits=(4, 2))
    withholding_amount = fields.Monetary(required=True, currency_field="currency_id")
    result_amount = fields.Monetary(required=True, currency_field="currency_id")
    tax_subject_months = fields.Integer()
    annualization_factor = fields.Float(digits=(16, 8))
    annualized_net_income = fields.Monetary(currency_field="currency_id")
    annual_taxable_gross = fields.Monetary(currency_field="currency_id")
    annual_permitted_deduction = fields.Monetary(currency_field="currency_id")
    annual_net_income = fields.Monetary(currency_field="currency_id")
    prior_withholding_amount = fields.Monetary(currency_field="currency_id")
    prior_employer_net_income_amount = fields.Monetary(
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    prior_employer_withholding_amount = fields.Monetary(
        currency_field="currency_id",
        groups="l10n_id_payroll.group_pph21_user",
    )
    prior_employer_certificate_ids = fields.One2many(
        "l10n.id.payroll.pph21.calculation.snapshot.certificate",
        "snapshot_id",
        string="Prior-Employer Certificates",
        groups="l10n_id_payroll.group_pph21_user",
    )
    recalculation_of_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot",
        string="Recalculated From Snapshot",
        readonly=True,
        ondelete="restrict",
        index=True,
    )
    recalculation_reason = fields.Char(string="Recalculation Reason", readonly=True)
    source_line_ids = fields.One2many(
        "l10n.id.payroll.pph21.calculation.snapshot.line",
        "snapshot_id",
        string="Source Results",
    )
    currency_id = fields.Many2one(
        related="payslip_id.company_id.currency_id", readonly=True
    )
    created_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, ondelete="restrict"
    )
    confirmed_at = fields.Datetime(required=True, readonly=True)

    _one_snapshot_per_payslip = models.UniqueIndex(
        "(payslip_id)",
        "A payslip can have only one confirmed PPh 21 calculation snapshot.",
    )

    @api.model_create_multi
    def create(self, vals_list):
        if (
            self.env.context.get("l10n_id_pph21_snapshot_create_token")
            is not _PPH21_SNAPSHOT_CREATE_TOKEN
        ):
            raise UserError(
                self.env._(
                    "PPh 21 snapshots can only be created by confirming a payslip."
                )
            )
        return super().create(vals_list)

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(
            not values.get("employee_category")
            or not values.get("payment_method")
            or not values.get("recipient_category")
            or not values.get("residency_scope")
            for values in vals_list
        ):
            raise UserError(
                self.env._(
                    "A new PPh 21 snapshot must include the recipient classification, "
                    "residency, and payment method."
                )
            )
        for values in vals_list:
            if values.get("recipient_category") == "commissioner_supervisor" and (
                values.get("payment_method") != "monthly"
                or values.get("calculation_method") != "monthly_ter"
                or values.get("payment_pattern") != "irregular"
                or not (values.get("residency_source") or "").strip()
                or not (values.get("recipient_category_source") or "").strip()
                or not (values.get("payment_pattern_source") or "").strip()
                or not (values.get("payment_method_source") or "").strip()
            ):
                raise UserError(
                    self.env._(
                        "A commissioner snapshot requires reviewed residency, "
                        "category, irregular payment evidence, and monthly TER "
                        "evidence."
                    )
                )
        payslip_ids = {
            values.get("payslip_id") for values in vals_list if values.get("payslip_id")
        }
        payslips = self.env["payroll.payslip"].browse(payslip_ids)
        payslips.check_access("read")
        if any(payslip.state != "done" for payslip in payslips):
            raise UserError(
                self.env._(
                    "A PPh 21 snapshot can only be created for a confirmed payslip."
                )
            )
        for values in vals_list:
            source_snapshot_id = values.get("recalculation_of_snapshot_id")
            reason = (values.get("recalculation_reason") or "").strip()
            if bool(source_snapshot_id) != bool(reason):
                raise UserError(
                    self.env._(
                        "A replacement PPh 21 calculation must include its original "
                        "snapshot and reason."
                    )
                )
            if source_snapshot_id:
                source_snapshot = self.browse(source_snapshot_id)
                source_snapshot.check_access("read")
                if source_snapshot.employee_id.id != values.get("employee_id"):
                    raise UserError(
                        self.env._(
                            "A PPh 21 replacement must keep the original employee "
                            "identity."
                        )
                    )
                if source_snapshot.employer_id.id != values.get("employer_id"):
                    raise UserError(
                        self.env._(
                            "A PPh 21 replacement must keep the original withholding "
                            "employer profile."
                        )
                    )
        return vals_list

    def write(self, values):
        raise UserError(
            self.env._("Confirmed PPh 21 calculation snapshots are immutable.")
        )

    def unlink(self):
        raise UserError(
            self.env._("Confirmed PPh 21 calculation snapshots cannot be deleted.")
        )
