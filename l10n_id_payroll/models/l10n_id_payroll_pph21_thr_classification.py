from datetime import date

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_CLASSIFICATION_REVIEW_TOKEN = object()


class L10nIdPayrollPph21ThrClassification(models.Model):
    _name = "l10n.id.payroll.pph21.thr.classification"
    _description = "Reviewed PPh 21 Classification for Monthly Non-Permanent THR"
    _order = "employer_id, effective_from desc, id desc"

    employer_id = fields.Many2one(
        "l10n.id.payroll.pph21.employer",
        required=True,
        ondelete="restrict",
        index=True,
    )
    classification = fields.Selection(
        [
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
        ],
        required=True,
    )
    effective_from = fields.Date(required=True, index=True)
    effective_to = fields.Date(index=True)
    state = fields.Selection(
        [("draft", "Draft"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        copy=False,
    )
    review_evidence = fields.Text(required=True)
    reviewed_by_id = fields.Many2one("res.users", readonly=True, copy=False)
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    _valid_period = models.Constraint(
        "CHECK (effective_to IS NULL OR effective_from <= effective_to)",
        "The effective end date cannot be earlier than the start date.",
    )
    _one_start_per_employer = models.UniqueIndex(
        "(employer_id, effective_from)",
        "A THR classification already starts on this date for the employer.",
    )

    @api.constrains("employer_id", "effective_from", "effective_to")
    def _check_company_mapping(self):
        for classification in self:
            if not classification.employer_id:
                continue
            classification_end = classification.effective_to or date.max
            mappings = classification.employer_id.mapping_ids.filtered(
                lambda mapping: (
                    mapping.date_start <= classification.effective_from
                    and (mapping.date_end or date.max) >= classification_end
                )
            )
            if not mappings:
                raise ValidationError(
                    self.env._(
                        "The THR tax classification period must be covered by a "
                        "company mapping for this PPh 21 employer."
                    )
                )

    def write(self, values):
        if self.filtered(lambda record: record.state == "reviewed") and values:
            raise UserError(
                self.env._(
                    "A reviewed THR tax classification is immutable. Create a new "
                    "effective-dated classification for a correction."
                )
            )
        if (
            "state" in values
            and values["state"] == "reviewed"
            and self.env.context.get("l10n_id_pph21_thr_classification_token")
            is not _CLASSIFICATION_REVIEW_TOKEN
        ):
            raise UserError(
                self.env._("Review a THR tax classification with its review action.")
            )
        return super().write(values)

    def action_review(self):
        for classification in self:
            if classification.state == "reviewed":
                continue
            if not classification.review_evidence.strip():
                raise UserError(
                    self.env._(
                        "Add tax-review evidence before approving the THR "
                        "classification."
                    )
                )
            overlap = self.search(
                [
                    ("id", "!=", classification.id),
                    ("employer_id", "=", classification.employer_id.id),
                    ("state", "=", "reviewed"),
                    (
                        "effective_from",
                        "<=",
                        classification.effective_to or "9999-12-31",
                    ),
                    "|",
                    ("effective_to", "=", False),
                    ("effective_to", ">=", classification.effective_from),
                ],
                limit=1,
            )
            if overlap:
                raise ValidationError(
                    self.env._(
                        "Another reviewed THR tax classification overlaps this "
                        "employer and effective period."
                    )
                )
            classification.with_context(
                l10n_id_pph21_thr_classification_token=_CLASSIFICATION_REVIEW_TOKEN
            ).write(
                {
                    "state": "reviewed",
                    "reviewed_by_id": self.env.user.id,
                    "reviewed_at": fields.Datetime.now(),
                }
            )

    @api.model
    def _get_for_period(self, employer, payment_date):
        payment_date = fields.Date.to_date(payment_date)
        records = self.search(
            [
                ("employer_id", "=", employer.id),
                ("state", "=", "reviewed"),
                ("effective_from", "<=", payment_date),
                "|",
                ("effective_to", "=", False),
                ("effective_to", ">=", payment_date),
            ]
        )
        if not records:
            raise UserError(
                self.env._(
                    "Review the PPh 21 taxable classification for monthly-paid "
                    "non-permanent THR before calculating withholding."
                )
            )
        if len(records) != 1:
            raise UserError(
                self.env._(
                    "Several reviewed PPh 21 THR classifications apply. Resolve "
                    "the overlapping effective periods."
                )
            )
        return records
