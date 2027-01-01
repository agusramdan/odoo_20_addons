from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BpjsKetOperation(models.Model):
    _name = "l10n.id.bpjs.ket.operation"
    _description = "BPJS Ketenagakerjaan Operation"
    _rec_name = "description"
    _order = "effective_date desc, id desc"
    _check_company_auto = True
    _inherit = "l10n.id.bpjs.ket.operation.data"

    history_ids = fields.One2many(
        "l10n.id.bpjs.ket.operation.history", "operation_id", readonly=True,
    )

    @api.constrains("state", "operation_type", "npp", "division", "employee_id", "wage")
    def _check_scope(self):
        for operation in self:
            employer = operation.operation_type in (
                "employer_registration", "employer_update",
            )
            if employer == bool(operation.employee_id):
                raise ValidationError(
                    self.env._("Select an employee only for worker operations.")
                )
            pending_registration = (
                operation.operation_type == "employer_registration"
                and operation.state not in ("validated", "finalized")
            )
            if not pending_registration and not (
                (operation.npp or "").strip() and (operation.division or "").strip()
            ):
                raise ValidationError(self.env._("Enter the NPP and division code."))
            if operation.operation_type == "wage_change":
                if operation.wage <= 0:
                    raise ValidationError(self.env._("Enter a positive monthly wage."))
            elif operation.wage:
                raise ValidationError(self.env._("Enter wages only for wage changes."))

    @api.constrains(
        "state", "operation_type", "participant_field", "participant_value",
    )
    def _check_participant_change(self):
        for operation in self:
            has_field = bool((operation.participant_field or "").strip())
            has_value = bool((operation.participant_value or "").strip())
            if operation.operation_type == "participant_change" and not (
                has_field and has_value
            ):
                raise ValidationError(self.env._(
                    "Enter the participant field and its new value."
                ))
            if operation.operation_type == "participant_registration":
                if has_field != has_value:
                    raise ValidationError(self.env._(
                        "Enter both participant field and value for registration."
                    ))
                if has_field and (
                    (operation.participant_field or "").strip().upper() != "KPJ"
                ):
                    raise ValidationError(self.env._(
                        "Only the KPJ can be recorded on a participant registration."
                    ))
            if operation.operation_type not in (
                "participant_registration", "participant_change",
            ) and (has_field or has_value):
                raise ValidationError(self.env._(
                    "Enter participant values only for participant data changes."
                ))

    @api.constrains("description", "source_evidence")
    def _check_source(self):
        for operation in self:
            if not (
                (operation.description or "").strip()
                and (operation.source_evidence or "").strip()
            ):
                raise ValidationError(
                    self.env._("Enter a description and source evidence.")
                )

    @api.onchange("operation_type")
    def _onchange_operation_type(self):
        if self.operation_type in ("employer_registration", "employer_update"):
            self.employee_id = False
        if self.operation_type != "wage_change":
            self.wage = 0

    @api.onchange("deadline", "deadline_source", "effective_date")
    def _onchange_deadline(self):
        self.deadline_verified = False

    @api.constrains("deadline", "deadline_verified", "deadline_source")
    def _check_deadline(self):
        for operation in self:
            if operation.deadline and not (
                operation.deadline_verified
                and (operation.deadline_source or "").strip()
            ):
                raise ValidationError(self.env._(
                    "Verify the deadline and cite its BPJS Ketenagakerjaan basis."
                ))

    @api.constrains("state", "agency_reference", "portal_evidence")
    def _check_portal_evidence(self):
        for operation in self:
            if operation.state != "preparation" and not (
                (operation.agency_reference or "").strip()
                and (operation.portal_evidence or "").strip()
            ):
                raise ValidationError(
                    self.env._("Enter the agency reference and portal evidence.")
                )

    @api.model
    def _prepare_create_values(self, vals_list):
        values = super()._prepare_create_values(vals_list)
        if any(vals.get("state") != "preparation" for vals in values):
            raise ValidationError(self.env._("Start an operation in preparation."))
        return values

    @api.model_create_multi
    def create(self, vals_list):
        operations = super().create(vals_list)
        operations._record_history()
        return operations

    def write(self, vals):
        self.check_access("write")
        if {"company_id", "employee_id", "operation_type"} & vals.keys():
            raise ValidationError(self.env._(
                "The company, employee and operation type are fixed after creation."
            ))
        if {"deadline", "deadline_source", "effective_date"} & vals.keys():
            vals = {"deadline_verified": False, **vals}
        transitions = {
            "preparation": ("submitted",),
            "submitted": ("validated", "rejected"),
            "validated": ("finalized", "rejected"),
        }
        for operation in self:
            if operation.state not in transitions:
                raise ValidationError(self.env._("Closed operations cannot be edited."))
            if "state" in vals and vals["state"] not in transitions[operation.state]:
                raise ValidationError(self.env._("Invalid portal status transition."))
            editable = {"state", "portal_evidence"}
            if (
                operation.operation_type == "employer_registration"
                and operation.state == "submitted"
            ):
                editable.update(("npp", "division"))
            if operation.state != "preparation" and set(vals) - editable:
                raise ValidationError(self.env._("Submitted details cannot be edited."))
        result = super().write(vals)
        self._record_history()
        return result

    def action_record_submission(self):
        self.write({"state": "submitted"})

    def action_record_validation(self):
        self.write({"state": "validated"})

    def action_record_finalization(self):
        self.write({"state": "finalized"})

    def action_record_rejection(self):
        self.write({"state": "rejected"})

    def _record_history(self):
        snapshots = self.read([
            "company_id", "user_id", "employee_id", "operation_type", "effective_date",
            "npp", "division", "description", "wage", "source_evidence", "deadline",
            "participant_field", "participant_value", "deadline_source",
            "deadline_verified", "agency_reference", "portal_evidence", "state",
        ], load=None)
        for snapshot in snapshots:
            snapshot["operation_id"] = snapshot.pop("id")
        # Only the server may append snapshots of access-checked operations.
        History = self.env["l10n.id.bpjs.ket.operation.history"]
        History.with_context({}).sudo().create(snapshots)
