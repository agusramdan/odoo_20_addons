import hashlib
import re

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.binary import BinaryBytes

from ..models.l10n_id_bpa1_template import IDENTITY


class Bpa1Export(models.TransientModel):
    _name = "l10n.id.bpa1.export"
    _description = "Prepare BPA1 Final Period Export"

    employer_id = fields.Many2one("l10n.id.payroll.pph21.employer", required=True)
    tax_year = fields.Integer(required=True)
    line_ids = fields.One2many("l10n.id.bpa1.export.line", "export_id", string="Final Period Rows")
    ready_count = fields.Integer(compute="_compute_preview")
    blocked_rows = fields.Text(compute="_compute_preview")
    allow_partial = fields.Boolean(string="Export eligible rows only (partial)")
    verified = fields.Boolean(compute="_compute_verified")

    def _compute_verified(self):
        release = self.env["l10n.id.bpa1.template"].search([], limit=1)
        for wizard in self:
            wizard.verified = bool(release and release.officially_verified)

    @api.depends(
        "employer_id", "tax_year", "line_ids.final_snapshot_id",
        "line_ids.status_of_withholding", "line_ids.tax_period_month_start",
        "line_ids.tax_period_month_end", "line_ids.number_of_months",
        "line_ids.work_for_second_employer", "line_ids.gross_up_opt",
        "line_ids.tax_certificate", "line_ids.tax_object_code",
        "line_ids.metadata_confirmed", "line_ids.review_evidence",
    )
    def _compute_preview(self):
        for wizard in self:
            results = wizard._preflight()
            wizard.ready_count = sum(bool(result["payload"]) for result in results)
            wizard.blocked_rows = "\n".join(
                f"{wizard._row_label(row)}: {', '.join(result['errors'])}"
                for row, result in zip(wizard.line_ids, results)
                if result["errors"]
            )

    def _row_label(self, line):
        snapshot = line.final_snapshot_id
        if snapshot:
            return self.env._("%(employee)s (snapshot %(snapshot)s)", employee=snapshot.employee_id.display_name, snapshot=snapshot.id)
        return self.env._("Unselected BPA1 row")

    def _preflight(self):
        self.ensure_one()
        results = []
        seen = set()
        for line in self.line_ids:
            result = line._preflight()
            source = line.final_snapshot_id
            if source and source.id in seen:
                result["errors"].append(self.env._("The final snapshot is selected more than once."))
                result["payload"] = {}
                result["lines"] = []
            elif source:
                seen.add(source.id)
            if source and self.employer_id and source.employer_id != self.employer_id:
                result["errors"].append(self.env._("The snapshot belongs to a different withholding employer."))
                result["payload"] = {}
                result["lines"] = []
            if source and self.tax_year and source.tax_year != self.tax_year:
                result["errors"].append(self.env._("The snapshot belongs to a different tax year."))
                result["payload"] = {}
                result["lines"] = []
            result["errors"] = list(dict.fromkeys(result["errors"]))
            if result["errors"]:
                result["payload"] = {}
            results.append(result)
        return results

    def action_generate(self):
        self.ensure_one()
        self.check_access("read")
        self.employer_id.check_access("read")
        results = self._preflight()
        ready = [(line, result) for line, result in zip(self.line_ids, results) if result["payload"]]
        blocked = [
            f"{self._row_label(line)}: {', '.join(result['errors'])}"
            for line, result in zip(self.line_ids, results) if result["errors"]
        ]
        if not ready:
            raise UserError(self.env._("No eligible BPA1 rows. Review the blocked rows first."))
        if blocked and not self.allow_partial:
            raise UserError(self.env._("Review the blocked rows and explicitly approve a partial BPA1 batch."))
        release = self.env["l10n.id.bpa1.template"].search([], limit=1)
        if not release or release.state != "reviewed" or not release._verified_layout():
            raise UserError(self.env._("A reviewed, verified current BPA1 template pair is required."))
        payer_tin = self.employer_id.npwp
        if not re.fullmatch(r"[0-9]{16}", payer_tin or ""):
            raise UserError(self.env._("The withholding employer has no valid canonical NPWP."))
        xml = release._render(payer_tin, [result["payload"] for _line, result in ready])
        file_checksum = hashlib.sha256(xml).hexdigest()
        final_snapshots = self.env["l10n.id.payroll.pph21.calculation.snapshot"].browse([
            line.final_snapshot_id.id for line, _result in ready
        ])
        source_snapshots = self.env["l10n.id.payroll.pph21.calculation.snapshot"].browse(
            sorted({snapshot_id for _line, result in ready for snapshot_id in result["snapshot_ids"]})
        )
        row_values = []
        line_values = []
        for wizard_line, result in ready:
            row_values.append({
                "final_snapshot_id": wizard_line.final_snapshot_id.id,
                "status_of_withholding": wizard_line.status_of_withholding,
                "tax_period_month_start": wizard_line.tax_period_month_start,
                "tax_period_month_end": wizard_line.tax_period_month_end,
                "number_of_months": wizard_line.number_of_months,
                "work_for_second_employer": wizard_line.work_for_second_employer,
                "gross_up_opt": wizard_line.gross_up_opt,
                "tax_certificate": wizard_line.tax_certificate,
                "tax_object_code": wizard_line.tax_object_code,
                "metadata_confirmed": wizard_line.metadata_confirmed,
                "review_evidence": wizard_line.review_evidence.strip(),
                "reviewed_by_id": self.env.uid,
                "reviewed_at": fields.Datetime.now(),
                "row_values": result["payload"],
            })
            line_values.extend(result["lines"])
        batch = self.env["l10n.id.bpa1.batch"]._create_export({
            "employer_id": self.employer_id.id,
            "tax_year": self.tax_year,
            "generated_by_id": self.env.uid,
            "generated_at": fields.Datetime.now(),
            "final_snapshot_ids": [Command.set(final_snapshots.ids)],
            "snapshot_ids": [Command.set(source_snapshots.ids)],
            "filename": f"BPA1-{self.tax_year}{'-partial' if blocked else ''}-{file_checksum[:12]}.xml",
            "xml_file": BinaryBytes(xml),
            "file_checksum": file_checksum,
            "template_id": release.id,
            "template_identity": IDENTITY,
            "template_checksum": release.checksum,
            "converter_checksum": release.converter_checksum,
            "is_partial": bool(blocked),
            "blocked_rows": "\n".join(blocked),
        }, row_values, line_values)
        return {"type": "ir.actions.act_window", "res_model": batch._name, "res_id": batch.id, "views": [(False, "form")]}


class Bpa1ExportLine(models.TransientModel):
    _name = "l10n.id.bpa1.export.line"
    _description = "BPA1 Export Recipient Review"
    _order = "id"

    export_id = fields.Many2one("l10n.id.bpa1.export", required=True, ondelete="cascade")
    final_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot", required=True,
    )
    status_of_withholding = fields.Selection([
        ("FullYear", "Full Year"), ("PartialYear", "Partial Year"), ("Annualized", "Annualized"),
    ], required=True)
    tax_period_month_start = fields.Integer(required=True)
    tax_period_month_end = fields.Integer(required=True)
    number_of_months = fields.Integer(default=0)
    work_for_second_employer = fields.Selection([("Yes", "Yes"), ("No", "No")], required=True)
    gross_up_opt = fields.Selection([("Yes", "Yes"), ("No", "No")], required=True)
    tax_certificate = fields.Selection([
        ("N/A", "No Special Tax Certificate"), ("DTP", "DTP"), ("ETC", "ETC"),
    ], required=True)
    tax_object_code = fields.Char(required=True, default="21-100-01")
    metadata_confirmed = fields.Boolean(string="I verified these BPA1 options", default=False)
    review_evidence = fields.Text(string="Review Evidence", help="Cite the employer source used to confirm this row's five BPA1 options.")
    preflight_message = fields.Text(compute="_compute_preflight_message")
    is_ready = fields.Boolean(compute="_compute_preflight_message")

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        Snapshot = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        for values in vals_list:
            values = dict(values)
            source = Snapshot.browse(values.get("final_snapshot_id"))
            if source:
                values.setdefault("tax_period_month_start", source.tax_subject_start_date.month)
                values.setdefault("tax_period_month_end", source.payment_date.month)
            prepared.append(values)
        return super().create(prepared)

    @api.onchange("final_snapshot_id")
    def _onchange_final_snapshot(self):
        for line in self:
            if line.final_snapshot_id:
                line.tax_period_month_start = line.final_snapshot_id.tax_subject_start_date.month
                line.tax_period_month_end = line.final_snapshot_id.payment_date.month

    @api.depends(
        "final_snapshot_id", "status_of_withholding", "tax_period_month_start",
        "tax_period_month_end", "number_of_months", "work_for_second_employer",
        "gross_up_opt", "tax_certificate", "tax_object_code", "metadata_confirmed",
        "review_evidence",
    )
    def _compute_preflight_message(self):
        for line in self:
            result = line._preflight()
            line.preflight_message = ", ".join(result["errors"])
            line.is_ready = bool(result["payload"])

    def _preflight(self):
        self.ensure_one()
        result = {"errors": [], "snapshots": self.env["l10n.id.payroll.pph21.calculation.snapshot"], "snapshot_ids": [], "lines": [], "payload": {}}
        source = self.final_snapshot_id
        if not source:
            result["errors"].append(self.env._("Select a final-period PPh 21 snapshot."))
            return result
        source.check_access("read")
        source.employer_id.check_access("read")
        if source.employee_category != "permanent" or source.payment_method != "monthly" or source.calculation_method != "final_reconciliation":
            result["errors"].append(self.env._("BPA1 requires a permanent employee final-period snapshot."))
        if source.tax_period.year != source.tax_year or source.payment_date.year != source.tax_year or source.tax_period != source.payment_date.replace(day=1):
            result["errors"].append(self.env._("Invalid final snapshot tax period."))
        if source.currency_id != self.env.ref("base.IDR") or source.tax_subject_start_date.year != source.tax_year or source.tax_subject_end_date.year != source.tax_year or not source.tax_subject_start_date <= source.payment_date <= source.tax_subject_end_date:
            result["errors"].append(self.env._("Invalid final snapshot scope or currency."))
        if source.tax_id_state != "valid" or source.tax_id_type not in ("nik", "npwp") or not re.fullmatch(r"(?!0{16})[0-9]{16}", source.tax_id_number or ""):
            result["errors"].append(self.env._("Invalid recipient NIK/NPWP."))
        if not re.fullmatch(r"[0-9]{16}", source.employer_npwp or "") or source.employer_npwp != source.employer_id.npwp:
            result["errors"].append(self.env._("Invalid payer NPWP or snapshot employer identity."))
        if not re.fullmatch(r"[0-9]{22}", source.nitku or "") or not source.nitku.startswith(source.employer_npwp or "!"):
            result["errors"].append(self.env._("Invalid payer NITKU."))
        if not re.fullmatch(r"(?:TK|K|HB)/[0-3]", source.ptkp_code or ""):
            result["errors"].append(self.env._("Invalid BPA1 PTKP status."))
        if not (source.bpmp_position or "").strip():
            result["errors"].append(self.env._("Missing confirmed employee position."))
        if source.withholding_multiplier != 1 or source.tax_amount_before_multiplier < 0 or not source.tax_amount_before_multiplier.is_integer():
            result["errors"].append(self.env._("Unsupported annual Article 21 tax amount."))

        snapshots = self._source_snapshots(source)
        if source not in snapshots:
            result["errors"].append(self.env._("The selected final snapshot is refunded or replaced."))
        active_finals = snapshots.filtered(lambda snapshot: snapshot.calculation_method == "final_reconciliation")
        if len(active_finals) != 1 or source not in active_finals:
            result["errors"].append(self.env._("Select the active final snapshot for this employee, employer NPWP and tax year."))
        later = self._later_month_snapshots(source)
        if later:
            result["errors"].append(self.env._("An active monthly snapshot follows the selected final period."))
        if snapshots:
            result["snapshots"] = snapshots
            result["snapshot_ids"] = snapshots.ids
            if any(
                snapshot.currency_id != self.env.ref("base.IDR")
                or snapshot.employer_npwp != source.employer_npwp
                for snapshot in snapshots
            ):
                result["errors"].append(self.env._("A source snapshot has a different currency or payer NPWP."))

        if self.tax_object_code != "21-100-01":
            result["errors"].append(self.env._("Only BPA1 tax object code 21-100-01 is supported."))
        if not (1 <= self.tax_period_month_start <= 12 and 1 <= self.tax_period_month_end <= 12 and self.tax_period_month_start <= self.tax_period_month_end):
            result["errors"].append(self.env._("Enter a valid BPA1 month start and end."))
        if self.tax_period_month_start != source.tax_subject_start_date.month or self.tax_period_month_end != source.payment_date.month:
            result["errors"].append(self.env._("BPA1 months must match the confirmed subject start and final period."))
        if self.status_of_withholding == "Annualized":
            if not 1 <= self.number_of_months <= 12:
                result["errors"].append(self.env._("Annualized BPA1 requires 1 to 12 worked months."))
        elif self.number_of_months != 0:
            result["errors"].append(self.env._("Number of months must be zero unless withholding is annualized."))
        if self.work_for_second_employer not in ("Yes", "No"):
            result["errors"].append(self.env._("Confirm whether the employee worked for a second employer."))
        if self.gross_up_opt not in ("Yes", "No"):
            result["errors"].append(self.env._("Confirm the gross-up option."))
        if self.tax_certificate != "N/A":
            result["errors"].append(self.env._("DTP and ETC certificates are not enabled by the verified BPA1 mapping."))
        if not self.metadata_confirmed or not (self.review_evidence or "").strip():
            result["errors"].append(self.env._("Confirm all five BPA1 options and cite the review evidence."))

        prior = source.prior_employer_certificate_ids
        if any(certificate.tax_year != source.tax_year for certificate in prior):
            result["errors"].append(self.env._("A prior-employer certificate has a different tax year."))
        if any(certificate.special_facility_manual_review for certificate in prior):
            result["errors"].append(self.env._("Prior certificates with special facilities need manual review."))
        included = prior.filtered(lambda certificate: certificate.combine_choice == "include")
        if len(included) > 1:
            result["errors"].append(self.env._("Only one included prior-employer certificate is supported."))
        if prior and self.work_for_second_employer == "No":
            result["errors"].append(self.env._("Prior-employer evidence conflicts with the second-employer answer."))
        if included and self.work_for_second_employer != "Yes":
            result["errors"].append(self.env._("Included prior-employer income requires the second-employer answer."))
        if included and not (included.certificate_number or "").strip():
            result["errors"].append(self.env._("Enter the included prior-employer certificate number."))
        previous_certificate = included[:1].certificate_number if included else None

        if snapshots:
            line_result = self._resolve_source_lines(source, snapshots)
            result["lines"] = line_result["lines"]
            result["errors"].extend(line_result["errors"])
            component_values = line_result["component_values"]
        else:
            component_values = {}
        result["errors"] = list(dict.fromkeys(result["errors"]))
        if result["errors"]:
            return result
        values = {
            "WorkForSecondEmployer": self.work_for_second_employer,
            "TaxPeriodMonthStart": str(self.tax_period_month_start),
            "TaxPeriodMonthEnd": str(self.tax_period_month_end),
            "TaxPeriodYear": str(source.tax_year),
            "CounterpartOpt": "Resident",
            "CounterpartPassport": None,
            "CounterpartTin": source.tax_id_number,
            "TaxExemptOpt": source.ptkp_code,
            "StatusOfWithholding": self.status_of_withholding,
            "CounterpartPosition": source.bpmp_position.strip(),
            "TaxObjectCode": "21-100-01",
            "NumberOfMonths": str(self.number_of_months),
            "GrossUpOpt": self.gross_up_opt,
            "PrevWhTaxSlip": previous_certificate,
            "TaxCertificate": self.tax_certificate,
            "Article21IncomeTax": self._format_amount(source.tax_amount_before_multiplier * source.withholding_multiplier, source.currency_id),
            "IDPlaceOfBusinessActivity": source.nitku,
            "WithholdingDate": source.payment_date.isoformat(),
        }
        for component, amount in component_values.items():
            values[component] = self._format_amount(amount, source.currency_id)
        result["payload"] = values
        return result

    def _source_snapshots(self, source):
        Snapshot = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        snapshots = Snapshot.search([
            ("employee_id", "=", source.employee_id.id),
            ("employer_id", "=", source.employer_id.id),
            ("tax_year", "=", source.tax_year),
            ("tax_period", "<=", source.tax_period),
            ("employee_category", "=", "permanent"),
            ("payment_method", "=", "monthly"),
            ("calculation_method", "in", ["monthly_ter", "final_reconciliation"]),
        ], order="tax_period, id")
        return snapshots.sudo().filtered(
            lambda snapshot: snapshot.payslip_id.state == "done" and snapshot.payslip_id.refunded_id.state != "done"
        ).with_env(self.env)

    def _later_month_snapshots(self, source):
        Snapshot = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        later = Snapshot.search([
            ("employee_id", "=", source.employee_id.id),
            ("employer_id", "=", source.employer_id.id),
            ("tax_year", "=", source.tax_year),
            ("tax_period", ">", source.tax_period),
            ("employee_category", "=", "permanent"),
            ("payment_method", "=", "monthly"),
            ("calculation_method", "=", "monthly_ter"),
        ])
        return later.sudo().filtered(
            lambda snapshot: snapshot.payslip_id.state == "done" and snapshot.payslip_id.refunded_id.state != "done"
        ).with_env(self.env)

    def _resolve_source_lines(self, final_snapshot, snapshots):
        result = {"errors": [], "lines": [], "component_values": {}}
        source_lines = snapshots.mapped("source_line_ids")
        if not source_lines:
            result["errors"].append(self.env._("No confirmed payroll source values are available."))
            return result
        rule_codes = list(set(source_lines.mapped("rule_code")))
        company_ids = snapshots.mapped("paying_company_id").ids
        mappings = self.env["l10n.id.bpa1.rule.mapping"].search([
            ("employer_id", "=", final_snapshot.employer_id.id),
            ("company_id", "in", company_ids),
            ("rule_code", "in", rule_codes),
        ], order="id desc")
        latest = {}
        for mapping in mappings:
            latest.setdefault((mapping.company_id.id, mapping.rule_code), mapping)
        component_values = result["component_values"]
        for line in source_lines.sorted(key=lambda item: (item.snapshot_id.id, item.sequence, item.id)):
            mapping = latest.get((line.snapshot_id.paying_company_id.id, line.rule_code))
            if not mapping:
                result["errors"].append(self.env._("Unmapped payroll rule %(code)s in snapshot %(snapshot)s.", code=line.rule_code, snapshot=line.snapshot_id.id))
                continue
            if mapping.state != "reviewed":
                result["errors"].append(self.env._("Unreviewed BPA1 mapping for payroll rule %(code)s.", code=line.rule_code))
                continue
            mapped_amount = 0.0
            if mapping.mapping_type == "component":
                signed_amount = line.amount * (1.0 if mapping.amount_multiplier == "1" else -1.0)
                mapped_amount = line.currency_id.round(signed_amount)
                if abs(signed_amount - mapped_amount) > 0.000001:
                    result["errors"].append(self.env._("Payroll rule %(code)s has an unsupported fractional amount.", code=line.rule_code))
                if mapped_amount < 0:
                    result["errors"].append(self.env._("BPA1 component mapping for %(code)s produces a negative amount.", code=line.rule_code))
                component_values[mapping.component] = component_values.get(mapping.component, 0.0) + mapped_amount
            result["lines"].append({
                "final_snapshot_id": final_snapshot.id,
                "snapshot_id": line.snapshot_id.id,
                "source_line_id": line.id,
                "mapping_id": mapping.id,
                "rule_code": line.rule_code,
                "source_amount": line.amount,
                "mapping_type": mapping.mapping_type,
                "amount_multiplier": mapping.amount_multiplier,
                "resolved_amount": mapped_amount,
                "exclusion_reason": mapping.exclusion_reason or False,
            })
        for component, amount in component_values.items():
            component_values[component] = final_snapshot.currency_id.round(amount)
        return result

    def _format_amount(self, amount, currency):
        amount = currency.round(amount)
        if not amount.is_integer():
            raise UserError(self.env._("BPA1 only supports whole IDR amounts."))
        return str(int(amount))
