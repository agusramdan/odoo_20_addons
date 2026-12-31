from odoo import api, fields, models
from odoo.exceptions import ValidationError


class BpjsKesOperation(models.Model):
    _name = "l10n.id.bpjs.kes.operation"
    _inherit = "l10n.id.bpjs.kes.operation.data"
    _description = "BPJS Kesehatan Operation"
    _rec_name = "description"
    _order = "effective_date desc, id desc"
    _check_company_auto = True

    history_ids = fields.One2many(
        "l10n.id.bpjs.kes.operation.history",
        "operation_id",
        readonly=True,
        copy=False,
    )

    @api.constrains("operation_type", "employee_id", "wage")
    def _check_operation_scope(self):
        for operation in self:
            employer = operation.operation_type in (
                "employer_registration", "employer_update",
            )
            if employer == bool(operation.employee_id):
                raise ValidationError(
                    self.env._("Select an employee only for participant operations.")
                )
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
            if operation.operation_type == "participant_change":
                if not (has_field and has_value):
                    raise ValidationError(self.env._(
                        "Enter the participant field and its new value."
                    ))
            elif has_field or has_value:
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
            if operation.state == "preparation":
                editable.update(
                    {
                        "user_id", "wage", "effective_date", "description",
                        "source_evidence", "agency_reference", "participant_field",
                        "participant_value",
                    }
                )
            else:
                editable.add("agency_reference")
            if set(vals) - editable:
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
        snapshots = self.read(
            [
                "company_id", "user_id", "employee_id", "operation_type", "wage",
                "effective_date", "description", "source_evidence", "deadline",
                "participant_field", "participant_value", "agency_reference",
                "portal_evidence", "state",
            ],
            load=None,
        )
        for snapshot in snapshots:
            snapshot["operation_id"] = snapshot.pop("id")
        # Access is checked on the source operation before the server appends snapshots.
        self.env["l10n.id.bpjs.kes.operation.history"].sudo().create(snapshots)
