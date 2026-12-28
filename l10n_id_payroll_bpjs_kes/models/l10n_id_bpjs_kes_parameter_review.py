from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .bpjs_helpers import _bpjs_decimal


class L10nIdBpjsKesParameterReview(models.Model):
    _name = "l10n.id.bpjs.kes.parameter.review"
    _description = "BPJS Kesehatan Contribution Parameter Review"
    _order = "id desc"

    payslip_id = fields.Many2one(
        "payroll.payslip", required=True, ondelete="restrict", index=True
    )
    employee_id = fields.Many2one(
        related="payslip_id.employee_id", related_sudo=False, readonly=True
    )
    company_id = fields.Many2one(
        related="payslip_id.company_id", related_sudo=False, readonly=True, index=True
    )
    contribution_month = fields.Date(
        related="payslip_id.date_from", related_sudo=False, readonly=True, index=True
    )
    currency_id = fields.Many2one(
        related="payslip_id.company_id.currency_id", related_sudo=False, readonly=True
    )
    month_review_id = fields.Many2one(
        "l10n.id.bpjs.kes.month.review",
        string="HR Contribution Month Review",
        ondelete="restrict",
    )
    parameter_id = fields.Many2one(
        "l10n.id.bpjs.kes.parameter", required=True, ondelete="restrict"
    )
    floor_version_id = fields.Many2one(
        "hr.version",
        string="Workplace Floor Source Version",
        required=True,
        ondelete="restrict",
    )
    floor_policy_id = fields.Many2one(
        "l10n.id.bpjs.kes.floor.policy", required=True, ondelete="restrict"
    )
    minimum_wage_id = fields.Many2one(
        "l10n.id.payroll.minimum.wage", string="Regional Minimum Wage"
    )
    employee_rate = fields.Float(readonly=True)
    employer_rate = fields.Float(readonly=True)
    additional_family_rate = fields.Float(readonly=True)
    wage_ceiling = fields.Monetary(currency_field="currency_id", readonly=True)
    floor_amount = fields.Monetary(currency_field="currency_id", readonly=True)
    reason = fields.Text(required=True)
    reviewed_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, default=lambda self: self.env.user
    )
    reviewed_at = fields.Datetime(
        required=True, readonly=True, default=lambda self: self.env.cr.now()
    )

    def _prepare_create_values(self, vals_list):  # noqa: C901
        vals_list = super()._prepare_create_values(vals_list)
        if not self.env.user.has_group("payroll.group_payroll_manager"):
            raise AccessError(
                self.env._(
                    "Only Payroll Managers can record a BPJS contribution parameter "
                    "review."
                )
            )
        payslip_model = self.env["payroll.payslip"]
        floor_version_model = self.env["hr.version"]
        parameter_model = self.env["l10n.id.bpjs.kes.parameter"]
        floor_policy_model = self.env["l10n.id.bpjs.kes.floor.policy"]
        month_review_model = self.env["l10n.id.bpjs.kes.month.review"]
        minimum_wage_model = self.env["l10n.id.payroll.minimum.wage"]
        payslips_by_id = {
            payslip.id: payslip
            for payslip in payslip_model.browse(
                [
                    values["payslip_id"]
                    for values in vals_list
                    if values.get("payslip_id")
                ]
            ).exists()
        }
        floor_versions_by_id = {
            version.id: version
            for version in floor_version_model.browse(
                [
                    values["floor_version_id"]
                    for values in vals_list
                    if values.get("floor_version_id")
                ]
            ).exists()
        }
        parameters_by_id = {
            parameter.id: parameter
            for parameter in parameter_model.browse(
                [
                    values["parameter_id"]
                    for values in vals_list
                    if values.get("parameter_id")
                ]
            ).exists()
        }
        floor_policies_by_id = {
            policy.id: policy
            for policy in floor_policy_model.browse(
                [
                    values["floor_policy_id"]
                    for values in vals_list
                    if values.get("floor_policy_id")
                ]
            ).exists()
        }
        month_reviews_by_id = {
            review.id: review
            for review in month_review_model.browse(
                [
                    values["month_review_id"]
                    for values in vals_list
                    if values.get("month_review_id")
                ]
            ).exists()
        }
        minimum_wages_by_id = {
            wage.id: wage
            for wage in minimum_wage_model.browse(
                [
                    values["minimum_wage_id"]
                    for values in vals_list
                    if values.get("minimum_wage_id")
                ]
            ).exists()
        }
        for values in vals_list:
            payslip = payslips_by_id.get(values.get("payslip_id"), payslip_model)
            if not payslip:
                raise ValidationError(
                    self.env._(
                        "Select a payslip for the BPJS contribution parameter review."
                    )
                )
            payslip.check_access("read")
            if payslip.company_id not in self.env.companies:
                raise AccessError(
                    self.env._("You cannot review a payslip for another company.")
                )
            if payslip.state != "draft":
                raise UserError(
                    self.env._(
                        "Set the payslip to draft before recording a BPJS contribution "
                        "parameter review."
                    )
                )
            month_start, month_end = payslip._l10n_id_bpjs_kes_review_period()
            versions = payslip._l10n_id_bpjs_kes_versions(month_start, month_end)
            floor_version = floor_versions_by_id.get(
                values.get("floor_version_id"), floor_version_model
            )
            parameter = parameters_by_id.get(
                values.get("parameter_id"), parameter_model
            )
            floor_policy = floor_policies_by_id.get(
                values.get("floor_policy_id"), floor_policy_model
            )
            month_review = month_reviews_by_id.get(
                values.get("month_review_id"), month_review_model
            )
            if floor_version not in versions:
                raise ValidationError(
                    self.env._(
                        "Choose a workplace floor source version that overlaps the "
                        "employee's contribution month."
                    )
                )
            if not parameter:
                raise ValidationError(
                    self.env._(
                        "Select statutory parameters for the contribution parameter "
                        "review."
                    )
                )
            if parameter.date_start > month_end or (
                parameter.date_end and parameter.date_end < month_start
            ):
                raise ValidationError(
                    self.env._(
                        "Choose statutory parameters that apply during the "
                        "contribution month."
                    )
                )
            if (
                not floor_policy
                or floor_policy.company_id != payslip.company_id
                or floor_policy.date_start > month_end
                or (floor_policy.date_end and floor_policy.date_end < month_start)
            ):
                raise ValidationError(
                    self.env._(
                        "Choose a BPJS wage floor policy that applies to the payslip "
                        "company during the contribution month."
                    )
                )
            if month_review and (
                month_review.employee_id != payslip.employee_id
                or month_review.company_id != payslip.company_id
                or month_review.contribution_month != month_start
            ):
                raise ValidationError(
                    self.env._(
                        "The HR contribution month review must match this employee, "
                        "company, and contribution month."
                    )
                )
            if floor_policy.floor_type == "micro_small":
                if not floor_policy.micro_small_floor_confirmed:
                    raise ValidationError(
                        self.env._(
                            "Confirm the micro or small employer floor, including when "
                            "its amount is zero."
                        )
                    )
                if values.get("minimum_wage_id"):
                    raise ValidationError(
                        self.env._(
                            "A regional minimum wage cannot be selected for a micro or "
                            "small employer floor."
                        )
                    )
                floor_amount = _bpjs_decimal(floor_policy.micro_small_floor_amount)
            else:
                minimum_wage = minimum_wages_by_id.get(
                    values.get("minimum_wage_id"), minimum_wage_model
                )
                if (
                    not minimum_wage
                    or minimum_wage.company_id != payslip.company_id
                    or minimum_wage.work_location_id != floor_version.work_location_id
                ):
                    raise ValidationError(
                        self.env._(
                            "Select a regional minimum wage for the selected workplace "
                            "floor source version."
                        )
                    )
                if minimum_wage.date_start > month_end or (
                    minimum_wage.date_end and minimum_wage.date_end < month_start
                ):
                    raise ValidationError(
                        self.env._(
                            "Choose a regional minimum wage that applies during the "
                            "contribution month."
                        )
                    )
                floor_amount = _bpjs_decimal(minimum_wage.amount)
            reason = (values.get("reason") or "").strip()
            if not reason:
                raise ValidationError(
                    self.env._(
                        "Enter a reason for the BPJS contribution parameter review."
                    )
                )
            for field_name in (
                "employee_rate",
                "employer_rate",
                "additional_family_rate",
                "wage_ceiling",
                "floor_amount",
                "reviewed_by_id",
                "reviewed_at",
            ):
                values.pop(field_name, None)
            if month_review:
                values["floor_version_id"] = month_review.floor_version_id.id
                if month_review.floor_version_id != floor_version:
                    raise ValidationError(
                        self.env._(
                            "Confirm the workplace floor source selected by the HR "
                            "contribution month review."
                        )
                    )
            values.update(
                {
                    "employee_rate": parameter.employee_rate,
                    "employer_rate": parameter.employer_rate,
                    "additional_family_rate": parameter.additional_family_rate,
                    "wage_ceiling": parameter.wage_ceiling,
                    "floor_amount": float(floor_amount),
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": self.env.cr.now(),
                    "reason": reason,
                }
            )
        return vals_list

    def write(self, values):
        raise UserError(
            self.env._(
                "BPJS contribution parameter reviews are historical records and cannot "
                "be changed."
            )
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_review_deletion(self):
        raise UserError(
            self.env._(
                "BPJS contribution parameter reviews are historical records and cannot "
                "be deleted."
            )
        )
