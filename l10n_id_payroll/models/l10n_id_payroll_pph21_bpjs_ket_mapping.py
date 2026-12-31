from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

_RESULT_IDENTITIES = {
    "jht_employee": ("jht", "employee"),
    "jht_employer": ("jht", "employer"),
    "jkk_employer": ("jkk", "employer"),
    "jkm_employer": ("jkm", "employer"),
    "jp_employee": ("jp", "employee"),
    "jp_employer": ("jp", "employer"),
    "jht_employee_adjustment": ("jht", "employee"),
    "jht_employer_adjustment": ("jht", "employer"),
    "jkk_employer_adjustment": ("jkk", "employer"),
    "jkm_employer_adjustment": ("jkm", "employer"),
    "jp_employee_adjustment": ("jp", "employee"),
    "jp_employer_adjustment": ("jp", "employer"),
}

_MAPPING_FIELDS = {
    "employee_category",
    "payment_method",
    "result_kind",
    "program",
    "share",
    "classification",
}
_MAPPING_REVIEW_TOKEN = object()


class L10nIdPayrollPph21BpjsKetMapping(models.Model):
    _name = "l10n.id.payroll.pph21.bpjs.ket.mapping"
    _description = "PPh 21 BPJS Ketenagakerjaan Tax Mapping"
    _order = "employee_category, payment_method, result_kind, id"

    employee_category = fields.Selection(
        [("non_permanent", "Non-Permanent")],
        required=True,
        index=True,
    )
    payment_method = fields.Selection(
        [
            ("monthly", "Monthly"),
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("unit", "By Unit"),
            ("job_completion", "By Job Completion"),
        ],
        required=True,
        index=True,
    )
    result_kind = fields.Selection(
        [
            ("jht_employee", "JHT Employee"),
            ("jht_employer", "JHT Employer"),
            ("jkk_employer", "JKK Employer"),
            ("jkm_employer", "JKM Employer"),
            ("jp_employee", "JP Employee"),
            ("jp_employer", "JP Employer"),
            ("jht_employee_adjustment", "JHT Employee Adjustment"),
            ("jht_employer_adjustment", "JHT Employer Adjustment"),
            ("jkk_employer_adjustment", "JKK Employer Adjustment"),
            ("jkm_employer_adjustment", "JKM Employer Adjustment"),
            ("jp_employee_adjustment", "JP Employee Adjustment"),
            ("jp_employer_adjustment", "JP Employer Adjustment"),
        ],
        required=True,
        index=True,
    )
    program = fields.Selection(
        [("jht", "JHT"), ("jkk", "JKK"), ("jkm", "JKM"), ("jp", "JP")],
        required=True,
    )
    share = fields.Selection(
        [("employee", "Employee"), ("employer", "Employer")], required=True
    )
    classification = fields.Selection(
        [
            ("taxable_income", "Taxable Income"),
            ("non_taxable_income", "Non-Taxable Income"),
            ("permitted_deduction", "Legally Permitted Deduction"),
            ("outside_pph21", "Outside PPh 21"),
        ],
        required=True,
    )
    state = fields.Selection(
        [("draft", "Needs Review"), ("reviewed", "Reviewed")],
        required=True,
        default="draft",
        readonly=True,
        copy=False,
        index=True,
    )
    reviewed_by_id = fields.Many2one(
        "res.users", readonly=True, copy=False, ondelete="restrict"
    )
    reviewed_at = fields.Datetime(readonly=True, copy=False)

    _unique_mapping = models.UniqueIndex(
        "(employee_category, payment_method, result_kind)",
        "A BPJS result can have only one PPh mapping for each employee category and "
        "payment method.",
    )

    @api.constrains("result_kind", "program", "share")
    def _check_result_identity(self):
        for mapping in self:
            if (mapping.program, mapping.share) != _RESULT_IDENTITIES[
                mapping.result_kind
            ]:
                raise ValidationError(
                    self.env._(
                        "The BPJS program and share must match the selected semantic "
                        "result kind."
                    )
                )

    @api.model
    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(values.get("state", "draft") != "draft" for values in vals_list):
            raise UserError(
                self.env._("Create a BPJS tax mapping as Needs Review, then review it.")
            )
        return vals_list

    def write(self, values):
        is_review_action = (
            self.env.context.get("pph21_bpjs_ket_review_token") is _MAPPING_REVIEW_TOKEN
        )
        if "state" in values and not is_review_action:
            raise UserError(
                self.env._("Use the review action to change a BPJS tax mapping state.")
            )
        if not is_review_action and _MAPPING_FIELDS.intersection(values):
            values = {
                **values,
                "state": "draft",
                "reviewed_by_id": False,
                "reviewed_at": False,
            }
        elif not is_review_action and {"reviewed_by_id", "reviewed_at"}.intersection(
            values
        ):
            raise UserError(
                self.env._(
                    "Use the review action to set BPJS tax mapping review details."
                )
            )
        return super().write(values)

    def action_review(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(
                self.env._("Only a BPJS tax mapping that needs review can be reviewed.")
            )
        self.with_context(pph21_bpjs_ket_review_token=_MAPPING_REVIEW_TOKEN).write(
            {
                "state": "reviewed",
                "reviewed_by_id": self.env.user.id,
                "reviewed_at": self.env.cr.now(),
            }
        )

    @api.model
    def _get_nonpermanent_classification(
        self,
        payment_method,
        result_kind,
        program,
        share,
        mappings_by_key=None,
    ):
        if (program, share) != _RESULT_IDENTITIES.get(result_kind):
            raise UserError(
                self.env._(
                    "BPJS result metadata does not match its semantic result kind."
                )
            )
        if mappings_by_key is None:
            mappings = self.search(
                [
                    ("employee_category", "=", "non_permanent"),
                    ("payment_method", "=", payment_method),
                    ("result_kind", "=", result_kind),
                    ("program", "=", program),
                    ("share", "=", share),
                    ("state", "=", "reviewed"),
                ],
                limit=2,
            )
            classification = mappings.classification if len(mappings) == 1 else False
        else:
            classification = mappings_by_key.get(
                (payment_method, result_kind, program, share)
            )
        if not classification:
            raise UserError(
                self.env._(
                    "Add and review the BPJS Ketenagakerjaan tax mapping for "
                    "non-permanent %(method)s "
                    "payments and the %(program)s %(share)s result.",
                    method=dict(self._fields["payment_method"].selection).get(
                        payment_method, payment_method
                    ),
                    program=program.upper(),
                    share=share,
                )
            )
        return classification
