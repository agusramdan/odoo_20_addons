import hashlib
from datetime import date
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree

from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

from odoo.addons.l10n_id_payroll_pph21_coretax.models import l10n_id_bp21_template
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
        tax_id_state="valid",
    ):
        case = self._make_case(
            payment_method, workdays, gross, tax_id_state=tax_id_state
        )
        self.employer.mapping_ids.nitku = "0123456789012345000000"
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
