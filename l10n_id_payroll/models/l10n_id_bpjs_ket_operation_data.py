from odoo import fields, models


class BpjsKetOperationData(models.AbstractModel):
    _name = "l10n.id.bpjs.ket.operation.data"
    _description = "BPJS Ketenagakerjaan Operation Details"

    company_id = fields.Many2one(
        "res.company", required=True, default=lambda self: self.env.company,
        ondelete="restrict",
    )
    user_id = fields.Many2one(
        "res.users", string="Responsible", required=True, check_company=True,
        default=lambda self: self.env.user, ondelete="restrict",
        domain=[("share", "=", False)],
    )
    operation_type = fields.Selection(
        [
            ("employer_registration", "Employer Registration"),
            ("employer_update", "Employer Update"),
            ("participant_registration", "Participant Registration"),
            ("participant_change", "Participant Data Change"),
            ("employment_change", "Employment Change"),
            ("wage_change", "Wage Change"),
        ],
        required=True,
    )
    employee_id = fields.Many2one(
        "hr.employee", check_company=True, ondelete="restrict", index=True,
    )
    participant_field = fields.Char(
        string="Participant Field",
        copy=False,
        help="Name the single participant field being changed in this operation.",
    )
    participant_value = fields.Text(
        string="New Participant Value",
        copy=False,
        help="Enter only the new value for this worker and participant field.",
    )
    wage = fields.Float(string="New Monthly Wage (IDR)", digits=(16, 0))
    division = fields.Char(string="Division Code")
    npp = fields.Char(string="NPP")
    effective_date = fields.Date(required=True)
    description = fields.Char(required=True)
    source_evidence = fields.Text(required=True)
    deadline = fields.Date(string="Reporting Deadline", copy=False)
    deadline_source = fields.Char(
        string="Deadline Evidence", copy=False,
        help="Cite the current BPJS Ketenagakerjaan rule or agency instruction "
        "and how the date was determined.",
    )
    deadline_verified = fields.Boolean(
        string="Verified against BPJS Ketenagakerjaan requirements", copy=False,
    )
    agency_reference = fields.Char(copy=False)
    portal_evidence = fields.Text(copy=False)
    state = fields.Selection(
        [
            ("preparation", "Preparation"),
            ("submitted", "Submitted"),
            ("validated", "Validated"),
            ("finalized", "Finalized"),
            ("rejected", "Rejected"),
        ],
        required=True, default="preparation", readonly=True, copy=False,
    )
