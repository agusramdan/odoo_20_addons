from odoo import api, fields, models
from odoo.exceptions import UserError


class PayrollPayslip(models.Model):
    _inherit = "payroll.payslip"

    def action_payslip_done(self):
        result = super().action_payslip_done()
        self.filtered(
            lambda payslip: (
                payslip.state == "done"
                and payslip.l10n_id_thr_snapshot_ids
                and not payslip.credit_note
                and not payslip.l10n_id_pph21_snapshot_ids
            )
        )._l10n_id_pph21_create_snapshots()
        return result

    def _l10n_id_pph21_create_snapshots(self):
        ready = self.filtered(
            lambda payslip: (
                not payslip.l10n_id_thr_event_id or payslip.l10n_id_thr_snapshot_ids
            )
        )
        return super(PayrollPayslip, ready)._l10n_id_pph21_create_snapshots()

    def _l10n_id_pph21_validate_setup(self):
        self.ensure_one()
        if self.l10n_id_thr_event_id and not self._l10n_id_pph21_result_rules():
            return False
        return super()._l10n_id_pph21_validate_setup()

    def _l10n_id_pph21_thr_result_rules(self, lines_dict):
        rule_ids = {
            values["salary_rule_id"]
            for values in lines_dict.values()
            if values.get("employee_id") == self.employee_id.id
        }
        rules = self.env["payroll.salary.rule"].browse(list(rule_ids))
        rules_by_id = {rule.id: rule for rule in rules}
        return [
            (values, rules_by_id[values["salary_rule_id"]])
            for values in lines_dict.values()
            if values.get("employee_id") == self.employee_id.id
            and rules_by_id.get(values.get("salary_rule_id"))
            and rules_by_id[values["salary_rule_id"]].l10n_id_thr_result_kind
        ]

    def _l10n_id_pph21_thr_active_snapshots(
        self, employer, tax_year, tax_period=None
    ):
        self.ensure_one()
        domain = [
            ("employee_id", "=", self.employee_id.id),
            ("employer_id", "=", employer.id),
            ("tax_year", "=", tax_year),
            ("payslip_id", "!=", self.id),
        ]
        if tax_period:
            domain.append(("tax_period", "=", tax_period))
        snapshots = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].search(domain)
        snapshots = snapshots.filtered(
            lambda snapshot: (
                snapshot.payslip_id.state == "done"
                and not snapshot.payslip_id.credit_note
                and (
                    not snapshot.payslip_id.refunded_id
                    or snapshot.payslip_id.refunded_id.state != "done"
                )
            )
        )
        replacement_snapshots = self.env[
            "l10n.id.payroll.pph21.calculation.snapshot"
        ].search([("recalculation_of_snapshot_id", "in", snapshots.ids)])
        return snapshots - replacement_snapshots.mapped("recalculation_of_snapshot_id")

    @api.model
    def _l10n_id_pph21_thr_dedupe_source_values(self, source_values):
        unique_values = []
        seen = set()
        for source in source_values:
            source_id = source.get("thr_snapshot_reference")
            key = ("snapshot", source_id) if source_id else (
                "payslip",
                source.get("thr_payslip_reference"),
            )
            if key in seen:
                continue
            seen.add(key)
            unique_values.append(source)
        return unique_values

    @api.model
    def _l10n_id_pph21_thr_source_values_from_snapshots(self, snapshots):
        values = []
        for snapshot in snapshots:
            values.extend(snapshot.thr_source_values or [])
        return self._l10n_id_pph21_thr_dedupe_source_values(values)

    def _l10n_id_pph21_thr_period_mapping(self, payment_date):
        self.ensure_one()
        return self.env[
            "l10n.id.payroll.pph21.employer.mapping"
        ]._resolve_for_period(self.company_id, payment_date, payment_date)

    def _l10n_id_pph21_thr_has_current_source(self, lines_dict):
        return bool(self._l10n_id_pph21_thr_result_rules(lines_dict))

    def _l10n_id_pph21_thr_classification_for(self, profile, employer, payment_date):
        if profile.employee_category == "permanent":
            return "taxable_income"
        if profile.employee_category != "non_permanent":
            raise UserError(
                self.env._(
                    "Review the employee category before calculating PPh 21."
                )
            )
        if self.l10n_id_pph21_payment_method != "monthly":
            raise UserError(
                self.env._(
                    "PPh 21 integration for separately paid THR to non-monthly "
                    "non-permanent workers is not enabled. Review a legally supported "
                    "method before calculating this payslip."
                )
            )
        classification = self.env[
            "l10n.id.payroll.pph21.thr.classification"
        ]._get_for_period(employer, payment_date)
        if classification.classification != "taxable_income":
            raise UserError(
                self.env._(
                    "Monthly-paid non-permanent THR must be reviewed as taxable "
                    "income before calculating PPh 21."
                )
            )
        return classification.classification

    def _l10n_id_pph21_thr_context(self, lines_dict):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            return False, self.env["l10n.id.payroll.pph21.calculation.snapshot"]
        current_source = self._l10n_id_pph21_thr_has_current_source(lines_dict)
        mapping = self._l10n_id_pph21_thr_period_mapping(payment_date)
        prior_snapshots = self._l10n_id_pph21_thr_active_snapshots(
            mapping.employer_id,
            payment_date.year,
            payment_date.replace(day=1),
        )
        prior_source = any(snapshot.thr_source_values for snapshot in prior_snapshots)
        if current_source:
            profile = self.env[
                "l10n.id.payroll.pph21.employee.profile"
            ]._get_for_employee(self.employee_id, payment_date.year)
            if profile.employee_category == "non_permanent" and (
                self.l10n_id_pph21_payment_method != "monthly"
            ):
                raise UserError(
                    self.env._(
                        "PPh 21 integration for separately paid THR to non-monthly "
                        "non-permanent workers is not enabled. Review a legally "
                        "supported method before calculating this payslip."
                    )
                )
            if profile.employee_category not in ("permanent", "non_permanent"):
                raise UserError(
                self.env._(
                    "Review the employee category before calculating PPh 21."
                )
                )
            contract_end = self.contract_id.departure_date or (
                self.contract_id.contract_date_end
                if self.contract_id.fixed_term
                else False
            )
            subject_end = fields.Date.to_date(profile.tax_subject_end_date)
            if (contract_end and payment_date > contract_end) or (
                subject_end and payment_date > subject_end
            ):
                raise UserError(
                    self.env._(
                        "PPh 21 integration for THR paid after the employee's tax "
                        "subject period has ended is not supported. Confirm the "
                        "former-employee tax treatment outside this bridge."
                    )
                )
        if (
            prior_source
            and self.l10n_id_pph21_payment_method != "monthly"
        ):
            raise UserError(
                self.env._(
                    "This tax period already contains a THR source, but the current "
                    "non-monthly PPh 21 method has no reviewed THR treatment. Review "
                    "the tax period before confirming the payslip."
                )
            )
        return current_source or prior_source, prior_snapshots

    def _l10n_id_pph21_withholding_values(self, lines_dict):
        self._l10n_id_pph21_check_former_employee()
        self._l10n_id_pph21_thr_context(lines_dict)
        return super()._l10n_id_pph21_withholding_values(lines_dict)

    def _l10n_id_pph21_source_line_values(self, lines_dict):
        source_lines, _taxable_gross = super()._l10n_id_pph21_source_line_values(
            lines_dict
        )
        thr_lines = self._l10n_id_pph21_thr_result_rules(lines_dict)
        if not thr_lines:
            return source_lines, _taxable_gross

        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            raise UserError(
                self.env._(
                    "Set the PPh 21 payment or due date before calculating THR tax."
                )
            )
        profile = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ]._get_for_employee(self.employee_id, payment_date.year)
        mapping = self._l10n_id_pph21_thr_period_mapping(payment_date)
        snapshot = self.l10n_id_thr_snapshot_ids[:1]
        event = self.l10n_id_thr_event_id
        if not event:
            raise UserError(
                self.env._("A THR result must retain its holiday occurrence context.")
            )
        if snapshot and (
            snapshot.employee_id != self.employee_id
            or snapshot.company_id != self.company_id
            or snapshot.event_id != event
        ):
            raise UserError(
                self.env._("The confirmed THR source does not match this payslip.")
            )

        thr_lines_by_rule_id = {
            rule.id: values for values, rule in thr_lines
        }
        for line in source_lines:
            values = thr_lines_by_rule_id.get(line["salary_rule_id"])
            if not values:
                continue
            line.update(
                {
                    "classification": values.get(
                        "l10n_id_pph21_classification"
                    )
                    or self._l10n_id_pph21_thr_classification_for(
                        profile, mapping.employer_id, payment_date
                    ),
                    "source_kind": "thr_result",
                    "thr_result_kind": "thr_amount",
                    "thr_source_company_id": self.company_id.id,
                    "thr_event_reference": event.id,
                    "thr_payslip_reference": self.id,
                    "thr_snapshot_reference": snapshot.id if snapshot else False,
                    "thr_event_name": event.name,
                }
            )
        taxable_gross = self.company_id.currency_id.round(
            sum(
                line["amount"]
                for line in source_lines
                if line["classification"] == "taxable_income"
            )
        )
        return source_lines, taxable_gross

    def get_lines_dict(self):
        lines_dict = super().get_lines_dict()
        if not self.l10n_id_thr_event_id or not self._l10n_id_pph21_result_rules():
            return lines_dict
        thr_rule_ids = {
            rule.id
            for rule in self._get_salary_rules()
            if rule.l10n_id_thr_result_kind == "thr_amount"
        }
        if not thr_rule_ids:
            return lines_dict
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        if not payment_date:
            return lines_dict
        profile = self.env[
            "l10n.id.payroll.pph21.employee.profile"
        ]._get_for_employee(self.employee_id, payment_date.year)
        mapping = self._l10n_id_pph21_thr_period_mapping(payment_date)
        classification = self._l10n_id_pph21_thr_classification_for(
            profile, mapping.employer_id, payment_date
        )
        for line in lines_dict.values():
            if (
                line.get("employee_id") == self.employee_id.id
                and line.get("salary_rule_id") in thr_rule_ids
            ):
                line["l10n_id_pph21_classification"] = classification
        return lines_dict

    def _l10n_id_pph21_calculate_monthly_ter_values(
        self, lines_dict, profile, check_permanent_final_period
    ):
        self.ensure_one()
        payment_date = fields.Date.to_date(self.l10n_id_pph21_payment_date)
        mapping = self._l10n_id_pph21_thr_period_mapping(payment_date)
        has_thr_source, prior_snapshots = self._l10n_id_pph21_thr_context(lines_dict)
        check_final = check_permanent_final_period
        if (
            self._l10n_id_pph21_thr_has_current_source(lines_dict)
            and check_permanent_final_period
            and profile.employee_category == "permanent"
            and self._l10n_id_pph21_is_final_period(
                payment_date, mapping.employer_id
            )
        ):
            final_snapshots = self._l10n_id_pph21_thr_active_snapshots(
                mapping.employer_id, payment_date.year
            ).filtered(
                lambda snapshot: snapshot.calculation_method == "final_reconciliation"
            )
            if final_snapshots:
                raise UserError(
                    self.env._(
                        "A final PPh 21 snapshot is already confirmed. Cancel and "
                        "explicitly recalculate that final payslip before adding a "
                        "later THR source."
                    )
                )
            # A separate THR payment stays a monthly source. The subsequent final
            # regular payslip includes its frozen source and withholding history.
            check_final = False

        values = super()._l10n_id_pph21_calculate_monthly_ter_values(
            lines_dict,
            profile,
            check_permanent_final_period=check_final,
        )
        if values.get("calculation_method") == "final_reconciliation":
            history = self._l10n_id_pph21_thr_active_snapshots(
                mapping.employer_id, payment_date.year
            )
            source_values = self._l10n_id_pph21_thr_source_values_from_snapshots(
                history
            )
            current_sources = [
                line
                for line in values["source_lines"]
                if line.get("source_kind") == "thr_result"
            ]
            values["thr_source_values"] = self._l10n_id_pph21_thr_dedupe_source_values(
                source_values + current_sources
            )
            return values
        if not has_thr_source:
            return values

        source_lines, current_taxable_gross = (
            self._l10n_id_pph21_source_line_values(lines_dict)
        )
        history_taxable_gross = sum(
            line.amount
            for snapshot in prior_snapshots
            for line in snapshot.source_line_ids
            if line.classification == "taxable_income"
        )
        currency = self.company_id.currency_id
        cumulative_taxable_gross = currency.round(
            history_taxable_gross + current_taxable_gross
        )
        if currency.compare_amounts(cumulative_taxable_gross, 0) < 0:
            raise UserError(
                self.env._("PPh 21 taxable monthly gross cannot be negative.")
            )
        rate_percent = values["version"]._get_ter_rate(
            "monthly", values["ter_category"], cumulative_taxable_gross
        )
        tax_before_multiplier = currency.round(
            cumulative_taxable_gross * rate_percent / 100
        )
        cumulative_withholding = currency.round(
            tax_before_multiplier * profile.withholding_multiplier
        )
        prior_withholding = currency.round(
            sum(prior_snapshots.mapped("withholding_amount"))
        )
        current_withholding = currency.round(cumulative_withholding - prior_withholding)
        historical_thr_sources = self._l10n_id_pph21_thr_source_values_from_snapshots(
            prior_snapshots
        )
        current_thr_sources = [
            line
            for line in source_lines
            if line.get("source_kind") == "thr_result"
        ]
        values.update(
            {
                "taxable_gross": cumulative_taxable_gross,
                "current_taxable_gross": current_taxable_gross,
                "same_period_prior_withholding_amount": prior_withholding,
                "tax_amount_before_multiplier": tax_before_multiplier,
                "ter_rate_percent": rate_percent,
                "withholding_amount": current_withholding,
                "result_amount": -current_withholding,
                "source_lines": source_lines,
                "thr_source_values": self._l10n_id_pph21_thr_dedupe_source_values(
                    historical_thr_sources + current_thr_sources
                ),
            }
        )
        return values

    def _l10n_id_pph21_final_period_values(
        self, lines_dict, profile, payment_date, employer_mapping
    ):
        values = super()._l10n_id_pph21_final_period_values(
            lines_dict, profile, payment_date, employer_mapping
        )
        history = self._l10n_id_pph21_thr_active_snapshots(
            employer_mapping.employer_id, payment_date.year
        )
        values["thr_source_values"] = (
            self._l10n_id_pph21_thr_source_values_from_snapshots(history)
        )
        return values

    def _l10n_id_pph21_snapshot_values(self, values):
        snapshot_values = super()._l10n_id_pph21_snapshot_values(values)
        snapshot_values.update(
            {
                "current_taxable_gross": values.get("current_taxable_gross", 0),
                "same_period_prior_withholding_amount": values.get(
                    "same_period_prior_withholding_amount", 0
                ),
                "thr_source_values": values.get("thr_source_values", []),
            }
        )
        source_commands = snapshot_values.get("source_line_ids", [])
        for command, source in zip(source_commands, values["source_lines"]):
            if source.get("source_kind") != "thr_result":
                continue
            if not source.get("thr_snapshot_reference"):
                raise UserError(
                    self.env._(
                        "A confirmed PPh 21 THR source requires its confirmed THR "
                        "calculation snapshot."
                    )
                )
            command[2].update(
                {
                    "source_kind": "thr_result",
                    "thr_result_kind": source["thr_result_kind"],
                    "thr_source_company_id": source["thr_source_company_id"],
                    "thr_event_reference": source["thr_event_reference"],
                    "thr_payslip_reference": source["thr_payslip_reference"],
                    "thr_snapshot_reference": source["thr_snapshot_reference"],
                }
            )
        return snapshot_values
