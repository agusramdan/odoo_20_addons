import hashlib
from datetime import date
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

from .test_nonpermanent_weekly_payments import TestPph21NonpermanentWeeklyPayments


@tagged("-at_install", "post_install")
class TestBp21(TestPph21NonpermanentWeeklyPayments):
    def _artifact(self, name):
        with file_open(f"l10n_id_payroll/tests/data/{name}", "rb") as artifact:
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
        self,
        payment_method="daily",
        gross=500_000,
        workdays=1,
        tax_id_state="valid",
        recipient_nitku="3174010101900001000000",
    ):
        case = self._make_case(
            payment_method, workdays, gross, tax_id_state=tax_id_state
        )
        mapping = self.env["l10n.id.payroll.pph21.employer.mapping"].search(
            [
                ("employer_id", "=", self.employer.id),
                ("company_id", "=", case["payslip"].company_id.id),
            ],
            limit=1,
        )
        mapping.write({"nitku": "0123456789012345000000"})
        if recipient_nitku:
            with Form(case["profile"]) as form:
                form.bp21_recipient_nitku = recipient_nitku
                form.bp21_recipient_nitku_source = "Recipient Tax Record 2026-02-001"
                form.bp21_recipient_nitku_reviewed = True
            case["profile"] = form.save()
        payslip = case["payslip"]
        payslip.compute_sheet()
        payslip.action_payslip_done()
        return payslip.l10n_id_pph21_snapshot_ids

    def _prepare(self, snapshot, allow_partial=False):
        wizard = self.env["l10n.id.bp21.export"].create(
            {
                "employer_id": snapshot.employer_id.id,
                "company_id": snapshot.paying_company_id.id,
                "tax_period": snapshot.tax_period,
                "allow_partial": allow_partial,
            }
        )
        for line in wizard.line_ids:
            line.write({
                "document_type": "PaymentProof",
                "document_number": f"PAY-{line.snapshot_id.id}",
                "document_date": line.snapshot_id.payment_date,
            })
        return wizard

    def test_official_pair_generates_schema_valid_xml_from_confirmed_snapshot(self):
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
        self.assertEqual(source.bp21_recipient_nitku, "3174010101900001000000")
        self.assertEqual(
            source.bp21_recipient_nitku_source, "Recipient Tax Record 2026-02-001"
        )
        source.employee_profile_id.write({
            "bp21_recipient_nitku": "3174010101900001000001",
        })
        self.assertEqual(source.bp21_recipient_nitku, "3174010101900001000000")

        with patch("socket.socket.connect", side_effect=AssertionError("Network call")):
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
            (
                "TaxPeriodMonth",
                "TaxPeriodYear",
                "CounterpartTin",
                "IDPlaceOfBusinessActivityOfIncomeRecipient",
                "StatusTaxExemption",
                "TaxCertificate",
                "TaxObjectCode",
                "Gross",
                "Deemed",
                "Rate",
                "Document",
                "DocumentNumber",
                "DocumentDate",
                "IDPlaceOfBusinessActivity",
                "WithholdingDate",
            ),
        )
        self.assertEqual(row.findtext("TaxPeriodMonth"), "2")
        self.assertEqual(row.findtext("TaxPeriodYear"), "2026")
        self.assertEqual(row.findtext("CounterpartTin"), source.tax_id_number)
        self.assertEqual(
            row.findtext("IDPlaceOfBusinessActivityOfIncomeRecipient"),
            "3174010101900001000000",
        )
        self.assertEqual(row.findtext("StatusTaxExemption"), "TK/0")
        self.assertEqual(row.findtext("TaxCertificate"), "N/A")
        self.assertEqual(row.findtext("TaxObjectCode"), "21-100-24")
        self.assertEqual(row.findtext("Gross"), "500000")
        self.assertEqual(row.findtext("Deemed"), "100")
        self.assertEqual(row.findtext("Rate"), "0.5")
        self.assertEqual(row.findtext("Document"), "PaymentProof")
        self.assertEqual(row.findtext("DocumentNumber"), f"PAY-{source.id}")
        self.assertEqual(row.findtext("DocumentDate"), source.payment_date.isoformat())
        self.assertEqual(row.findtext("IDPlaceOfBusinessActivity"), source.nitku)
        self.assertEqual(
            row.findtext("WithholdingDate"), source.payment_date.isoformat()
        )
        self.assertEqual(batch.snapshot_ids, source)
        self.assertEqual(
            batch.template_identity, "DJP BP21 2024-11-07 / Converter 2025-04-17"
        )
        self.assertEqual(batch.template_checksum, release.checksum)
        self.assertEqual(batch.converter_checksum, release.converter_checksum)
        self.assertEqual(
            batch.file_checksum, hashlib.sha256(batch.xml_file.content).hexdigest()
        )
        self.assertEqual(batch.generated_by_id, self.env.user)
        self.assertTrue(batch.generated_at)

    def test_all_supported_payment_patterns_map_to_official_bp21_codes(self):
        self._release()
        patterns = (
            ("monthly", 1_000_000, 1, "21-100-35", "100"),
            ("daily", 500_000, 1, "21-100-24", "100"),
            ("daily", 2_500_000, 1, "21-100-24", "100"),
            ("daily", 2_500_001, 1, "21-100-30", "50"),
            ("weekly", 4_000_000, 4, "21-100-24", "100"),
            ("weekly", 10_000_000, 4, "21-100-24", "100"),
            ("weekly", 12_000_000, 4, "21-100-30", "50"),
            ("unit", 4_000_000, 4, "21-100-24", "100"),
            ("job_completion", 4_000_000, 2, "21-100-24", "100"),
        )
        sources = [
            (self._confirm(method, gross, workdays), code, deemed)
            for method, gross, workdays, code, deemed in patterns
        ]
        wizard = self._prepare(sources[0][0])
        action = wizard.action_generate()
        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])
        rows = etree.fromstring(batch.xml_file.content).findall("./ListOfBp21/Bp21")
        rows_by_source = {
            row.findtext("DocumentNumber"): row for row in rows
        }

        self.assertEqual(len(rows), len(patterns))
        for source, code, deemed in sources:
            row = rows_by_source[f"PAY-{source.id}"]
            self.assertEqual(row.findtext("TaxObjectCode"), code)
            self.assertEqual(row.findtext("Deemed"), deemed)
            self.assertEqual(row.findtext("CounterpartTin"), source.tax_id_number)
            self.assertEqual(
                row.findtext("IDPlaceOfBusinessActivityOfIncomeRecipient"),
                source.bp21_recipient_nitku,
            )

    def test_missing_recipient_nitku_and_tax_identity_block_rows(self):
        self._release()
        eligible = self._confirm()
        missing_nitku = self._confirm(recipient_nitku=False)
        missing_tax_id = self._confirm(
            tax_id_state="no_valid_tax_id", recipient_nitku=False
        )
        wizard = self._prepare(eligible)

        self.assertIn(str(missing_nitku.id), wizard.blocked_rows)
        self.assertIn("recipient NITKU", wizard.blocked_rows)
        self.assertIn(str(missing_tax_id.id), wizard.blocked_rows)
        self.assertIn("NIK/NPWP", wizard.blocked_rows)
        self.assertEqual(wizard.ready_count, 1)
        with self.assertRaisesRegex(UserError, "partial"):
            wizard.action_generate()

        wizard.allow_partial = True
        action = wizard.action_generate()
        batch = self.env["l10n.id.bp21.batch"].browse(action["res_id"])
        self.assertTrue(batch.is_partial)
        self.assertEqual(batch.snapshot_ids, eligible)
        self.assertIn("recipient NITKU", batch.blocked_rows)
        self.assertEqual(
            len(etree.fromstring(batch.xml_file.content).findall("./ListOfBp21/Bp21")),
            1,
        )

    def test_profile_form_rejects_recipient_nitku_that_does_not_match_the_tax_id(self):
        case = self._make_case("daily", 1, 500_000)
        with self.assertRaises(ValidationError):
            with Form(case["profile"]) as form:
                form.bp21_recipient_nitku = "3174010101900002000000"
                form.bp21_recipient_nitku_source = "Recipient Tax Record 2026-02-001"
                form.bp21_recipient_nitku_reviewed = True

    def test_profile_form_requires_recipient_nitku_source_reference(self):
        case = self._make_case("daily", 1, 500_000)
        with self.assertRaises(ValidationError):
            with Form(case["profile"]) as form:
                form.bp21_recipient_nitku = "3174010101900001000000"
                form.bp21_recipient_nitku_reviewed = True

    def test_modified_pair_cannot_be_reviewed_and_manual_outcomes_are_append_only(self):
        template = self._artifact("bp21-template.zip")
        converter = self._artifact("bp21-converter.xlsx")
        changed_release = self._register(template, converter + b" ")
        with self.assertRaises(ValidationError):
            changed_release.action_review()

        source = self._confirm()
        with self.assertRaisesRegex(UserError, "reviewed current official"):
            self._prepare(source).action_generate()

        self._release()
        batch = self.env["l10n.id.bp21.batch"].browse(
            self._prepare(source).action_generate()["res_id"]
        )
        with self.assertRaises(AccessError):
            batch.write({"filename": "changed.xml"})
        with self.assertRaises(ValidationError):
            self.env["l10n.id.bp21.outcome"].create({
                "batch_id": batch.id,
                "snapshot_id": source.id,
                "state": "corrected",
                "document_reference": "BP21-1",
            })
        outcome = self.env["l10n.id.bp21.outcome"].create({
            "batch_id": batch.id,
            "snapshot_id": source.id,
            "state": "issued",
            "document_reference": "BP21-1",
        })
        with self.assertRaises(AccessError):
            outcome.write({"state": "cancelled"})

        next_batch = self.env["l10n.id.bp21.batch"].browse(
            self._prepare(source).action_generate()["res_id"]
        )
        self.assertNotEqual(batch, next_batch)
        self.assertEqual(batch.snapshot_ids, source)
        self.assertEqual(outcome.document_reference, "BP21-1")
        self.assertFalse(next_batch.outcome_ids)

    def test_tax_officer_must_be_assigned_to_the_employer(self):
        self._release()
        source = self._confirm()
        employer = source.employer_id
        outsider = self.env["res.users"].create({
            "name": "Unassigned BP21 Officer",
            "login": "bp21-unassigned-officer",
            "group_ids": [Command.set([
                self.env.ref("base.group_user").id,
                self.env.ref("l10n_id_payroll.group_pph21_user").id,
            ])],
            "company_id": self.env.company.id,
            "company_ids": [Command.set(self.env.company.ids)],
        })
        self.env.invalidate_all()
        with self.assertRaises(AccessError):
            self.env["l10n.id.bp21.export"].with_user(outsider).create({
                "employer_id": employer.id,
                "company_id": source.paying_company_id.id,
                "tax_period": source.tax_period,
            })
