import hashlib
import re

from odoo import Command, api, fields, models
from odoo.exceptions import UserError
from odoo.tools.binary import BinaryBytes

from ..models.l10n_id_bpa1_template import IDENTITY


class Bpa1Export(models.TransientModel):
    _name = "l10n.id.bpa1.export"
    _description = "Prepare BPA1 Final Period Export"

    final_snapshot_id = fields.Many2one(
        "l10n.id.payroll.pph21.calculation.snapshot", required=True
    )
    status_of_withholding = fields.Selection(
        [
            ("FullYear", "Full Year"),
            ("PartialYear", "Partial Year"),
            ("Annualized", "Annualized"),
        ],
        required=True,
    )
    tax_period_month_start = fields.Integer(required=True)
    tax_period_month_end = fields.Integer(required=True)
    number_of_months = fields.Integer(default=0)
    work_for_second_employer = fields.Selection(
        [("Yes", "Yes"), ("No", "No")], required=True
    )
    gross_up_opt = fields.Selection([("Yes", "Yes"), ("No", "No")], required=True)
    tax_certificate = fields.Selection(
        [("N/A", "No Special Tax Certificate"), ("DTP", "DTP"), ("ETC", "ETC")],
        required=True,
    )
    tax_object_code = fields.Char(required=True, default="21-100-01")
    metadata_confirmed = fields.Boolean(
        string="I verified the annual period and BPA1 options", default=False
    )
    review_evidence = fields.Text(
        string="Review Evidence",
        help="Reference the employer source used for the options above.",
    )
    ready_count = fields.Integer(compute="_compute_preview")
    blocked_rows = fields.Text(compute="_compute_preview")
    verified = fields.Boolean(compute="_compute_verified")

    @api.model_create_multi
    def create(self, vals_list):
        prepared = []
        Snapshot = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        for values in vals_list:
            values = dict(values)
            source = Snapshot.browse(values.get("final_snapshot_id"))
            if source:
                values.setdefault(
                    "tax_period_month_start", source.tax_subject_start_date.month
                )
                values.setdefault("tax_period_month_end", source.payment_date.month)
            prepared.append(values)
        return super().create(prepared)

    @api.depends(
        "final_snapshot_id",
        "status_of_withholding",
        "tax_period_month_start",
        "tax_period_month_end",
        "number_of_months",
        "work_for_second_employer",
        "gross_up_opt",
        "tax_certificate",
        "tax_object_code",
        "metadata_confirmed",
        "review_evidence",
    )
    def _compute_preview(self):
        for wizard in self:
            result = wizard._preflight()
            wizard.blocked_rows = "\n".join(result["errors"])
            wizard.ready_count = 1 if result["payload"] and not result["errors"] else 0

    def _compute_verified(self):
        release = self.env["l10n.id.bpa1.template"].search([], limit=1)
        for wizard in self:
            wizard.verified = bool(release and release.officially_verified)

    @api.onchange("final_snapshot_id")
    def _onchange_final_snapshot(self):
        for wizard in self:
            source = wizard.final_snapshot_id
            if source:
                wizard.tax_period_month_start = source.tax_subject_start_date.month
                wizard.tax_period_month_end = source.payment_date.month

    def _preflight(self):
        self.ensure_one()
        result = {
            "errors": [],
            "snapshots": self.env["l10n.id.payroll.pph21.calculation.snapshot"],
            "lines": [],
            "payload": {},
        }
        source = self.final_snapshot_id
        if not source:
            result["errors"].append(
                self.env._("Select a final-period PPh 21 snapshot.")
            )
            return result
        source.check_access("read")
        source.employer_id.check_access("read")
        if source.paying_company_id not in self.env.companies:
            result["errors"].append(
                self.env._("Select a snapshot in an active company.")
            )
        if (
            source.employee_category != "permanent"
            or source.payment_method != "monthly"
            or source.calculation_method != "final_reconciliation"
        ):
            result["errors"].append(
                self.env._("BPA1 requires a permanent employee final-period snapshot.")
            )
        if (
            source.tax_period.year != source.tax_year
            or source.payment_date.year != source.tax_year
            or source.tax_period != source.payment_date.replace(day=1)
        ):
            result["errors"].append(self.env._("Invalid final snapshot tax period."))
        if (
            source.currency_id != self.env.ref("base.IDR")
            or source.tax_subject_start_date.year != source.tax_year
            or source.tax_subject_end_date.year != source.tax_year
            or not source.tax_subject_start_date <= source.payment_date
        ):
            result["errors"].append(
                self.env._("Invalid final snapshot scope or currency.")
            )
        # Confirmed PPh 21 snapshots can only be produced for domestic
        # residents; the base calculation readiness guard rejects nonresidents.
        # Keep BPA1 export within snapshot and assigned-employer access instead
        # of reading the restricted employee profile from here.
        if (
            source.tax_id_state != "valid"
            or source.tax_id_type not in ("nik", "npwp")
            or not re.fullmatch(r"(?!0{16})[0-9]{16}", source.tax_id_number or "")
        ):
            result["errors"].append(self.env._("Invalid recipient NIK/NPWP."))
        payer_npwp = source.employer_npwp or ""
        if not re.fullmatch(r"[0-9]{15,16}", payer_npwp) or set(payer_npwp) == {"0"}:
            result["errors"].append(self.env._("Invalid payer NPWP."))
        canonical_payer_npwp = f"0{payer_npwp}" if len(payer_npwp) == 15 else payer_npwp
        if not re.fullmatch(r"[0-9]{22}", source.nitku or "") or not (
            source.nitku or ""
        ).startswith(canonical_payer_npwp or "!"):
            result["errors"].append(self.env._("Invalid payer NITKU."))
        if not re.fullmatch(r"(?:TK|K|HB)/[0-3]", source.ptkp_code or ""):
            result["errors"].append(self.env._("Invalid BPA1 PTKP status."))
        if not (source.bpmp_position or "").strip():
            result["errors"].append(self.env._("Missing confirmed employee position."))

        snapshots = self._source_snapshots(source)
        if source not in snapshots:
            result["errors"].append(
                self.env._("The selected final snapshot is refunded or replaced.")
            )
        active_finals = snapshots.filtered(
            lambda snapshot: snapshot.calculation_method == "final_reconciliation"
        )
        if len(active_finals) != 1 or source not in active_finals:
            result["errors"].append(
                self.env._(
                    "Select the active final snapshot for this employee and year."
                )
            )
        later_months = self._later_month_snapshots(source)
        if later_months:
            result["errors"].append(
                self.env._(
                    "An active monthly snapshot follows the selected final period."
                )
            )
        if snapshots:
            result["snapshots"] = snapshots

        if self.tax_object_code != "21-100-01":
            result["errors"].append(
                self.env._("Only BPA1 tax object code 21-100-01 is supported.")
            )
        if not 1 <= self.tax_period_month_start <= 12 or not (
            1 <= self.tax_period_month_end <= 12
        ) or self.tax_period_month_start > self.tax_period_month_end:
            result["errors"].append(
                self.env._("Enter a valid BPA1 month start and end.")
            )
        if (
            self.tax_period_month_start != source.tax_subject_start_date.month
            or self.tax_period_month_end != source.payment_date.month
        ):
            result["errors"].append(
                self.env._(
                    "BPA1 months must match the confirmed subject start "
                    "and final period."
                )
            )
        if self.status_of_withholding == "Annualized":
            if not 1 <= self.number_of_months <= 12:
                result["errors"].append(
                    self.env._("Annualized BPA1 requires 1 to 12 worked months.")
                )
        elif self.number_of_months != 0:
            result["errors"].append(
                self.env._(
                    "Number of months must be zero unless withholding is annualized."
                )
            )
        if self.work_for_second_employer not in ("Yes", "No"):
            result["errors"].append(
                self.env._("Confirm whether the employee worked for a second employer.")
            )
        if self.gross_up_opt not in ("Yes", "No"):
            result["errors"].append(self.env._("Confirm the gross-up option."))
        if self.tax_certificate != "N/A":
            result["errors"].append(
                self.env._(
                    "DTP and ETC tax certificates need a separately verified layout."
                )
            )
        if not self.metadata_confirmed or not (self.review_evidence or "").strip():
            result["errors"].append(
                self.env._("Confirm the BPA1 options and cite the review evidence.")
            )

        prior_certificates = source.prior_employer_certificate_ids
        if any(
            certificate.tax_year != source.tax_year
            for certificate in prior_certificates
        ):
            result["errors"].append(
                self.env._("A prior-employer certificate has a different tax year.")
            )
        if any(
            certificate.special_facility_manual_review
            for certificate in prior_certificates
        ):
            result["errors"].append(
                self.env._(
                    "Prior certificates with special facilities need manual review."
                )
            )
        included = prior_certificates.filtered(
            lambda certificate: certificate.combine_choice == "include"
        )
        if len(included) > 1:
            result["errors"].append(
                self.env._("Only one included prior-employer certificate is supported.")
            )
        if prior_certificates and self.work_for_second_employer == "No":
            result["errors"].append(
                self.env._(
                    "Prior-employer certificate evidence conflicts with "
                    "the BPA1 employer answer."
                )
            )
        if included and self.work_for_second_employer != "Yes":
            result["errors"].append(
                self.env._(
                    "Included prior-employer income requires the "
                    "second-employer answer."
                )
            )
        if included and not (included.certificate_number or "").strip():
            result["errors"].append(
                self.env._("Enter the included prior-employer certificate number.")
            )
        previous_certificate = included[:1].certificate_number if included else None

        snapshots = result["snapshots"]
        if snapshots:
            line_result = self._resolve_source_lines(source, snapshots)
            result["lines"] = line_result["lines"]
            result["errors"].extend(line_result["errors"])
            component_values = line_result["component_values"]
        else:
            component_values = {}
        if result["errors"]:
            result["errors"] = list(dict.fromkeys(result["errors"]))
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
            "CounterpartPosition": source.bpmp_position,
            "TaxObjectCode": "21-100-01",
            "NumberOfMonths": str(self.number_of_months),
            "GrossUpOpt": self.gross_up_opt,
            "PrevWhTaxSlip": previous_certificate,
            "TaxCertificate": self.tax_certificate,
            "Article21IncomeTax": self._format_amount(
                source.currency_id.round(
                    source.tax_amount_before_multiplier * source.withholding_multiplier
                ),
                source.currency_id,
            ),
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
            ("paying_company_id", "=", source.paying_company_id.id),
            ("tax_year", "=", source.tax_year),
            ("tax_period", "<=", source.tax_period),
            ("employee_category", "=", "permanent"),
            ("payment_method", "=", "monthly"),
            ("calculation_method", "in", ["monthly_ter", "final_reconciliation"]),
        ], order="tax_period, id")
        # Snapshot access is granted to PPh officers; this also checks the
        # linked payslip's refund state, which can be hidden from those users.
        return snapshots.sudo().filtered(
            lambda snapshot: snapshot.payslip_id.state == "done"
            and snapshot.payslip_id.refunded_id.state != "done"
        ).with_env(self.env)

    def _later_month_snapshots(self, source):
        Snapshot = self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        later = Snapshot.search([
            ("employee_id", "=", source.employee_id.id),
            ("employer_id", "=", source.employer_id.id),
            ("paying_company_id", "=", source.paying_company_id.id),
            ("tax_year", "=", source.tax_year),
            ("tax_period", ">", source.tax_period),
            ("employee_category", "=", "permanent"),
            ("payment_method", "=", "monthly"),
            ("calculation_method", "=", "monthly_ter"),
        ])
        # Keep this check limited to the selected employee, employer, company
        # and tax year for the same refund-state check as the source set.
        return later.sudo().filtered(
            lambda snapshot: snapshot.payslip_id.state == "done"
            and snapshot.payslip_id.refunded_id.state != "done"
        ).with_env(self.env)

    def _resolve_source_lines(self, final_snapshot, snapshots):
        result = {"errors": [], "lines": [], "component_values": {}}
        component_values = result["component_values"]
        mapping_model = self.env["l10n.id.bpa1.rule.mapping"]
        source_lines = snapshots.mapped("source_line_ids")
        rule_codes = list(set(source_lines.mapped("rule_code")))
        mappings = mapping_model.search([
            ("employer_id", "=", final_snapshot.employer_id.id),
            ("company_id", "=", final_snapshot.paying_company_id.id),
            ("rule_code", "in", rule_codes),
        ], order="id desc")
        latest_by_code = {}
        for mapping in mappings:
            latest_by_code.setdefault(mapping.rule_code, mapping)
        for line in source_lines.sorted(
            key=lambda item: (item.snapshot_id.id, item.sequence, item.id)
        ):
            mapping = latest_by_code.get(line.rule_code)
            if not mapping:
                result["errors"].append(self.env._(
                    "Unmapped payroll rule %(code)s in snapshot %(snapshot)s.",
                    code=line.rule_code,
                    snapshot=line.snapshot_id.id,
                ))
                continue
            if mapping.state != "reviewed":
                result["errors"].append(self.env._(
                    "Unreviewed BPA1 mapping for payroll rule %(code)s.",
                    code=line.rule_code,
                ))
                continue
            mapped_amount = 0.0
            if mapping.mapping_type == "component":
                multiplier = 1.0 if mapping.amount_multiplier == "1" else -1.0
                signed_amount = line.amount * multiplier
                mapped_amount = line.currency_id.round(signed_amount)
                if abs(signed_amount - mapped_amount) > 0.000001:
                    result["errors"].append(self.env._(
                        "Payroll rule %(code)s has an unsupported fractional amount.",
                        code=line.rule_code,
                    ))
                if mapped_amount < 0:
                    result["errors"].append(self.env._(
                        "BPA1 component mapping for %(code)s produces a "
                        "negative amount.",
                        code=line.rule_code,
                    ))
                component_values[mapping.component] = (
                    component_values.get(mapping.component, 0.0) + mapped_amount
                )
            result["lines"].append({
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
        if amount.is_integer():
            return str(int(amount))
        return f"{amount:.{currency.decimal_places}f}"

    def action_generate(self):
        self.ensure_one()
        self.check_access("read")
        result = self._preflight()
        if result["errors"]:
            raise UserError("\n".join(result["errors"]))
        if not result["payload"]:
            raise UserError(self.env._("No eligible BPA1 final-period evidence."))
        source = self.final_snapshot_id
        release = self.env["l10n.id.bpa1.template"].search([], limit=1)
        if not release or release.state != "reviewed":
            raise UserError(self.env._("A reviewed current BPA1 template is required."))
        columns = release._verified_layout()
        if not columns:
            raise UserError(self.env._("No official BPA1 template pair is verified."))
        payer_npwp = source.employer_npwp
        if len(payer_npwp) == 15:
            payer_npwp = f"0{payer_npwp}"
        xml = release._render(payer_npwp, result["payload"])
        batch = self.env["l10n.id.bpa1.batch"]._create_export({
            "employer_id": source.employer_id.id,
            "company_id": source.paying_company_id.id,
            "final_snapshot_id": source.id,
            "snapshot_ids": [Command.set(result["snapshots"].ids)],
            "tax_year": source.tax_year,
            "filename": (
                f"BPA1-{source.tax_year}-{source.employee_id.id}-{source.id}.xml"
            ),
            "xml_file": BinaryBytes(xml),
            "file_checksum": hashlib.sha256(xml).hexdigest(),
            "template_id": release.id,
            "template_identity": IDENTITY,
            "template_checksum": release.checksum,
            "converter_checksum": release.converter_checksum,
            "row_values": result["payload"],
        }, result["lines"])
        return {
            "type": "ir.actions.act_window",
            "res_model": batch._name,
            "res_id": batch.id,
            "views": [(False, "form")],
        }
