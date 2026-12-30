from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ThrGroupReport(models.TransientModel):
    _name = "l10n.id.thr.group.report"
    _description = "Cross-company THR Keagamaan Report"

    scope_id = fields.Many2one(
        "l10n.id.statutory.employer.scope",
        required=True,
        domain=[("program", "=", "thr"), ("verification_state", "=", "verified")],
    )
    holiday_year = fields.Integer(
        required=True,
        default=lambda self: fields.Date.context_today(self).year,
    )
    thr_employer_reference = fields.Char(
        related="scope_id.thr_employer_reference", readonly=True, related_sudo=False
    )
    thr_continuity_evidence = fields.Text(
        related="scope_id.thr_continuity_evidence", readonly=True, related_sudo=False
    )
    report_line_ids = fields.One2many(
        "l10n.id.thr.group.report.line", "wizard_id", readonly=True
    )
    is_partial_scope = fields.Boolean(readonly=True)
    partial_reason = fields.Text(readonly=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        default=lambda self: self.env.ref("base.IDR"),
        readonly=True,
    )
    total_amount = fields.Monetary(
        string="Finalized THR Results",
        currency_field="currency_id",
        compute="_compute_total_amount",
        readonly=True,
    )

    @api.depends("report_line_ids.amount", "report_line_ids.transaction_kind")
    def _compute_total_amount(self):
        for report in self:
            report.total_amount = sum(
                line.amount
                for line in report.report_line_ids
                if line.transaction_kind == "result"
            )

    @api.constrains("holiday_year")
    def _check_holiday_year(self):
        if any(not 1900 <= report.holiday_year <= 9999 for report in self):
            raise ValidationError(self.env._("Enter a valid THR holiday year."))

    def action_generate(self):
        self.ensure_one()
        self.check_access("write")
        if not self.env.user.has_group(
            "l10n_id_payroll_statutory_reporting.group_statutory_reporting_user"
        ):
            raise AccessError(
                self.env._(
                    "Use an assigned statutory reporting account to run this report."
                )
            )

        scope = self.env["l10n.id.statutory.employer.scope"].search(
            [
                ("id", "=", self.scope_id.id),
                ("program", "=", "thr"),
                ("verification_state", "=", "verified"),
                ("assignment_ids.user_id", "=", self.env.user.id),
                ("assignment_ids.active", "=", True),
            ],
            limit=1,
        )
        if not scope or not (
            (scope.thr_employer_reference or "").strip()
            and (scope.thr_continuity_evidence or "").strip()
        ):
            raise AccessError(
                self.env._("This verified THR employer scope is not assigned to you.")
            )

        all_mappings = scope.sudo().company_mapping_ids
        mappings = scope.company_mapping_ids
        partial_reasons = []
        if set(mappings.ids) != set(all_mappings.ids):
            partial_reasons.append(
                self.env._(
                    "One or more verified source company mappings are inaccessible."
                )
            )
        valid_mappings = mappings.filtered(
            lambda mapping: (
                mapping.verification_state == "verified"
                and mapping.employer_id == scope.employer_id
                and scope in mapping.reporting_scope_ids
            )
        )
        if len(valid_mappings) != len(mappings) or not mappings:
            partial_reasons.append(
                self.env._(
                    "One or more mapped source companies are unverified or "
                    "inaccessible."
                )
            )
        company_names = {
            company.id: company.name
            for company in valid_mappings.mapped("company_id").sudo()
        }
        mappings_by_company = {
            mapping.company_id.id: mapping for mapping in valid_mappings
        }
        for mapping in valid_mappings:
            if not (mapping.branch_reference or "").strip():
                partial_reasons.append(
                    self.env._(
                        "The THR branch reference is missing for %s.",
                        company_names[mapping.company_id.id],
                    )
                )

        company_ids = valid_mappings.company_id.ids
        payslip_domain = (
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "=", "done")
            & fields.Domain("l10n_id_thr_event_id", "!=", False)
            & fields.Domain("l10n_id_thr_event_id.holiday_year", "=", self.holiday_year)
        )
        # Statutory reporters do not have ordinary cross-company payslip access.
        # This search is limited to verified mappings in the assigned THR scope.
        Payslip = self.env["payroll.payslip"].sudo()
        payslips = Payslip.search(payslip_domain, order="company_id, employee_id, id")
        unfinished_payslips = Payslip.search(
            fields.Domain("company_id", "in", company_ids)
            & fields.Domain("state", "not in", ["done", "cancel"])
            & fields.Domain("l10n_id_thr_event_id", "!=", False)
            & fields.Domain(
                "l10n_id_thr_event_id.holiday_year", "=", self.holiday_year
            ),
            order="company_id, employee_id, id",
        )

        rows = []
        result_company_ids = set()
        for payslip in payslips:
            mapping = mappings_by_company.get(payslip.company_id.id)
            if not mapping:
                continue
            snapshots = (
                payslip.l10n_id_thr_snapshot_ids
                if not payslip.credit_note
                else payslip.l10n_id_thr_correction_snapshot_id
            )
            if len(snapshots) != 1:
                partial_reasons.append(
                    self.env._(
                        "%s has a finalized THR payslip without one source snapshot.",
                        company_names[payslip.company_id.id],
                    )
                )
                continue
            snapshot = snapshots[0]
            snapshot_matches_source = (
                snapshot.result_kind == "thr_amount"
                and snapshot.event_id == payslip.l10n_id_thr_event_id
                and snapshot.company_id == payslip.company_id
                and snapshot.employee_id == payslip.employee_id
                and (
                    snapshot.payslip_id == payslip
                    if not payslip.credit_note
                    else payslip.l10n_id_thr_correction_of_id == snapshot.payslip_id
                )
            )
            if not snapshot_matches_source:
                partial_reasons.append(
                    self.env._(
                        "%s has a THR snapshot that does not match its payslip.",
                        company_names[payslip.company_id.id],
                    )
                )
                continue

            transfer_values = snapshot.transfer_service_values or {}
            continued_service_transfer = bool(
                transfer_values.get("continued_service_transfer")
            )
            if continued_service_transfer and not all(
                (transfer_values.get(field_name) or "").strip()
                for field_name in (
                    "prior_employer",
                    "prior_service_start_date",
                    "prior_service_end_date",
                    "continuity_evidence",
                )
            ):
                partial_reasons.append(
                    self.env._(
                        "%s has a continued-service result without complete reviewed "
                        "transfer evidence.",
                        company_names[payslip.company_id.id],
                    )
                )
                continue

            rows.append(
                {
                    "source_company_id": payslip.company_id.id,
                    "source_company_name": company_names[payslip.company_id.id],
                    "branch_reference": mapping.branch_reference,
                    "source_employee_id": snapshot.employee_id.id,
                    "employee_name": snapshot.employee_id.name,
                    "holiday_year": snapshot.holiday_year,
                    "source_event_id": snapshot.event_id.id,
                    "source_event_name": snapshot.event_name,
                    "source_event_date": snapshot.event_date,
                    "source_payslip_id": payslip.id,
                    "source_payslip_reference": payslip.number or payslip.display_name,
                    "source_snapshot_id": snapshot.id,
                    "source_result_kind": snapshot.result_kind,
                    "transaction_kind": "refund" if payslip.credit_note else "result",
                    "service_start_date": snapshot.service_start_date,
                    "service_end_date": snapshot.service_end_date,
                    "completed_service_months": snapshot.completed_service_months,
                    "continued_service_transfer": continued_service_transfer,
                    "transfer_prior_employer": transfer_values.get("prior_employer"),
                    "transfer_prior_service_start_date": transfer_values.get(
                        "prior_service_start_date"
                    ),
                    "transfer_prior_service_end_date": transfer_values.get(
                        "prior_service_end_date"
                    ),
                    "transfer_continuity_evidence": transfer_values.get(
                        "continuity_evidence"
                    ),
                    "transfer_prior_thr_paid": bool(
                        transfer_values.get("prior_thr_paid")
                    ),
                    "amount": snapshot.result_amount,
                    "currency_id": snapshot.currency_id.id,
                }
            )
            result_company_ids.add(payslip.company_id.id)

        for payslip in unfinished_payslips:
            if payslip.l10n_id_thr_event_id:
                partial_reasons.append(
                    self.env._(
                        "%s has a THR payslip that is not finalized.",
                        company_names[payslip.company_id.id],
                    )
                )
                break
        for mapping in valid_mappings:
            if mapping.company_id.id not in result_company_ids:
                partial_reasons.append(
                    self.env._(
                        "No finalized THR result was found for %s.",
                        company_names[mapping.company_id.id],
                    )
                )

        line_model = self.env["l10n.id.thr.group.report.line"]
        # Report rows are writable only by this scoped generation flow; reporters
        # receive read access after the assigned scope has been checked above.
        line_model.sudo().search([("wizard_id", "=", self.id)]).unlink()
        if rows:
            line_model.sudo().create([{**row, "wizard_id": self.id} for row in rows])
        self.write(
            {
                "is_partial_scope": bool(partial_reasons),
                "partial_reason": "\n".join(dict.fromkeys(partial_reasons)),
            }
        )
        return {
            "type": "ir.actions.act_window",
            "name": self.env._("Cross-company THR Keagamaan Report"),
            "res_model": self._name,
            "res_id": self.id,
            "view_mode": "form",
            "target": "current",
        }
