import hashlib
from datetime import date
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from odoo import Command, api
from lxml import etree

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

from odoo.addons.l10n_id_payroll_pph21_coretax.models import l10n_id_bp21_template
from odoo.addons.base.tests.common import new_test_user
from odoo.addons.l10n_id_payroll_pph21.tests.test_nonpermanent_weekly_payments import (
    TestPph21NonpermanentWeeklyPayments,
)


class TestBp21(TestPph21NonpermanentWeeklyPayments):
    def _artifact(self, name):
        path = f"l10n_id_payroll_pph21_coretax/tests/data/{name}"
        with file_open(path, "rb") as artifact:
            return artifact.read()

    def _register(self, template=None, converter=None):
        template = template or self._artifact("bp21-template.zip")
        converter = converter or self._artifact("bp21-converter.xlsx")
        return self.env["l10n.id.bp21.template"].create({
            "template_file": BinaryBytes(template),
            "converter_file": BinaryBytes(converter),
        })

    def _release(self):
        release = self._register()
        release.action_review()
        return release

    def _confirm(
        self, payment_method="daily", gross=500_000, workdays=1,
        tax_id_state="valid", payment_date=None,
    ):
        case = self._make_case(
            payment_method, workdays, gross,
            tax_id_state=tax_id_state,
            payment_date=payment_date,
        )
        self.employer.mapping_ids.filtered(
            lambda mapping: mapping.company_id == self.env.company
        ).nitku = "0123456789012345000000"
        payslip = case["payslip"]
        payslip.compute_sheet()
        payslip.action_payslip_done()
        return payslip.l10n_id_pph21_snapshot_ids

    def _prepare(self, snapshot, allow_partial=False):
        wizard = self.env["l10n.id.bp21.export"].create({
            "employer_id": snapshot.employer_id.id,
            "company_id": snapshot.paying_company_id.id,
            "tax_period": snapshot.tax_period,
            "allow_partial": allow_partial,
        })
        line = wizard.line_ids.filtered(
            lambda row: row.snapshot_id == snapshot
        )
        if line:
            line.write({
                "document_type": "PaymentProof",
                "document_number": f"PAY-{snapshot.id}",
                "document_date": snapshot.payment_date,
            })
        return wizard

    def test_official_pair_generates_schema_valid_bp21_from_confirmed_snapshot(self):
        template = self._artifact("bp21-template.zip")
        converter = self._artifact("bp21-converter.xlsx")
        release = self._register(template, converter)
        release.action_review()

        self.assertTrue(release.officially_verified)
        self.assertEqual(release.template_date, date(2024, 11, 7))
        self.assertEqual(release.converter_date, date(2025, 4, 17))
        self.assertEqual(
            release.checksum,
            "0cda03753cf7c9985358ed68c302e86c53c88a4e7640db55bc8b5504a1aa6f12",
        )
        self.assertEqual(
            release.converter_checksum,
            "511bec3d57f61f2273112fdbae66b373be372df12c3ae13146d8373d1ca840cf",
        )

        source = self._confirm()
        with patch(
            "socket.socket.connect", side_effect=AssertionError("Network call")
        ):
            action = self._prepare(source).action_generate()

        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])
        document = etree.fromstring(
            batch.xml_file.content, etree.XMLParser(no_network=True)
        )
        with ZipFile(BytesIO(converter)) as archive:
            workbook_map = etree.fromstring(archive.read("xl/xmlMaps.xml"))
        schema = etree.XMLSchema(workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        ))

        self.assertTrue(schema.validate(document), schema.error_log.last_error)
        self.assertEqual(document.tag, "Bp21Bulk")
        self.assertEqual(document.findtext("TIN"), source.employer_npwp)
        row = document.find("./ListOfBp21/Bp21")
        self.assertEqual(
            tuple(field.tag for field in row),
            l10n_id_bp21_template.FIELD_NAMES,
        )
        self.assertEqual(row.findtext("TaxPeriodMonth"), str(source.tax_period.month))
        self.assertEqual(row.findtext("TaxPeriodYear"), str(source.tax_year))
        self.assertEqual(row.findtext("CounterpartTin"), source.tax_id_number)
        self.assertEqual(
            row.findtext("IDPlaceOfBusinessActivityOfIncomeRecipient"),
            f"{source.tax_id_number}000000",
        )
        self.assertEqual(row.findtext("TaxObjectCode"), "21-100-24")
        self.assertEqual(row.findtext("Gross"), str(int(source.taxable_gross)))
        self.assertEqual(row.findtext("Deemed"), "100")
        self.assertEqual(row.findtext("TaxCertificate"), "N/A")
        self.assertEqual(row.findtext("Document"), "PaymentProof")
        self.assertEqual(row.findtext("DocumentNumber"), f"PAY-{source.id}")
        self.assertEqual(row.findtext("DocumentDate"), source.payment_date.isoformat())
        self.assertEqual(row.findtext("WithholdingDate"), source.payment_date.isoformat())
        self.assertEqual(batch.snapshot_ids, source)
        self.assertEqual(batch.template_identity, l10n_id_bp21_template.IDENTITY)
        self.assertEqual(batch.template_checksum, release.checksum)
        self.assertEqual(batch.converter_checksum, release.converter_checksum)
        self.assertEqual(batch.file_checksum, hashlib.sha256(batch.xml_file.content).hexdigest())

    def test_monthly_daily_and_nonmonthly_payment_rows_use_bp21_codes(self):
        release = self._release()
        monthly = self._confirm("monthly", 1_000_000, 1)
        daily = self._confirm("daily", 500_000, 1)
        weekly = self._confirm("weekly", 4_000_000, 4)
        high_daily = self._confirm("daily", 121_003_000, 1)
        wizard = self._prepare(monthly)
        for source in (daily, weekly, high_daily):
            wizard.line_ids.filtered(
                lambda row, source=source: row.snapshot_id == source
            ).write({
                "document_type": "PaymentProof",
                "document_number": f"PAY-{source.id}",
                "document_date": source.payment_date,
            })
        action = wizard.action_generate()

        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])
        root = etree.fromstring(batch.xml_file.content)
        rows = root.findall("./ListOfBp21/Bp21")
        by_source_id = {
            int(row.findtext("DocumentNumber").removeprefix("PAY-")): row
            for row in rows
        }
        self.assertEqual(batch.template_id, release)
        self.assertEqual(len(rows), 4)
        self.assertEqual(by_source_id[monthly.id].findtext("TaxObjectCode"), "21-100-35")
        self.assertEqual(by_source_id[daily.id].findtext("TaxObjectCode"), "21-100-24")
        self.assertEqual(by_source_id[weekly.id].findtext("TaxObjectCode"), "21-100-24")
        self.assertEqual(
            by_source_id[high_daily.id].findtext("TaxObjectCode"), "21-100-30"
        )
        self.assertEqual(
            by_source_id[high_daily.id].findtext("Deemed"), "50"
        )
        self.assertEqual(
            {row.findtext("TaxPeriodMonth") for row in rows},
            {str(monthly.tax_period.month)},
        )

    def test_reference_document_is_required_and_partial_export_is_explicit(self):
        self._release()
        valid = self._confirm()
        invalid = self._confirm(
            "weekly", 2_000_000, 2, tax_id_state="no_valid_tax_id"
        )
        wizard = self._prepare(valid)
        wizard.line_ids.filtered(
            lambda row: row.snapshot_id == valid
        ).write({
            "document_type": False,
            "document_number": False,
            "document_date": False,
        })

        with self.assertRaises(UserError):
            wizard.action_generate()

        valid_line = wizard.line_ids.filtered(lambda row: row.snapshot_id == valid)
        valid_line.write({
            "document_type": "PaymentProof",
            "document_number": f"PAY-{valid.id}",
            "document_date": valid.payment_date,
        })
        wizard.allow_partial = True
        action = wizard.action_generate()
        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])

        self.assertTrue(batch.is_partial)
        self.assertIn(str(invalid.id), batch.blocked_rows)
        self.assertEqual(batch.snapshot_ids, valid)

    def test_changed_official_pair_cannot_be_reviewed(self):
        template = self._artifact("bp21-template.zip")
        converter = self._artifact("bp21-converter.xlsx") + b" "

        release = self._register(template, converter)
        with self.assertRaises(ValidationError):
            release.action_review()

    def test_non_permanent_snapshot_without_valid_tax_id_is_blocked(self):
        self._release()
        source = self._confirm(tax_id_state="no_valid_tax_id")
        wizard = self._prepare(source)

        self.assertFalse(wizard.line_ids)
        self.assertIn(str(source.id), wizard.blocked_rows)
        with self.assertRaises(UserError):
            wizard.action_generate()

    def test_batch_and_manual_coretax_outcome_are_append_only(self):
        self._release()
        source = self._confirm()
        action = self._prepare(source).action_generate()
        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])
        original_checksum = batch.file_checksum

        with self.assertRaises(AccessError):
            batch.write({"filename": "rewritten.xml"})

        with self.assertRaises(ValidationError):
            self.env["l10n.id.bp21.outcome"].create({
                "batch_id": batch.id,
                "snapshot_id": source.id,
                "state": "cancelled",
                "document_reference": "BP21-1",
            })
        outcome = self.env["l10n.id.bp21.outcome"].create({
            "batch_id": batch.id,
            "snapshot_id": source.id,
            "state": "issued",
            "document_reference": "BP21-1",
        })
        self.assertEqual(outcome.document_reference, "BP21-1")
        with self.assertRaises(AccessError):
            outcome.write({"state": "cancelled"})

        replacement_action = self._prepare(source).action_generate()
        replacement = self.env["l10n.id.bp21.batch"].browse(
            replacement_action["res_id"]
        )
        self.assertNotEqual(batch, replacement)
        self.assertEqual(batch.file_checksum, original_checksum)
        self.assertEqual(batch.snapshot_ids, source)

    def test_bp21_related_fields_do_not_use_sudo(self):
        Line = self.env["l10n.id.bp21.export.line"]
        for field_name in ("employee_id", "payment_method", "payment_date"):
            self.assertFalse(Line._fields[field_name].related_sudo)

    def test_export_line_cannot_attach_unreadable_snapshot(self):
        eligible = self._confirm(payment_date=date(2026, 2, 5))
        foreign_company = self.env["res.company"].sudo().create({
            "name": "BP21 unrelated company",
            "currency_id": self.env.ref("base.IDR").id,
        })
        linked_company_snapshot = self._confirm_for_company(
            foreign_company,
            payment_date=date(2026, 3, 5),
            employer=self.employer,
        )
        unrelated_company = self.env["res.company"].sudo().create({
            "name": "BP21 unrelated employer company",
            "currency_id": self.env.ref("base.IDR").id,
        })
        unrelated = self._confirm_for_company(
            unrelated_company, payment_date=date(2026, 4, 5)
        )
        officer = new_test_user(
            self.env,
            login=f"bp21_scope_officer_{eligible.id}",
            groups="base.group_user,l10n_id_payroll_pph21.group_pph21_user",
            company_id=eligible.paying_company_id.id,
            company_ids=[Command.set([eligible.paying_company_id.id])],
        )
        self.employer.user_ids = [Command.link(officer.id)]
        self.env.invalidate_all()
        linked_snapshot = (
            self.env["l10n.id.payroll.pph21.calculation.snapshot"]
            .with_user(officer)
            .with_context(allowed_company_ids=[eligible.paying_company_id.id])
            .browse(linked_company_snapshot.id)
        )
        linked_values = linked_snapshot.read([
            "employee_id", "payment_method", "payment_date",
        ])[0]
        self.assertEqual(
            linked_values["employee_id"][0], linked_company_snapshot.employee_id.id
        )
        self.assertEqual(
            linked_values["payment_method"], linked_company_snapshot.payment_method
        )
        self.assertEqual(
            linked_values["payment_date"], linked_company_snapshot.payment_date
        )
        wizard = self._prepare(eligible)
        line = wizard.line_ids.filtered(lambda row: row.snapshot_id == eligible)
        outsider_snapshot = (
            self.env["l10n.id.payroll.pph21.calculation.snapshot"]
            .with_user(officer)
            .with_context(allowed_company_ids=[eligible.paying_company_id.id])
            .browse(unrelated.id)
        )

        with self.assertRaises(AccessError):
            outsider_snapshot.read(["employee_id", "payment_method", "payment_date"])
        with self.assertRaises(AccessError):
            line.with_user(officer).create({
                "wizard_id": wizard.id,
                "snapshot_id": unrelated.id,
            })
        with self.assertRaises(AccessError):
            line.with_user(officer).write({"snapshot_id": unrelated.id})

    def _confirm_for_company(self, company, payment_date, employer=None):
        original_env = self.env
        original_employer = getattr(self, "employer", False)
        try:
            self.env = api.Environment(
                original_env.cr,
                original_env.uid,
                {
                    **original_env.context,
                    "allowed_company_ids": [company.id],
                },
            )
            self.employer = employer.with_env(self.env) if employer else self.env[
                "l10n.id.payroll.pph21.employer"
            ].create({
                "name": "BP21 unrelated employer",
                "npwp": "987654321098765",
                "user_ids": [Command.set([self.env.user.id])],
            })
            self.employer.mapping_ids.create({
                "employer_id": self.employer.id,
                "company_id": company.id,
                "date_start": date(2026, 1, 1),
                "date_end": date(2026, 12, 31),
                "nitku": "1234567890123456789012",
            })
            return self._confirm(payment_date=payment_date)
        finally:
            self.env = original_env
            if original_employer:
                self.employer = original_employer
            elif hasattr(self, "employer"):
                del self.employer
