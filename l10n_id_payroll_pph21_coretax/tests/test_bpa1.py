import hashlib
from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import tagged
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes
from odoo.addons.base.tests.common import new_test_user

from odoo.addons.l10n_id_payroll_pph21.tests import (
    test_permanent_final_reconciliation as final_reconciliation_tests,
)


@tagged("-at_install", "post_install")
class TestBpa1(final_reconciliation_tests.TestPph21PermanentFinalReconciliation):
    def _artifact(self, name):
        path = f"l10n_id_payroll_pph21_coretax/tests/data/{name}"
        with file_open(path, "rb") as artifact:
            return artifact.read()

    def _release(self, template=None, converter=None):
        template = template or self._artifact("bpa1-template.zip")
        converter = converter or self._artifact("bpa1-converter.xlsx")
        release = self.env["l10n.id.bpa1.template"].create({
            "template_file": BinaryBytes(template),
            "checksum": hashlib.sha256(template).hexdigest(),
            "converter_file": BinaryBytes(converter),
        })
        release.action_review()
        return release

    def _final_snapshots(
        self, *, prior_certificate=False, valid_tax_id=True,
        nitku="0123456789012345000000",
    ):
        case = self._make_case()
        if valid_tax_id:
            case["profile"].write({
                "tax_id_state": "valid",
                "tax_id_number": "3171011506900001",
            })
        case["mapping"].write({"nitku": nitku})
        case["contract"].job_id = self.env["hr.job"].create({
            "name": "BPA1 Final Position",
        })
        monthly = self._make_payslip(case, date(2026, 1, 31))
        self._confirm(monthly)
        if prior_certificate:
            self._create_prior_certificate(case, combine_choice="include")
        final = self._make_payslip(case, date(2026, 12, 31))
        self._confirm(final)
        return (
            case,
            monthly.l10n_id_pph21_snapshot_ids,
            final.l10n_id_pph21_snapshot_ids,
        )

    def _review_snapshot_mappings(self, case, snapshots, *, reverse_taxable=False):
        source_lines = snapshots.mapped("source_line_ids")
        component_by_code = {
            "PPH21_FINAL_TAXABLE_PAY": ("SalaryPensionJhtTht", "1"),
            "PPH21_FINAL_DEDUCTION_PAY": ("PensionContributionJhtThtFee", "-1"),
            "PPH21_FINAL_NON_TAXABLE_PAY": ("OtherBenefit", "1"),
        }
        if reverse_taxable:
            component_by_code["PPH21_FINAL_TAXABLE_PAY"] = (
                "SalaryPensionJhtTht", "-1"
            )
        mappings = self.env["l10n.id.bpa1.rule.mapping"]
        for rule_code in sorted(set(source_lines.mapped("rule_code"))):
            component = component_by_code.get(rule_code)
            mapping = mappings.create({
                "employer_id": case["employer"].id,
                "company_id": case["company"].id,
                "rule_code": rule_code,
                "mapping_type": "component" if component else "exclude",
                "component": component[0] if component else False,
                "amount_multiplier": component[1] if component else "1",
                "exclusion_reason": (
                    False
                    if component
                    else "Outside the supported BPA1 income components."
                ),
            })
            mapping.action_review()
        return source_lines

    def _wizard(self, final, **overrides):
        values = {
            "final_snapshot_id": final.id,
            "status_of_withholding": "FullYear",
            "tax_period_month_start": 1,
            "tax_period_month_end": 12,
            "number_of_months": 0,
            "work_for_second_employer": "No",
            "gross_up_opt": "No",
            "tax_certificate": "N/A",
            "metadata_confirmed": True,
            "review_evidence": "HR annual status confirmation BPA1-2026-04",
        }
        values.update(overrides)
        return self.env["l10n.id.bpa1.export"].create(values)

    def test_official_template_and_converter_pair_is_validated(self):
        template = self._artifact("bpa1-template.zip")
        converter = self._artifact("bpa1-converter.xlsx")
        release = self._release(template, converter)

        self.assertTrue(release.officially_verified)
        self.assertEqual(release.template_date, date(2024, 11, 7))
        self.assertEqual(release.converter_date, date(2024, 11, 7))
        self.assertEqual(
            release.checksum,
            "8b76a89fa89c1c1d8ded0d37da2d2f0fe8ff937370cf9055bd352a0e9f61d4db",
        )
        self.assertEqual(
            release.converter_checksum,
            "db04e44a78b0f0411b647e2f927665c2e606bc19318e5027268119ce51ff4284",
        )

    def test_changed_converter_pair_is_rejected(self):
        converter = self._artifact("bpa1-converter.xlsx") + b" "
        with self.assertRaises(ValidationError):
            self._release(converter=converter)

    def test_rule_mapping_requires_review_and_freezes_its_decision(self):
        case = self._make_case()
        mapping = self.env["l10n.id.bpa1.rule.mapping"].create({
            "employer_id": case["employer"].id,
            "company_id": case["company"].id,
            "rule_code": "PPH21_FINAL_OUTSIDE_PAY",
            "mapping_type": "exclude",
            "exclusion_reason": "Not a BPA1 income component.",
        })

        self.assertEqual(mapping.state, "draft")
        mapping.action_review()
        self.assertEqual(mapping.state, "reviewed")
        self.assertEqual(mapping.reviewed_by_id, self.env.user)
        with self.assertRaises(UserError):
            mapping.write({"exclusion_reason": "Changed after review"})
        with self.assertRaises(UserError):
            mapping.write({"state": "draft"})

    def test_missing_source_rule_mapping_blocks_the_final_snapshot(self):
        self._release()
        _case, _monthly, final = self._final_snapshots()
        wizard = self._wizard(final)

        self.assertIn("Unmapped payroll rule", wizard.blocked_rows)
        with self.assertRaisesRegex(UserError, "Unmapped payroll rule"):
            wizard.action_generate()

    def test_invalid_identifiers_period_and_tax_object_block_export(self):
        self._release()
        _case, _monthly, invalid_id_final = self._final_snapshots(
            valid_tax_id=False, nitku="not-a-nitku"
        )
        identity_wizard = self._wizard(invalid_id_final)
        self.assertIn("Invalid recipient NIK/NPWP", identity_wizard.blocked_rows)
        self.assertIn("Invalid payer NITKU", identity_wizard.blocked_rows)

        identity_wizard.write({
            "tax_object_code": "21-100-02",
            "tax_period_month_end": 11,
        })
        self.assertIn(
            "Only BPA1 tax object code 21-100-01 is supported",
            identity_wizard.blocked_rows,
        )
        self.assertIn("BPA1 months must match", identity_wizard.blocked_rows)
        identity_wizard.write({"tax_certificate": "DTP"})
        self.assertIn("DTP and ETC", identity_wizard.blocked_rows)

    def test_negative_resolved_source_amount_blocks_export(self):
        self._release()
        case, monthly, final = self._final_snapshots()
        self._review_snapshot_mappings(case, monthly | final, reverse_taxable=True)
        wizard = self._wizard(final)

        self.assertIn("produces a negative amount", wizard.blocked_rows)
        with self.assertRaisesRegex(UserError, "produces a negative amount"):
            wizard.action_generate()

    def test_assigned_tax_officer_can_export_and_other_users_cannot_read_batch(self):
        self._release()
        case, monthly, final = self._final_snapshots()
        self._review_snapshot_mappings(case, monthly | final)
        officer = new_test_user(
            self.env,
            login="bpa1_tax_officer",
            groups="base.group_user,l10n_id_payroll_pph21.group_pph21_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        payroll_user = new_test_user(
            self.env,
            login="bpa1_payroll_reader",
            groups="base.group_user,payroll.group_payroll_user",
            company_id=case["company"].id,
            company_ids=[Command.set([case["company"].id])],
        )
        values = {
            "final_snapshot_id": final.id,
            "status_of_withholding": "FullYear",
            "tax_period_month_start": 1,
            "tax_period_month_end": 12,
            "work_for_second_employer": "No",
            "gross_up_opt": "No",
            "tax_certificate": "N/A",
            "metadata_confirmed": True,
            "review_evidence": "HR annual status confirmation BPA1-2026-04",
        }
        unassigned_wizard = self.env["l10n.id.bpa1.export"].with_user(
            officer
        ).create(values)
        with self.assertRaises(AccessError):
            unassigned_wizard.action_generate()

        case["employer"].user_ids = [Command.link(officer.id)]
        self.env.invalidate_all()
        wizard = self.env["l10n.id.bpa1.export"].with_user(officer).create(values)
        action = wizard.action_generate()
        batch = self.env["l10n.id.bpa1.batch"].with_user(officer).browse(
            action["res_id"]
        )
        self.assertEqual(batch.create_uid, officer)
        with self.assertRaises(AccessError):
            batch.with_user(payroll_user).read(["xml_file"])

        case["employer"].user_ids = [Command.unlink(officer.id)]
        with self.assertRaises(AccessError):
            batch.with_user(officer).read(["xml_file"])

    def test_batches_freeze_source_values_and_survive_snapshot_replacement(self):
        release = self._release()
        case, monthly, final = self._final_snapshots(prior_certificate=True)
        source_lines = self._review_snapshot_mappings(case, monthly | final)
        wizard = self._wizard(final, work_for_second_employer="Yes")
        self.assertFalse(wizard.blocked_rows)
        first_action = wizard.action_generate()
        first_batch = self.env["l10n.id.bpa1.batch"].browse(first_action["res_id"])

        self.assertEqual(first_batch.template_id, release)
        self.assertEqual(first_batch.template_checksum, release.checksum)
        self.assertEqual(first_batch.converter_checksum, release.converter_checksum)
        self.assertEqual(first_batch.snapshot_ids, monthly | final)
        self.assertEqual(first_batch.create_uid, self.env.user)
        self.assertTrue(first_batch.create_date)
        self.assertEqual(first_batch.row_values["SalaryPensionJhtTht"], "20000000")
        self.assertEqual(
            first_batch.row_values["PensionContributionJhtThtFee"], "200000"
        )
        self.assertEqual(first_batch.row_values["OtherBenefit"], "1800000")
        self.assertEqual(first_batch.row_values["PrevWhTaxSlip"], "BPA2-2026-EMP-002")
        self.assertEqual(first_batch.row_values["WorkForSecondEmployer"], "Yes")
        self.assertEqual(first_batch.row_values["CounterpartOpt"], "Resident")
        self.assertIsNone(first_batch.row_values["CounterpartPassport"])
        self.assertEqual(
            int(first_batch.row_values["Article21IncomeTax"]),
            int(final.tax_amount_before_multiplier * final.withholding_multiplier),
        )
        self.assertEqual(len(first_batch.resolved_line_ids), len(source_lines))
        self.assertEqual(
            sum(first_batch.resolved_line_ids.mapped("resolved_amount")), 22_000_000
        )
        xml_bytes = first_batch.xml_file.content
        self.assertIn(b"<SalaryPensionJhtTht>20000000</SalaryPensionJhtTht>", xml_bytes)
        self.assertIn(b"<PrevWhTaxSlip>BPA2-2026-EMP-002</PrevWhTaxSlip>", xml_bytes)
        self.assertIn(b"<WithholdingDate>2026-12-31</WithholdingDate>", xml_bytes)
        with self.assertRaises(AccessError):
            first_batch.write({"row_values": {"SalaryPensionJhtTht": "1"}})

        issued = self.env["l10n.id.bpa1.outcome"].create({
            "batch_id": first_batch.id,
            "state": "issued",
            "document_reference": "CORETAX-A1-2026-001",
        })
        with self.assertRaises(AccessError):
            issued.write({"state": "cancelled"})

        original = final.payslip_id
        original.refund_sheet()
        replacement_action = original.action_l10n_id_pph21_create_replacement()
        replacement = self.env["payroll.payslip"].browse(replacement_action["res_id"])
        replacement.write({
            "l10n_id_pph21_payment_date": original.l10n_id_pph21_payment_date,
            "l10n_id_pph21_payment_method": "monthly",
            "l10n_id_pph21_recalculation_reason": "Corrected the final-period wage.",
        })
        case["contract"].write({"wage": 11_000_000})
        self._confirm(replacement)
        replacement_final = replacement.l10n_id_pph21_snapshot_ids
        second_wizard = self._wizard(replacement_final, work_for_second_employer="Yes")
        second_action = second_wizard.action_generate()
        second_batch = self.env["l10n.id.bpa1.batch"].browse(second_action["res_id"])

        self.assertNotEqual(first_batch, second_batch)
        self.assertEqual(first_batch.final_snapshot_id, final)
        self.assertEqual(first_batch.outcome_ids, issued)
        self.assertEqual(second_batch.final_snapshot_id, replacement_final)
        self.assertEqual(second_batch.row_values["SalaryPensionJhtTht"], "21000000")
        self.assertEqual(
            int(second_batch.row_values["Article21IncomeTax"]),
            int(
                replacement_final.tax_amount_before_multiplier
                * replacement_final.withholding_multiplier
            ),
        )
        self.assertNotEqual(first_batch.file_checksum, second_batch.file_checksum)
