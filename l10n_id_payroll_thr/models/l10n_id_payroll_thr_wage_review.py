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
    monthly_wage = fields.Monetary(
        string="Reviewed Monthly Wage Basis",
        required=True,
        currency_field="currency_id",
    )
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        index=True,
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

    @api.constrains("employee_id", "contract_id", "company_id")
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

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(
            values.get("state") != "draft"
            or values.get("reviewed_by_id")
            or values.get("reviewed_at")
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
        if not has_review_token and (
            {"state", "reviewed_by_id", "reviewed_at"}.intersection(values)
            or any(review.state == "reviewed" for review in self)
        ):
            raise UserError(
                self.env._(
                    "Reviewed THR wage bases are frozen. Create a new review."
                )
            )
        return super().write(values)

    def action_review(self):
        for review in self:
            if review.state != "draft":
                raise UserError(
                    self.env._("Only a draft THR wage basis can be reviewed.")
                )
            if review.monthly_wage <= 0:
                raise ValidationError(
                    self.env._("Enter a monthly THR wage basis greater than zero.")
                )
            review.with_context(
                _l10n_id_thr_review_write_token=_REVIEW_WRITE_TOKEN
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True
