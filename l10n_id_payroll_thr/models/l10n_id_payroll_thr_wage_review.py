from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_REVIEW_WRITE_TOKEN = object()


class L10nIdPayrollThrWageReview(models.Model):
    _name = "l10n.id.payroll.thr.wage.review"
    _description = "Reviewed Monthly THR Wage Basis"
    _order = "id desc"

    name = fields.Char(compute="_compute_name")
    employee_id = fields.Many2one(
        "hr.employee", required=True, index=True, ondelete="restrict"
    )
    contract_id = fields.Many2one(
        "hr.version", required=True, index=True, ondelete="restrict"
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )
    currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True, related_sudo=False
    )
    wage_basis_method = fields.Selection(
        [
            ("monthly_without_allowances", "Monthly Wages Without Allowances"),
            ("basic_plus_fixed_allowances", "Basic Wages Plus Fixed Allowances"),
        ],
        required=True,
        default="monthly_without_allowances",
    )
    included_fixed_allowance_ids = fields.Many2many(
        "l10n.id.payroll.fixed.allowance",
        relation="l10n_id_thr_wage_review_fixed_allowance_rel",
        column1="wage_review_id",
        column2="fixed_allowance_id",
        string="Fixed Allowance Components Included",
        groups="hr.group_hr_manager",
        copy=False,
    )
    fixed_allowance_mapping_reviewed = fields.Boolean(
        string="I reviewed the fixed allowance mapping",
        groups="hr.group_hr_manager",
        copy=False,
    )
    monthly_wage = fields.Monetary(
        string="Reviewed Monthly Wage Basis",
        currency_field="currency_id",
        readonly=True,
        copy=False,
    )
    source_values = fields.Json(readonly=True, copy=False)
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        readonly=True,
        copy=False,
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    @api.depends("employee_id", "contract_id", "monthly_wage")
    def _compute_name(self):
        for review in self:
            review.name = self.env._(
                "%(employee)s · %(wage)s monthly THR basis",
                employee=review.employee_id.name or "New",
                wage=review.monthly_wage,
            )

    @api.constrains(
        "employee_id",
        "contract_id",
        "company_id",
        "included_fixed_allowance_ids",
    )
    def _check_employee_contract_company(self):
        for review in self:
            if (
                review.contract_id.employee_id != review.employee_id
                or review.contract_id.company_id != review.company_id
                or (
                    review.employee_id.company_id
                    and review.employee_id.company_id != review.company_id
                )
            ):
                raise ValidationError(
                    self.env._(
                        "The contract and employee must belong to the review company."
                    )
                )
            if (
                review.env.user.has_group("hr.group_hr_manager")
                and review.included_fixed_allowance_ids
                and review.included_fixed_allowance_ids.version_id
                != review.contract_id
            ):
                raise ValidationError(
                    self.env._(
                        "Fixed allowance components must belong to the reviewed "
                        "contract."
                    )
                )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(
            values.get("state") != "draft"
            or values.get("reviewed_by_id")
            or values.get("reviewed_at")
            or values.get("monthly_wage")
            or values.get("source_values")
            for values in vals_list
        ):
            raise UserError(
                self.env._("Create a draft wage basis and review it explicitly.")
            )
        return vals_list

    def write(self, values):
        has_review_token = (
            self.env.context.get("_l10n_id_thr_review_write_token")
            is _REVIEW_WRITE_TOKEN
        )
        protected_fields = {
            "state",
            "reviewed_by_id",
            "reviewed_at",
            "monthly_wage",
            "source_values",
        }
        if not has_review_token and (
            protected_fields.intersection(values)
            or any(review.state == "reviewed" for review in self)
        ):
            raise UserError(
                self.env._(
                    "Reviewed THR wage bases are frozen. Create a new review."
                )
            )
        return super().write(values)

    def _l10n_id_thr_source_values(self):
        self.ensure_one()
        contract = self.contract_id
        basic_wage = contract.wage
        if basic_wage <= 0:
            raise ValidationError(
                self.env._("The contract must have a basic wage greater than zero.")
            )
        if self.wage_basis_method == "monthly_without_allowances":
            if (
                self.env.user.has_group("hr.group_hr_manager")
                and self.included_fixed_allowance_ids
            ):
                raise UserError(
                    self.env._(
                        "Remove fixed allowance mappings from the wages-without-"
                        "allowances method."
                    )
                )
            fixed_allowances = []
            monthly_wage = basic_wage
        else:
            if not self.env.user.has_group("hr.group_hr_manager"):
                raise UserError(
                    self.env._(
                        "An HR Manager must review fixed allowance components."
                    )
                )
            if not self.fixed_allowance_mapping_reviewed:
                raise UserError(
                    self.env._(
                        "Review and confirm which fixed allowance components form "
                        "the THR wage basis."
                    )
                )
            contract_allowances = contract.l10n_id_fixed_allowance_ids
            if any(
                allowance.monthly_amount < 0
                for allowance in self.included_fixed_allowance_ids
            ):
                raise ValidationError(
                    self.env._(
                        "Correct negative fixed allowance amounts before reviewing "
                        "the THR basis."
                    )
                )
            if self.included_fixed_allowance_ids - contract_allowances:
                raise ValidationError(
                    self.env._(
                        "Only fixed allowances from the reviewed contract can be "
                        "included."
                    )
                )
            selected_allowances = self.included_fixed_allowance_ids
            fixed_allowances = [
                {
                    "id": allowance.id,
                    "name": allowance.name,
                    "amount_type": allowance.amount_type,
                    "amount": allowance.amount,
                    "percentage": allowance.percentage,
                    "monthly_amount": allowance.monthly_amount,
                    "included": allowance in selected_allowances,
                }
                for allowance in contract_allowances
            ]
            monthly_wage = basic_wage + sum(
                selected_allowances.mapped("monthly_amount")
            )
        currency = self.company_id.currency_id
        monthly_wage = currency.round(monthly_wage)
        source_values = {
            "method": self.wage_basis_method,
            "contract_version_id": contract.id,
            "contract_date_start": (
                fields.Date.to_string(contract.contract_date_start)
                if contract.contract_date_start
                else False
            ),
            "contract_date_end": (
                fields.Date.to_string(contract.contract_date_end)
                if contract.contract_date_end
                else False
            ),
            "basic_wage": basic_wage,
            "fixed_allowances": fixed_allowances,
            "monthly_wage": monthly_wage,
            "currency": currency.name,
        }
        return monthly_wage, source_values

    def action_review(self):
        for review in self:
            if review.state != "draft":
                raise UserError(
                    self.env._("Only a draft THR wage basis can be reviewed.")
                )
            monthly_wage, source_values = review._l10n_id_thr_source_values()
            if monthly_wage <= 0:
                raise ValidationError(
                    self.env._(
                        "The reviewed monthly THR wage basis must be greater than zero."
                    )
                )
            review.with_context(
                _l10n_id_thr_review_write_token=_REVIEW_WRITE_TOKEN
            ).write(
                {
                    "monthly_wage": monthly_wage,
                    "source_values": source_values,
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True
