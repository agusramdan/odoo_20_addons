from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class L10nIdBpjsKetCompanyMonthReview(models.Model):
    _name = "l10n.id.bpjs.ket.company.month.review"
    _description = "BPJS Ketenagakerjaan Company Contribution Month Review"
    _order = "contribution_month desc, id desc"

    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    contribution_month = fields.Date(required=True, index=True)
    employer_size_id = fields.Many2one(
        "l10n.id.bpjs.ket.employer.size", ondelete="restrict"
    )
    risk_class_id = fields.Many2one(
        "l10n.id.bpjs.ket.risk.class", required=True, ondelete="restrict"
    )
    parameter_id = fields.Many2one(
        "l10n.id.bpjs.ket.parameter", required=True, ondelete="restrict"
    )
    reason = fields.Text(required=True)
    reviewed_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, default=lambda self: self.env.user
    )
    reviewed_at = fields.Datetime(
        required=True, readonly=True, default=lambda self: self.env.cr.now()
    )
    source_values = fields.Json(required=True, readonly=True)

    _one_review_per_company_month = models.UniqueIndex(
        "(company_id, contribution_month)",
        "Only one BPJS company contribution month review can apply per company and "
        "month.",
    )

    @api.constrains("contribution_month")
    def _check_contribution_month(self):
        for review in self:
            if review.contribution_month and review.contribution_month.day != 1:
                raise ValidationError(
                    self.env._(
                        "Choose the first day of the contribution month for this "
                        "review."
                    )
                )

    def _month_period(self, month_value):
        month_start = fields.Date.to_date(month_value)
        if not month_start or month_start.day != 1:
            raise ValidationError(
                self.env._(
                    "Choose the first day of the contribution month for this review."
                )
            )
        return month_start, month_start + relativedelta(months=1, days=-1)

    def _overlaps_month(self, record, month_start, month_end):
        return record.date_start <= month_end and (
            not record.date_end or record.date_end >= month_start
        )

    def _covers_month(self, record, month_start, month_end):
        return record.date_start <= month_start and (
            not record.date_end or record.date_end >= month_end
        )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if not self.env.user.has_group("payroll.group_payroll_manager"):
            raise AccessError(
                self.env._(
                    "Only Payroll Managers can record a company contribution month "
                    "review."
                )
            )
        Company = self.env["res.company"]
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"]
        RiskClass = self.env["l10n.id.bpjs.ket.risk.class"]
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        for values in vals_list:
            company = Company.browse(values.get("company_id")).exists()
            employer_size = EmployerSize.browse(values.get("employer_size_id")).exists()
            risk_class = RiskClass.browse(values.get("risk_class_id")).exists()
            parameter = Parameter.browse(values.get("parameter_id")).exists()
            if not company or not risk_class or not parameter:
                raise ValidationError(
                    self.env._(
                        "Select the company, JKK risk class, and statutory parameters "
                        "for this review."
                    )
                )
            if company not in self.env.companies:
                raise AccessError(
                    self.env._("You cannot review BPJS settings for another company.")
                )
            if (
                employer_size and employer_size.company_id != company
            ) or risk_class.company_id != company:
                raise ValidationError(
                    self.env._("Choose employer settings for the reviewed company.")
                )
            month_start, month_end = self._month_period(
                values.get("contribution_month")
            )
            if not employer_size:
                employer_sizes = EmployerSize.search(
                    fields.Domain("company_id", "=", company.id)
                    & fields.Domain("date_start", "<=", month_end)
                    & (
                        fields.Domain("date_end", "=", False)
                        | fields.Domain("date_end", ">=", month_start)
                    )
                )
                if len(employer_sizes) == 1 and self._covers_month(
                    employer_sizes, month_start, month_end
                ):
                    employer_size = employer_sizes
                    values["employer_size_id"] = employer_size.id
                elif employer_sizes:
                    raise ValidationError(
                        self.env._(
                            "Select the employer size that applies for this full "
                            "contribution month."
                        )
                    )
            if employer_size and not self._overlaps_month(
                employer_size, month_start, month_end
            ):
                raise ValidationError(
                    self.env._(
                        "Choose an employer size period that overlaps the contribution "
                        "month."
                    )
                )
            if not self._overlaps_month(risk_class, month_start, month_end):
                raise ValidationError(
                    self.env._(
                        "Choose a JKK risk class period that overlaps the contribution "
                        "month."
                    )
                )
            if not self._overlaps_month(parameter, month_start, month_end):
                raise ValidationError(
                    self.env._(
                        "Choose statutory parameters that overlap the contribution "
                        "month."
                    )
                )
            reason = (values.get("reason") or "").strip()
            if not reason:
                raise ValidationError(
                    self.env._(
                        "Enter a reason for the company contribution month review."
                    )
                )
            for field_name in ("reviewed_by_id", "reviewed_at", "source_values"):
                values.pop(field_name, None)
            values.update(
                {
                    "reason": reason,
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": self.env.cr.now(),
                    "source_values": {
                        "company_id": company.id,
                        "contribution_month": fields.Date.to_string(month_start),
                        "employer_size": {
                            "id": employer_size.id,
                            "value": employer_size.employer_size,
                            "date_start": fields.Date.to_string(
                                employer_size.date_start
                            ),
                            "date_end": fields.Date.to_string(employer_size.date_end)
                            if employer_size.date_end
                            else False,
                        }
                        if employer_size
                        else False,
                        "risk_class": {
                            "id": risk_class.id,
                            "value": risk_class.risk_class,
                            "date_start": fields.Date.to_string(risk_class.date_start),
                            "date_end": fields.Date.to_string(risk_class.date_end)
                            if risk_class.date_end
                            else False,
                        },
                        "parameter": {
                            "id": parameter.id,
                            **parameter._get_parameter_snapshot(),
                        },
                        "review": {
                            "reason": reason,
                            "reviewed_by_id": self.env.user.id,
                            "reviewed_at": fields.Datetime.to_string(self.env.cr.now()),
                        },
                    },
                }
            )
        return vals_list

    def write(self, values):
        raise UserError(
            self.env._(
                "BPJS company contribution month reviews are historical records and "
                "cannot be changed."
            )
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_review_deletion(self):
        raise UserError(
            self.env._("BPJS company contribution month reviews cannot be deleted.")
        )
