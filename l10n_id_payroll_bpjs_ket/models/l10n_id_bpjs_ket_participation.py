from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError


class L10nIdBpjsKetParticipation(models.Model):
    _name = "l10n.id.bpjs.ket.participation"
    _description = "BPJS Ketenagakerjaan Program Participation"
    _order = "employee_id, company_id, program, date_start, id"

    employee_id = fields.Many2one(
        "hr.employee", required=True, ondelete="cascade", index=True
    )
    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company, index=True
    )
    program = fields.Selection(
        [
            ("jht", "JHT"),
            ("jkk", "JKK"),
            ("jkm", "JKM"),
            ("jp", "JP"),
            ("jkp", "JKP"),
        ],
        required=True,
        index=True,
    )
    status = fields.Selection(
        [
            ("applicable", "Applicable through this employer"),
            ("not_applicable", "Not applicable through this employer"),
        ],
        required=True,
        default="applicable",
    )
    date_start = fields.Date(string="Effective From", required=True)
    date_end = fields.Date(string="Effective Through")
    registration_date = fields.Date(string="Actual JKP Registration Date")

    _valid_period = models.Constraint(
        "CHECK (date_end IS NULL OR date_start <= date_end)",
        "The last contribution month cannot be earlier than the first month.",
    )
    _no_overlapping_periods = models.Constraint(
        "EXCLUDE USING gist ("
        "(int8range(employee_id::bigint, employee_id::bigint, '[]')) WITH &&, "
        "(int8range(company_id::bigint, company_id::bigint, '[]')) WITH &&, "
        "(int8range("
        "(CASE program WHEN 'jht' THEN 1 WHEN 'jkk' THEN 2 "
        "WHEN 'jkm' THEN 3 WHEN 'jp' THEN 4 ELSE 5 END)::bigint, "
        "(CASE program WHEN 'jht' THEN 1 WHEN 'jkk' THEN 2 "
        "WHEN 'jkm' THEN 3 WHEN 'jp' THEN 4 ELSE 5 END)::bigint, '[]')) WITH &&, "
        "(daterange(date_start, date_end, '[]')) WITH &&)",
        "An employee can have only one status for a BPJS Ketenagakerjaan program, "
        "employer, and contribution month.",
    )

    @api.constrains("employee_id", "company_id")
    def _check_employee_company(self):
        for participation in self:
            if (
                participation.employee_id.company_id
                and participation.employee_id.company_id
                not in participation.company_id.parent_ids
            ):
                raise ValidationError(
                    self.env._(
                        "The employee must belong to the employer or one of its parent "
                        "companies."
                    )
                )

    @api.constrains(
        "employee_id",
        "company_id",
        "program",
        "status",
        "date_start",
        "date_end",
        "registration_date",
    )
    def _check_jkp_registration(self):
        for participation in self.filtered(
            lambda record: record.program == "jkp" and record.status == "applicable"
        ):
            participation._validate_jkp_registration()
        for _participation in self.filtered(
            lambda record: (
                record.registration_date
                and (record.program != "jkp" or record.status != "applicable")
            )
        ):
            raise ValidationError(
                self.env._(
                    "Enter an actual registration date only for applicable JKP "
                    "participation."
                )
            )

    def _check_allowed_employee_company(self, values_list):
        if self.env.su:
            return
        allowed_company_ids = set(self.env.companies.ids)
        if any(
            values.get("company_id") and values["company_id"] not in allowed_company_ids
            for values in values_list
        ):
            raise AccessError(
                self.env._("You cannot manage BPJS participation for another company.")
            )
        employee_ids = {
            values["employee_id"] for values in values_list if values.get("employee_id")
        }
        self.env["hr.employee"].browse(employee_ids).check_access("read")

    def _validate_candidate_periods(self, candidates, excluded_ids=()):
        normalized = []
        for candidate in candidates:
            employee_id = candidate["employee_id"]
            company_id = candidate.get("company_id") or self.env.company.id
            program = candidate["program"]
            date_start = fields.Date.to_date(candidate["date_start"])
            date_end = fields.Date.to_date(candidate.get("date_end")) or date.max
            if date_end < date_start:
                raise ValidationError(
                    self.env._(
                        "The last contribution month cannot be earlier than the first "
                        "month."
                    )
                )
            domain = [
                ("employee_id", "=", employee_id),
                ("company_id", "=", company_id),
                ("program", "=", program),
                ("date_start", "<=", date_end),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", date_start),
            ]
            if excluded_ids:
                domain.append(("id", "not in", tuple(excluded_ids)))
            if self.search(domain, limit=1):
                raise ValidationError(
                    self.env._(
                        "Participation periods cannot overlap for the same employee, "
                        "employer, and program."
                    )
                )
            for (
                previous_employee_id,
                previous_company_id,
                previous_program,
                previous_start,
                previous_end,
            ) in normalized:
                if (employee_id, company_id, program) != (
                    previous_employee_id,
                    previous_company_id,
                    previous_program,
                ):
                    continue
                if date_start <= previous_end and previous_start <= date_end:
                    raise ValidationError(
                        self.env._(
                            "Participation periods cannot overlap for the same "
                            "employee, employer, and program."
                        )
                    )
            normalized.append((employee_id, company_id, program, date_start, date_end))

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        self._check_allowed_employee_company(vals_list)
        self._validate_candidate_periods(vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        candidates = [
            {
                "employee_id": values.get("employee_id", record.employee_id.id),
                "company_id": values.get("company_id", record.company_id.id),
            }
            for record in self
        ]
        self._check_allowed_employee_company(candidates)
        if {
            "employee_id",
            "company_id",
            "program",
            "date_start",
            "date_end",
        }.intersection(values):
            self._validate_candidate_periods(
                [
                    {
                        "employee_id": values.get("employee_id", record.employee_id.id),
                        "company_id": values.get("company_id", record.company_id.id),
                        "program": values.get("program", record.program),
                        "date_start": values.get("date_start", record.date_start),
                        "date_end": values.get("date_end", record.date_end),
                    }
                    for record in self
                ],
                excluded_ids=self.ids,
            )
        return super().write(values)

    def _validate_jkp_registration(self):
        self.ensure_one()
        employee = self.employee_id.sudo(False)
        employee.check_access("read")
        registration_date = self.registration_date
        if not registration_date:
            raise ValidationError(self.env._("Enter the actual JKP registration date."))
        # Birthday is HR-restricted; elevate only this field after checking employee
        # read access.
        birthday = employee.sudo().birthday
        if not birthday:
            raise ValidationError(
                self.env._("Enter the employee's date of birth before registering JKP.")
            )
        versions = employee._get_versions_with_contract_overlap_with_period(
            registration_date, registration_date
        )
        versions = versions.filtered(
            lambda version: version.company_id == self.company_id
        )
        if len(versions) != 1:
            raise ValidationError(
                self.env._(
                    "Choose one employee contract version for the actual JKP "
                    "registration date and employer."
                )
            )
        versions.check_access("read")
        # Nationality is an HR-only field; the caller has already passed employee and
        # version row access checks.
        nationality = versions.sudo().country_id
        if not nationality or nationality.code != "ID":
            raise ValidationError(
                self.env._(
                    "JKP registration requires Indonesian nationality on the actual "
                    "registration date."
                )
            )
        age = relativedelta(registration_date, birthday).years
        if age >= 54:
            raise ValidationError(
                self.env._(
                    "The employee must be younger than 54 on the actual JKP "
                    "registration date."
                )
            )

        employer_sizes = self.env["l10n.id.bpjs.ket.employer.size"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_start", "<=", registration_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", registration_date),
            ]
        )
        if len(employer_sizes) != 1:
            raise ValidationError(
                self.env._(
                    "Configure exactly one employer size for the actual JKP "
                    "registration date."
                )
            )

        active_jkn = self.env["l10n.id.bpjs.ket.jkn.enrollment"].search(
            [
                ("employee_id", "=", employee.id),
                ("company_id", "=", self.company_id.id),
                ("status", "=", "applicable"),
                ("date_start", "<=", registration_date),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", registration_date),
            ],
            limit=1,
        )
        if not active_jkn:
            raise ValidationError(
                self.env._(
                    "Record active JKN PPU enrollment through this employer before "
                    "registering JKP."
                )
            )

        required_programs = ["jht", "jkk", "jkm"]
        if employer_sizes.employer_size in ("medium", "large"):
            required_programs.append("jp")
        for program in required_programs:
            active_program = self.search(
                [
                    ("employee_id", "=", employee.id),
                    ("company_id", "=", self.company_id.id),
                    ("program", "=", program),
                    ("status", "=", "applicable"),
                    ("date_start", "<=", registration_date),
                    "|",
                    ("date_end", "=", False),
                    ("date_end", ">=", registration_date),
                ],
                limit=1,
            )
            if not active_program:
                raise ValidationError(
                    self.env._(
                        "Record active %(program)s participation through this "
                        "employer before registering JKP.",
                        program=program.upper(),
                    )
                )

    def _validate_jkp_for_contribution_month(
        self,
        month_start,
        month_end,
        employee_month_review=None,
        employer_size_value=None,
        jkn_status=None,
        participation_states=None,
    ):
        self.ensure_one()
        if self.status != "applicable" or self.program != "jkp":
            raise UserError(
                self.env._(
                    "Select an applicable JKP registration to validate JKP payroll "
                    "rates."
                )
            )
        if not self.registration_date or self.registration_date > month_end:
            raise UserError(
                self.env._(
                    "The JKP registration date must be on or before the end of "
                    "the contribution month."
                )
            )
        try:
            self._validate_jkp_registration()
        except ValidationError as error:
            raise UserError(error.args[0]) from error

        if employee_month_review:
            if jkn_status != "applicable":
                raise UserError(
                    self.env._(
                        "Active JKP enrollment requires same-employer JKN PPU "
                        "enrollment "
                        "in the reviewed monthly state."
                    )
                )
            required_programs = ["jht", "jkk", "jkm"]
            if employer_size_value in ("medium", "large"):
                required_programs.append("jp")
            for program in required_programs:
                if participation_states.get(program) != "applicable":
                    raise UserError(
                        self.env._(
                            "Active JKP enrollment requires applicable %(program)s "
                            "participation "
                            "in the reviewed monthly state.",
                            program=program.upper(),
                        )
                    )
            return

        employer_sizes = self.env["l10n.id.bpjs.ket.employer.size"].search(
            [
                ("company_id", "=", self.company_id.id),
                ("date_start", "<=", month_start),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", month_end),
            ]
        )
        if len(employer_sizes) != 1:
            raise UserError(
                self.env._(
                    "Configure exactly one employer size for the full contribution "
                    "month "
                    "before JKP payroll."
                )
            )

        jkn = self.env["l10n.id.bpjs.ket.jkn.enrollment"]._get_for_month(
            self.employee_id, self.company_id, month_start
        )
        if jkn.status != "applicable":
            raise UserError(
                self.env._(
                    "Active JKP enrollment requires same-employer JKN PPU enrollment "
                    "for the contribution month."
                )
            )

        required_programs = ["jht", "jkk", "jkm"]
        if employer_sizes.employer_size in ("medium", "large"):
            required_programs.append("jp")
        for program in required_programs:
            participation = self._get_for_month(
                self.employee_id, self.company_id, program, month_start
            )
            if participation.status != "applicable":
                raise UserError(
                    self.env._(
                        "Active JKP enrollment requires applicable %(program)s "
                        "participation "
                        "for the full contribution month.",
                        program=program.upper(),
                    )
                )

    @api.model
    def _get_for_month(self, employee, company, program, month_start):
        month_start = fields.Date.to_date(month_start)
        if not month_start or month_start.day != 1:
            raise UserError(
                self.env._(
                    "Choose the first day of a calendar month for BPJS participation."
                )
            )
        month_end = month_start + relativedelta(months=1, days=-1)
        records = self.search(
            [
                ("employee_id", "=", employee.id),
                ("company_id", "=", company.id),
                ("program", "=", program),
                ("date_start", "<=", month_start),
                "|",
                ("date_end", "=", False),
                ("date_end", ">=", month_end),
            ]
        )
        if len(records) != 1:
            raise UserError(
                self.env._(
                    "Record one BPJS %(program)s participation status "
                    "for this employee, employer, and contribution month.",
                    program=program.upper(),
                )
            )
        return records
