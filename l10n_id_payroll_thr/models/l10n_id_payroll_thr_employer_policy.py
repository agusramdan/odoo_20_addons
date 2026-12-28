from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_POLICY_WRITE_TOKEN = object()


class L10nIdPayrollThrEmployerPolicy(models.Model):
    _name = "l10n.id.payroll.thr.employer.policy"
    _description = "Reviewed THR Employer Policy"
    _order = "effective_from desc, id desc"

    name = fields.Char(required=True, index=True)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )
    contract_id = fields.Many2one(
        "hr.version",
        index=True,
        ondelete="restrict",
        help="Leave empty to apply this policy to every contract in the company.",
    )
    currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True, related_sudo=False
    )
    source_type = fields.Selection(
        [
            ("statutory_only", "Statutory Minimum Only"),
            ("employment_contract", "Employment Contract"),
            ("company_regulation", "Company Regulation"),
            ("collective_agreement", "Collective Agreement"),
            ("established_practice", "Established Practice"),
        ],
        required=True,
        default="statutory_only",
    )
    source_reference = fields.Char(
        string="Policy Evidence Reference",
        help="Clause, document identifier, or HR evidence reference.",
        copy=False,
    )
    version = fields.Char(required=True, default="1", copy=False)
    effective_from = fields.Date(required=True, index=True, copy=False)
    effective_to = fields.Date(index=True, copy=False)
    monthly_thr_amount = fields.Monetary(
        string="Full-Service THR Amount Under Policy",
        currency_field="currency_id",
        help=(
            "The full-service THR floor under this policy. Use zero for statutory "
            "minimum only."
        ),
    )
    active = fields.Boolean(default=True)
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        readonly=True,
        copy=False,
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    @api.constrains("company_id", "contract_id", "effective_from", "effective_to")
    def _check_company_contract_and_dates(self):
        for policy in self:
            if (
                policy.contract_id
                and policy.contract_id.company_id != policy.company_id
            ):
                raise ValidationError(
                    self.env._("The THR policy contract must belong to its company.")
                )
            if policy.effective_to and policy.effective_to < policy.effective_from:
                raise ValidationError(
                    self.env._(
                        "The THR policy end date cannot be before its start date."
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
                self.env._("Create a draft THR policy and review it explicitly.")
            )
        return vals_list

    def write(self, values):
        has_policy_token = (
            self.env.context.get("_l10n_id_thr_policy_write_token")
            is _POLICY_WRITE_TOKEN
        )
        if not has_policy_token and (
            {"state", "reviewed_by_id", "reviewed_at"}.intersection(values)
            or (
                set(values) - {"active"}
                and any(policy.state == "reviewed" for policy in self)
            )
        ):
            raise UserError(
                self.env._("Reviewed THR policies are frozen. Create a new version.")
            )
        return super().write(values)

    def action_review(self):
        for policy in self:
            if policy.state != "draft":
                raise UserError(
                    self.env._("Only a draft THR policy can be reviewed.")
                )
            if policy.monthly_thr_amount < 0:
                raise ValidationError(
                    self.env._("The full-service THR policy amount cannot be negative.")
                )
            if policy.source_type == "statutory_only":
                if policy.monthly_thr_amount:
                    raise ValidationError(
                        self.env._(
                            "Use zero for a policy that follows the statutory minimum."
                        )
                    )
            elif (
                policy.source_type == "employment_contract"
                and not policy.contract_id
            ):
                raise ValidationError(
                    self.env._(
                        "Select the contract that contains this THR policy."
                    )
                )
            elif not policy.source_reference or policy.monthly_thr_amount <= 0:
                raise ValidationError(
                    self.env._(
                        "A more-generous policy needs an evidence reference and a "
                        "positive full-service amount."
                    )
                )
            policy.with_context(
                _l10n_id_thr_policy_write_token=_POLICY_WRITE_TOKEN
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True

    @api.ondelete(at_uninstall=False)
    def _prevent_reviewed_policy_deletion(self):
        if any(policy.state == "reviewed" for policy in self):
            raise UserError(
                self.env._(
                    "Reviewed THR policies cannot be deleted. Archive them instead."
                )
            )
