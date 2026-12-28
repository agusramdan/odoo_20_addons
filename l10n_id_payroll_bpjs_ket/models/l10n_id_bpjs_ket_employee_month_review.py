from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

_PARTICIPATION_FIELDS = {
    "jht": "jht_participation_id",
    "jkk": "jkk_participation_id",
    "jkm": "jkm_participation_id",
    "jp": "jp_participation_id",
    "jkp": "jkp_participation_id",
}


class L10nIdBpjsKetEmployeeMonthReview(models.Model):
    _name = "l10n.id.bpjs.ket.employee.month.review"
    _description = "BPJS Ketenagakerjaan Employee Contribution Month Review"
    _order = "contribution_month desc, id desc"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="restrict", index=True
    )
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        ondelete="restrict",
        index=True,
    )
    contribution_month = fields.Date(required=True, index=True)
    currency_id = fields.Many2one(
        related="company_id.currency_id", related_sudo=False, readonly=True
    )
    version_id = fields.Many2one("hr.version", required=True, ondelete="restrict")
    jht_participation_id = fields.Many2one(
        "l10n.id.bpjs.ket.participation", ondelete="restrict"
    )
    jkk_participation_id = fields.Many2one(
        "l10n.id.bpjs.ket.participation", ondelete="restrict"
    )
    jkm_participation_id = fields.Many2one(
        "l10n.id.bpjs.ket.participation", ondelete="restrict"
    )
    jp_participation_id = fields.Many2one(
        "l10n.id.bpjs.ket.participation", ondelete="restrict"
    )
    jkp_participation_id = fields.Many2one(
        "l10n.id.bpjs.ket.participation", ondelete="restrict"
    )
    jkn_enrollment_id = fields.Many2one(
        "l10n.id.bpjs.ket.jkn.enrollment", ondelete="restrict"
    )
    monthly_basic_wage = fields.Monetary(currency_field="currency_id", readonly=True)
    fixed_allowance_total = fields.Monetary(currency_field="currency_id", readonly=True)
    contribution_wage = fields.Monetary(currency_field="currency_id", readonly=True)
    reason = fields.Text(required=True)
    reviewed_by_id = fields.Many2one(
        "res.users", required=True, readonly=True, default=lambda self: self.env.user
    )
    reviewed_at = fields.Datetime(
        required=True, readonly=True, default=lambda self: self.env.cr.now()
    )
    source_values = fields.Json(required=True, readonly=True)

    _one_review_per_employee_month = models.UniqueIndex(
        "(employee_id, company_id, contribution_month)",
        "Only one BPJS employee contribution month review can apply per employee, "
        "company, and month.",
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

    def _overlapping_sources(
        self, model_name, employee, company, month_start, month_end, program=None
    ):
        domain = fields.Domain("employee_id", "=", employee.id) & fields.Domain(
            "company_id", "=", company.id
        )
        domain &= fields.Domain("date_start", "<=", month_end)
        domain &= fields.Domain("date_end", "=", False) | fields.Domain(
            "date_end", ">=", month_start
        )
        if program:
            domain &= fields.Domain("program", "=", program)
        return self.env[model_name].search(domain)

    def _covers_month(self, record, month_start, month_end):
        return record.date_start <= month_start and (
            not record.date_end or record.date_end >= month_end
        )

    def _prepare_create_values(self, vals_list):  # noqa: C901
        vals_list = super()._prepare_create_values(vals_list)
        if not self.env.user.has_group("hr.group_hr_user"):
            raise AccessError(
                self.env._(
                    "Only HR users can record an employee contribution month review."
                )
            )
        Employee = self.env["hr.employee"]
        Company = self.env["res.company"]
        Version = self.env["hr.version"]
        Participation = self.env["l10n.id.bpjs.ket.participation"]
        JknEnrollment = self.env["l10n.id.bpjs.ket.jkn.enrollment"]
        for values in vals_list:
            employee = Employee.browse(values.get("employee_id")).exists()
            company = Company.browse(values.get("company_id")).exists()
            version = Version.browse(values.get("version_id")).exists()
            if not employee or not company or not version:
                raise ValidationError(
                    self.env._(
                        "Select an employee, company, and contract version for this "
                        "review."
                    )
                )
            employee.check_access("read")
            version.check_access("read")
            if company not in self.env.companies:
                raise AccessError(
                    self.env._("You cannot review an employee for another company.")
                )
            if version.employee_id != employee or version.company_id != company:
                raise ValidationError(
                    self.env._(
                        "Choose a contract version for this employee and company."
                    )
                )
            month_start, month_end = self._month_period(
                values.get("contribution_month")
            )
            versions = employee._get_versions_with_contract_overlap_with_period(
                month_start, month_end
            )
            versions = versions.filtered(
                lambda item, company=company: item.company_id == company
            )
            if version not in versions:
                raise ValidationError(
                    self.env._(
                        "Choose a contract version that overlaps the contribution "
                        "month."
                    )
                )
            if not version.l10n_id_bpjs_ket_wage_reviewed:
                raise ValidationError(
                    self.env._(
                        "Review the selected contract version's monthly basic wage and "
                        "fixed allowances first."
                    )
                )

            participation_values = {}
            for program, field_name in _PARTICIPATION_FIELDS.items():
                records = self._overlapping_sources(
                    Participation._name,
                    employee,
                    company,
                    month_start,
                    month_end,
                    program=program,
                )
                source_id = values.get(field_name)
                source = (
                    Participation.browse(source_id).exists()
                    if source_id
                    else Participation
                )
                if (
                    not source
                    and len(records) == 1
                    and self._covers_month(records, month_start, month_end)
                ):
                    source = records
                if source:
                    if source not in records or source.program != program:
                        raise ValidationError(
                            self.env._(
                                "Choose a %(program)s participation period for this "
                                "employee and month.",
                                program=program.upper(),
                            )
                        )
                    values[field_name] = source.id
                    participation_values[program] = self._participation_snapshot(source)
                elif records:
                    raise ValidationError(
                        self.env._(
                            "Select the %(program)s participation state for the full "
                            "contribution month.",
                            program=program.upper(),
                        )
                    )
                else:
                    values[field_name] = False
                    participation_values[program] = False

            jkn_records = self._overlapping_sources(
                JknEnrollment._name, employee, company, month_start, month_end
            )
            jkn_source_id = values.get("jkn_enrollment_id")
            jkn_source = (
                JknEnrollment.browse(jkn_source_id).exists()
                if jkn_source_id
                else JknEnrollment
            )
            if (
                not jkn_source
                and len(jkn_records) == 1
                and self._covers_month(jkn_records, month_start, month_end)
            ):
                jkn_source = jkn_records
            if jkn_source:
                if jkn_source not in jkn_records:
                    raise ValidationError(
                        self.env._(
                            "Choose a same-employer JKN enrollment for this employee "
                            "and month."
                        )
                    )
                values["jkn_enrollment_id"] = jkn_source.id
                jkn_values = self._jkn_snapshot(jkn_source)
            elif jkn_records:
                raise ValidationError(
                    self.env._(
                        "Select the same-employer JKN enrollment state for the full "
                        "month."
                    )
                )
            else:
                values["jkn_enrollment_id"] = False
                jkn_values = False

            reason = (values.get("reason") or "").strip()
            if not reason:
                raise ValidationError(
                    self.env._(
                        "Enter a reason for the employee contribution month review."
                    )
                )
            basic_wage = float(version.wage)
            if version.l10n_id_bpjs_ket_wage_frequency != "monthly":
                if not version.l10n_id_bpjs_ket_monthly_wage_confirmed:
                    raise ValidationError(
                        self.env._(
                            "Confirm the reviewed monthly basic wage for this daily or "
                            "hourly employee."
                        )
                    )
                basic_wage = float(version.l10n_id_bpjs_ket_monthly_basic_wage)
            allowance_values = [
                {
                    "id": allowance.id,
                    "name": allowance.name,
                    "amount_type": allowance.amount_type,
                    "amount": float(allowance.amount),
                    "percentage": float(allowance.percentage),
                    "monthly_amount": float(allowance.monthly_amount),
                }
                for allowance in version.l10n_id_fixed_allowance_ids
            ]
            allowance_total = float(version.l10n_id_bpjs_ket_fixed_allowance_total)
            contribution_wage = float(
                version.l10n_id_bpjs_ket_reviewed_contribution_wage
            )
            for field_name in (
                "monthly_basic_wage",
                "fixed_allowance_total",
                "contribution_wage",
                "reviewed_by_id",
                "reviewed_at",
                "source_values",
            ):
                values.pop(field_name, None)
            values.update(
                {
                    "monthly_basic_wage": basic_wage,
                    "fixed_allowance_total": allowance_total,
                    "contribution_wage": contribution_wage,
                    "reason": reason,
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": self.env.cr.now(),
                    "source_values": {
                        "employee_id": employee.id,
                        "company_id": company.id,
                        "contribution_month": fields.Date.to_string(month_start),
                        "version": {
                            "id": version.id,
                            "contract_date_start": fields.Date.to_string(
                                version.contract_date_start
                            )
                            if version.contract_date_start
                            else False,
                            "contract_date_end": fields.Date.to_string(
                                version.contract_date_end
                            )
                            if version.contract_date_end
                            else False,
                            "wage_frequency": version.l10n_id_bpjs_ket_wage_frequency,
                            "monthly_basic_wage": basic_wage,
                            "fixed_allowances": allowance_values,
                            "fixed_allowance_total": allowance_total,
                            "contribution_wage": contribution_wage,
                        },
                        "participation": participation_values,
                        "jkn_enrollment": jkn_values,
                        "review": {
                            "reason": reason,
                            "reviewed_by_id": self.env.user.id,
                            "reviewed_at": fields.Datetime.to_string(self.env.cr.now()),
                        },
                    },
                }
            )
        return vals_list

    def _participation_snapshot(self, participation):
        return {
            "id": participation.id,
            "status": participation.status,
            "date_start": fields.Date.to_string(participation.date_start),
            "date_end": fields.Date.to_string(participation.date_end)
            if participation.date_end
            else False,
            "registration_date": fields.Date.to_string(participation.registration_date)
            if participation.registration_date
            else False,
        }

    def _jkn_snapshot(self, enrollment):
        return {
            "id": enrollment.id,
            "status": enrollment.status,
            "date_start": fields.Date.to_string(enrollment.date_start),
            "date_end": fields.Date.to_string(enrollment.date_end)
            if enrollment.date_end
            else False,
        }

    def write(self, values):
        raise UserError(
            self.env._(
                "BPJS employee contribution month reviews are historical records and "
                "cannot be changed."
            )
        )

    @api.ondelete(at_uninstall=False)
    def _prevent_review_deletion(self):
        raise UserError(
            self.env._("BPJS employee contribution month reviews cannot be deleted.")
        )
