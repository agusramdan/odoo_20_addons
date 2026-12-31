from datetime import timedelta
from urllib.parse import urlparse

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_EVENT_REVIEW_WRITE_TOKEN = object()
_EVENT_FINALIZE_WRITE_TOKEN = object()


class L10nIdPayrollThrEvent(models.Model):
    _name = "l10n.id.payroll.thr.event"
    _description = "Indonesian Religious Holiday Occurrence"
    _order = "event_date desc, id desc"

    name = fields.Char(required=True, index=True)
    holiday_year = fields.Integer(required=True, index=True)
    event_date = fields.Date(required=True, index=True)
    payment_deadline = fields.Date(required=True, index=True)
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        index=True,
        copy=False,
    )
    review_evidence = fields.Text(copy=False)
    annual_guidance_reference = fields.Char(copy=False)
    annual_guidance_url = fields.Char(copy=False)
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)
    revision = fields.Integer(required=True, default=1, readonly=True, copy=False)
    is_frozen = fields.Boolean(default=False, readonly=True, copy=False)
    company_id = fields.Many2one(
        "res.company",
        required=True,
        default=lambda self: self.env.company,
        index=True,
        ondelete="restrict",
    )
    assignment_ids = fields.One2many(
        "l10n.id.payroll.thr.assignment", "event_id", string="Worker Assignments"
    )
    reconciliation_currency_id = fields.Many2one(
        related="company_id.currency_id", readonly=True, related_sudo=False
    )
    reconciliation_assigned_count = fields.Integer(
        compute="_compute_reconciliation_totals"
    )
    reconciliation_eligible_count = fields.Integer(
        compute="_compute_reconciliation_totals"
    )
    reconciliation_total_amount_available = fields.Boolean(
        compute="_compute_reconciliation_totals"
    )
    reconciliation_total_amount = fields.Monetary(
        currency_field="reconciliation_currency_id",
        compute="_compute_reconciliation_totals",
    )

    _unique_company_occurrence = models.UniqueIndex(
        "(company_id, name, holiday_year, event_date)",
        "A company can only have one record for a named holiday occurrence.",
    )

    @api.depends(
        "assignment_ids.reconciliation_eligibility",
        "assignment_ids.reconciliation_amount",
        "assignment_ids.reconciliation_amount_available",
        "assignment_ids.reconciliation_payment_status",
    )
    def _compute_reconciliation_totals(self):
        for event in self:
            assignments = event.assignment_ids
            eligible_assignments = assignments.filtered(
                lambda assignment: assignment.reconciliation_eligibility == "eligible"
            )
            event.reconciliation_assigned_count = len(assignments)
            event.reconciliation_eligible_count = len(eligible_assignments)
            event.reconciliation_total_amount_available = bool(assignments) and all(
                assignment.reconciliation_eligibility != "blocked"
                or assignment.reconciliation_payment_status == "prior_paid"
                for assignment in assignments
            )
            event.reconciliation_total_amount = sum(
                assignment.reconciliation_amount
                for assignment in eligible_assignments
                if assignment.reconciliation_amount_available
            )

    @api.onchange("event_date")
    def _onchange_event_date(self):
        for event in self:
            if event.event_date:
                event.holiday_year = event.event_date.year
                event.payment_deadline = event.event_date - timedelta(days=7)

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        for values in vals_list:
            event_date = fields.Date.to_date(values.get("event_date"))
            if event_date:
                if not values.get("holiday_year"):
                    values["holiday_year"] = event_date.year
                if not values.get("payment_deadline"):
                    values["payment_deadline"] = event_date - timedelta(days=7)
        if any(
            values.get("state") != "draft"
            or values.get("reviewed_by_id")
            or values.get("reviewed_at")
            or values.get("revision", 1) != 1
            or values.get("is_frozen")
            for values in vals_list
        ):
            raise UserError(
                self.env._(
                    "Create a draft holiday occurrence and review it explicitly."
                )
            )
        return vals_list

    @api.constrains("holiday_year", "event_date", "payment_deadline")
    def _check_occurrence_dates(self):
        for event in self:
            if event.holiday_year != event.event_date.year:
                raise ValidationError(
                    self.env._("The holiday year must match the occurrence date year.")
                )
            if event.payment_deadline > event.event_date - timedelta(days=7):
                raise ValidationError(
                    self.env._(
                        "The THR payment deadline must be at least seven days before "
                        "the holiday."
                    )
                )

    def write(self, values):
        has_review_token = (
            self.env.context.get("_l10n_id_thr_event_review_write_token")
            is _EVENT_REVIEW_WRITE_TOKEN
        )
        has_finalize_token = (
            self.env.context.get("_l10n_id_thr_event_finalize_write_token")
            is _EVENT_FINALIZE_WRITE_TOKEN
        )
        if not has_review_token and not has_finalize_token and {
            "state",
            "reviewed_by_id",
            "reviewed_at",
            "revision",
            "is_frozen",
        }.intersection(values):
            raise UserError(
                self.env._("Review or finalize an occurrence through its workflow.")
            )

        data_fields = {
            "name",
            "holiday_year",
            "event_date",
            "payment_deadline",
            "company_id",
            "annual_guidance_reference",
            "annual_guidance_url",
        }
        data_changed = bool(data_fields.intersection(values))
        review_changed = "review_evidence" in values
        if not has_review_token and not has_finalize_token and (
            data_changed or review_changed
        ):
            if any(event.is_frozen for event in self):
                raise UserError(
                    self.env._(
                        "A confirmed THR occurrence is frozen. Correct it through an "
                        "explicit payslip replacement workflow."
                    )
                )
            for event in self:
                event_values = dict(values)
                if "event_date" in event_values and event_values["event_date"]:
                    event_date = fields.Date.to_date(event_values["event_date"])
                    if not event_values.get("holiday_year"):
                        event_values["holiday_year"] = event_date.year
                    if not event_values.get("payment_deadline"):
                        event_values["payment_deadline"] = event_date - timedelta(
                            days=7
                        )
                if data_changed:
                    event_values["revision"] = event.revision + 1
                    if "review_evidence" not in event_values:
                        event_values["review_evidence"] = False
                if event.state == "reviewed" and (data_changed or review_changed):
                    event_values.update(
                        {
                            "state": "draft",
                            "reviewed_by_id": False,
                            "reviewed_at": False,
                        }
                    )
                super(L10nIdPayrollThrEvent, event).write(event_values)
            return True
        return super().write(values)

    def action_review(self):
        for event in self:
            if event.state != "draft":
                raise UserError(
                    self.env._("Only a draft holiday occurrence can be reviewed.")
                )
            if not event.review_evidence or not event.review_evidence.strip():
                raise ValidationError(
                    self.env._("Enter evidence for the holiday occurrence review.")
                )
            if event.holiday_year >= 2027:
                guidance_url = (event.annual_guidance_url or "").strip()
                try:
                    parsed_url = urlparse(guidance_url)
                    host = (parsed_url.hostname or "").lower().rstrip(".")
                    port = parsed_url.port
                except ValueError:
                    parsed_url = None
                    host = ""
                    port = None
                official_hosts = {
                    "kemnaker.go.id",
                    "www.kemnaker.go.id",
                    "jdih.kemnaker.go.id",
                }
                if not (
                    (event.annual_guidance_reference or "").strip()
                    and parsed_url
                    and parsed_url.scheme == "https"
                    and host in official_hosts
                    and port in (None, 443)
                    and not parsed_url.username
                    and not parsed_url.password
                ):
                    raise ValidationError(
                        self.env._(
                            "For 2027 and later, cite the current annual THR guidance "
                            "from an official Kemnaker website before review."
                        )
                    )
            event.with_context(
                _l10n_id_thr_event_review_write_token=_EVENT_REVIEW_WRITE_TOKEN
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )
        return True

    def _mark_calculation_confirmed(self):
        for event in self:
            event.with_context(
                _l10n_id_thr_event_finalize_write_token=_EVENT_FINALIZE_WRITE_TOKEN
            ).write({"is_frozen": True})

    @api.ondelete(at_uninstall=False)
    def _prevent_reviewed_occurrence_deletion(self):
        if any(event.state == "reviewed" for event in self):
            raise UserError(
                self.env._("Reviewed holiday occurrences cannot be deleted.")
            )
