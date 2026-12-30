import hashlib
from base64 import b64encode
from datetime import date
from io import BytesIO
from unittest.mock import patch
from zipfile import ZipFile

from lxml import etree

from odoo import Command
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

from odoo.addons.base.tests.common import new_test_user
from odoo.addons.l10n_id_payroll_pph21_coretax.models import l10n_id_bpmp_template
from odoo.addons.l10n_id_payroll_pph21.tests.test_permanent_monthly_ter import (
    TestPph21PermanentMonthlyTer,
)


# Synthetic XML names exercise offline matching without implying DJP compatibility.
SAMPLE = b"""<TestBPMP><Payer>0012345678910000</Payer><Rows><Row>
<Month>3</Month><Year>2025</Year><Status>Resident</Status>
<Recipient>3217122601770007</Recipient><Passport/><PTKP>TK/0</PTKP>
<Position>Staf</Position><Facility>N/A</Facility><Code>21-100-01</Code>
<Gross>10000000</Gross><Rate>2</Rate><Branch>0012345678910000000000</Branch>
<Date>2025-03-16</Date></Row></Rows></TestBPMP>"""
TEMPLATE = SAMPLE.replace(b"Staf", b"Example")



fixture_layout = patch.dict(l10n_id_bpmp_template.VERIFIED_LAYOUTS, {
    (hashlib.sha256(TEMPLATE).hexdigest(), hashlib.sha256(SAMPLE).hexdigest()): (
        "month", "year", "status", "recipient", "passport", "ptkp", "position",
        "facility", "code", "gross", "rate", "nitku", "date",
    ),
})


class TestBpmp(TestPph21PermanentMonthlyTer):
    def _artifact(self, name):
        path = f"l10n_id_payroll_pph21_coretax/tests/data/{name}"
        with file_open(path, "rb") as artifact:
            return artifact.read()

    def _release(self, template=TEMPLATE, sample=SAMPLE):
        release = self._register(template, sample)
        release.action_review()
        return release

    def _register(self, template=TEMPLATE, sample=SAMPLE):
        return self.env["l10n.id.bpmp.template"].create({
            "template_file": BinaryBytes(template),
            "checksum": hashlib.sha256(template).hexdigest(),
            "converter_file": BinaryBytes(sample),
        })

    def _confirm(self):
        case = self._make_case(tax_id_state="valid")
        case["profile"].write({
            "tax_id_state": "valid", "tax_id_number": "3171011506900001",
        })
        case["employer"].mapping_ids.nitku = "0123456789012345000001"
        slip = case["payslip"]
        slip.contract_id.job_id = self.env["hr.job"].create({"name": "Sales & IT"})
        slip.action_payslip_done()
        return slip

    def _prepare(self):
        return self.env["l10n.id.bpmp.export"].create({
            "employer_id": self.employer.id,
            "tax_period": date(2026, 2, 1),
        })

    def test_official_template_pair_generates_converter_schema_valid_xml(self):
        template = self._artifact("bpmp-template.zip")
        converter = self._artifact("bpmp-converter.xlsx")
        release = self._release(template, converter)

        self.assertTrue(release.officially_verified)
        self.assertEqual(release.template_date, date(2024, 11, 7))
        self.assertEqual(release.converter_date, date(2025, 4, 17))
        self.assertEqual(
            release.checksum,
            "d4973f18262cef8a0548be1e9b6e7c05fa844ae18360a15c456bc95cd27cbfb3",
        )
        self.assertEqual(
            release.converter_checksum,
            "2170302c6a210a98ef5edacf32c803d3b4c413a8a18a8abcc0c338e6fdd52b09",
        )

        slip = self._confirm()
        source = slip.l10n_id_pph21_snapshot_ids
        self.employer = source.employer_id
        with patch("socket.socket.connect", side_effect=AssertionError("Network call")):
            action = self._prepare().action_generate()

        batch = self.env["l10n.id.bpmp.batch"].browse(action["res_id"])
        xml = batch.xml_file.content
        document = etree.fromstring(xml, etree.XMLParser(no_network=True))
        with ZipFile(BytesIO(converter)) as archive:
            workbook_map = etree.fromstring(archive.read("xl/xmlMaps.xml"))
        converter_xsd = workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        )
        schema = etree.XMLSchema(converter_xsd)

        self.assertTrue(schema.validate(document), schema.error_log.last_error)
        self.assertEqual(document.tag, "MmPayrollBulk")
        self.assertEqual(document.findtext("TIN"), source.employer_npwp)
        row = document.find("./ListOfMmPayroll/MmPayroll")
        self.assertEqual(
            tuple(field.tag for field in row),
            (
                "TaxPeriodMonth", "TaxPeriodYear", "CounterpartOpt",
                "CounterpartPassport", "CounterpartTin", "StatusTaxExemption",
                "Position", "TaxCertificate", "TaxObjectCode", "Gross", "Rate",
                "IDPlaceOfBusinessActivity", "WithholdingDate",
            ),
        )
        self.assertEqual(row.findtext("CounterpartTin"), source.tax_id_number)
        self.assertEqual(row.findtext("Position"), "Sales & IT")
        self.assertEqual(row.findtext("TaxObjectCode"), "21-100-01")
        self.assertEqual(batch.template_checksum, release.checksum)
        self.assertEqual(batch.converter_checksum, release.converter_checksum)
        self.assertEqual(batch.template_identity, l10n_id_bpmp_template.IDENTITY)
        self.assertEqual(batch.snapshot_ids, source)

    def test_changed_official_converter_pair_cannot_be_reviewed(self):
        template = self._artifact("bpmp-template.zip")
        converter = self._artifact("bpmp-converter.xlsx") + b" "

        with self.assertRaises(ValidationError):
            self._release(template, converter)

    def test_rpc_binary_uploads_are_hashed_from_decoded_artifact_bytes(self):
        template = self._artifact("bpmp-template.zip")
        converter = self._artifact("bpmp-converter.xlsx")
        release = self.env["l10n.id.bpmp.template"].create({
            "template_file": b64encode(template).decode("ascii"),
            "checksum": "caller supplied checksum is ignored",
            "converter_file": {
                "content": b64encode(converter).decode("ascii"),
                "filename": "bpmp-converter.xlsx",
            },
            "converter_checksum": "caller supplied checksum is ignored",
        })

        self.assertEqual(release.checksum, hashlib.sha256(template).hexdigest())
        self.assertEqual(
            release.converter_checksum,
            hashlib.sha256(converter).hexdigest(),
        )
        release.action_review()
        self.assertTrue(release.officially_verified)

    @fixture_layout
    def test_monthly_file_uses_confirmed_values_and_reviewed_layout(self):
        release = self._release()
        slip = self._confirm()
        source = slip.l10n_id_pph21_snapshot_ids
        self.employer = source.employer_id
        source.employee_profile_id.tax_id_number = "changed"
        slip.contract_id.job_id.name = "changed"
        with patch("socket.socket.connect", side_effect=AssertionError("Network call")):
            action = self._prepare().action_generate()
        batch = self.env["l10n.id.bpmp.batch"].browse(action["res_id"])
        xml = batch.xml_file.content
        root = etree.fromstring(xml)
        self.assertEqual(root.tag, "TestBPMP")
        self.assertEqual(root.findtext("Payer"), "0123456789012345")
        self.assertEqual([node.text for node in root.find("Rows/Row")], [
            "2", "2026", "Resident", "3171011506900001", None, "TK/0",
            "Sales & IT", "N/A", "21-100-01", "10000000", "2",
            "0123456789012345000001", "2026-02-05",
        ])
        self.assertEqual(batch.snapshot_ids, source)
        self.assertEqual(batch.file_checksum, hashlib.sha256(xml).hexdigest())
        self.assertEqual(batch.template_id, release)
        self.assertEqual(batch.template_checksum, hashlib.sha256(TEMPLATE).hexdigest())
        self.assertIn("2024-11-07", batch.template_identity)
        self.assertEqual(batch.create_uid, self.env.user)
        self.assertTrue(batch.create_date)

    @fixture_layout
    def test_only_reviewed_template_and_matching_control_row_are_accepted(self):
        for template, sample in [
            (TEMPLATE + b" ", SAMPLE),
            (TEMPLATE, SAMPLE.replace(b"21-100-01", b"21-100-02")),
            (TEMPLATE, SAMPLE.replace(b"Resident", b"Foreign")),
            (TEMPLATE, SAMPLE.replace(b"Rate", b"Value")),
        ]:
            with self.assertRaises(ValidationError):
                self._release(template, sample)
        self.employer = self._confirm().l10n_id_pph21_snapshot_ids.employer_id
        with self.assertRaisesRegex(UserError, "template"):
            self._prepare().action_generate()
        release = self._register()
        self.assertEqual(release.state, "draft")
        with self.assertRaisesRegex(UserError, "template"):
            self._prepare().action_generate()
        release.action_review()
        self.assertEqual(release.state, "reviewed")
        self.assertEqual(release.reviewed_by_id, self.env.user)
        self.assertTrue(release.reviewed_at)
        self.assertIn("pajak.go.id", release.catalog_url)
        self.assertEqual(release.template_date, date(2024, 11, 7))
        self.assertEqual(release.converter_date, date(2025, 4, 17))
        with self.assertRaises(UserError):
            release.write({"checksum": "invalid"})

    def test_review_alone_cannot_enable_an_unverified_layout(self):
        release = self._register()
        with self.assertRaises(ValidationError):
            release.action_review()
        self.assertEqual(release.state, "draft")
        self.assertFalse(release.officially_verified)

    @fixture_layout
    def test_partial_export_requires_acknowledgement_and_keeps_blockers(self):
        self._release()
        slip = self._confirm()
        source = slip.l10n_id_pph21_snapshot_ids
        self.employer = source.employer_id
        self.employer.mapping_ids.nitku = "9999999999999999000001"
        employee = self.env["hr.employee"].create({"name": "Blocked employee"})
        employee.version_id.write({
            "contract_date_start": date(2026, 1, 1), "wage": 10_000_000,
        })
        source.employee_profile_id.copy({
            "employee_id": employee.id, "tax_id_number": "invalid",
            "employee_category": "permanent", "tax_id_state": "valid",
            "ptkp_review_state": "reviewed", "tax_id_type": "nik",
        })
        other = slip.copy({
            "employee_id": employee.id, "contract_id": employee.version_id.id,
            "state": "draft", "line_ids": [Command.clear()],
            "l10n_id_pph21_payment_method": "monthly",
            "l10n_id_pph21_payment_date": date(2026, 2, 5),
        })
        other.action_payslip_done()
        wizard = self._prepare()
        self.assertIn("NITKU", wizard.blocked_rows)
        self.assertIn("NIK", wizard.blocked_rows)
        self.assertIn("position", wizard.blocked_rows)
        self.assertEqual(wizard.ready_count, 1)
        with self.assertRaisesRegex(UserError, "partial"):
            wizard.action_generate()
        wizard.allow_partial = True
        action = wizard.action_generate()
        batch = self.env["l10n.id.bpmp.batch"].browse(action["res_id"])
        self.assertTrue(batch.is_partial)
        self.assertEqual(batch.blocked_rows, wizard.blocked_rows)
        self.assertEqual(batch.snapshot_ids, source)
        self.assertEqual(len(etree.fromstring(batch.xml_file.content)[1]), 1)

    @fixture_layout
    def test_invalid_and_empty_periods_cannot_generate_a_batch(self):
        self._release()
        slip = self._confirm()
        self.employer = slip.l10n_id_pph21_snapshot_ids.employer_id
        wizard = self._prepare()
        wizard.tax_period = date(2026, 2, 10)
        with self.assertRaisesRegex(UserError, "first day"):
            wizard.action_generate()
        wizard.tax_period = date(2026, 3, 1)
        with self.assertRaisesRegex(UserError, "No eligible"):
            wizard.action_generate()
        wizard.tax_period = date(2026, 2, 1)
        wizard.tax_object_code = "21-100-02"
        with self.assertRaisesRegex(UserError, "21-100-01"):
            wizard.action_generate()

    @fixture_layout
    def test_manual_history_survives_refund_and_replacement(self):
        self._release()
        slip = self._confirm()
        source = slip.l10n_id_pph21_snapshot_ids
        self.employer = source.employer_id
        wizard = self._prepare()
        Batch = self.env["l10n.id.bpmp.batch"]
        original = Batch.browse(wizard.action_generate()["res_id"])
        xml = original.xml_file.content
        for status in ("rejected", "imported", "issued", "corrected", "cancelled"):
            self.env["l10n.id.bpmp.outcome"].create({
                "batch_id": original.id,
                "snapshot_id": source.id,
                "state": status,
                "document_reference": "DOC-1",
                "action_reference": f"REF-{status}",
                "details": "Manual entry",
            })
        slip.refund_sheet()
        with self.assertRaisesRegex(UserError, "No eligible"):
            wizard.action_generate()
        action = slip.action_l10n_id_pph21_create_replacement()
        replacement = slip.browse(action["res_id"])
        replacement.write({
            "l10n_id_pph21_payment_date": date(2026, 2, 5),
            "l10n_id_pph21_payment_method": "monthly",
            "l10n_id_pph21_recalculation_reason": "Updated position",
        })
        replacement.action_payslip_done()
        new = Batch.browse(wizard.action_generate()["res_id"])
        self.assertNotEqual(original, new)
        self.assertEqual(new.snapshot_ids, replacement.l10n_id_pph21_snapshot_ids)
        self.assertEqual(original.snapshot_ids, source)
        self.assertEqual(original.xml_file.content, xml)
        self.assertEqual(original.outcome_ids.mapped("state"), [
            "cancelled", "corrected", "issued", "imported", "rejected",
        ])
        self.assertEqual(original.outcome_ids[0].action_reference, "REF-cancelled")
        self.assertEqual(original.outcome_ids[1].document_reference, "DOC-1")
        self.assertFalse(new.outcome_ids)
        with self.assertRaises(ValidationError):
            original.outcome_ids[0].copy({"batch_id": new.id, "state": "issued"})

    @fixture_layout
    def test_only_assigned_tax_users_can_export_and_append_history(self):
        release = self._release()
        slip = self._confirm()
        self.employer = slip.l10n_id_pph21_snapshot_ids.employer_id
        officer = new_test_user(
            self.env, login="bpmp_tax",
            groups="base.group_user,l10n_id_payroll_pph21.group_pph21_user",
        )
        payroll = new_test_user(
            self.env, login="bpmp_payroll",
            groups="base.group_user,payroll.group_payroll_user",
        )
        wizard = self._prepare()
        with self.assertRaises(AccessError):
            wizard.with_user(payroll).action_generate()
        with self.assertRaises(AccessError):
            release.with_user(officer).action_review()
        with self.assertRaises(AccessError):
            wizard.with_user(officer).create({
                "employer_id": self.employer.id, "tax_period": wizard.tax_period,
            })
        self.employer.user_ids = [Command.link(officer.id)]
        self.env.invalidate_all()
        tax_wizard = wizard.with_user(officer).create({
            "employer_id": self.employer.id, "tax_period": wizard.tax_period,
        })
        action = tax_wizard.action_generate()
        batch = tax_wizard.env["l10n.id.bpmp.batch"].browse(action["res_id"])
        self.assertEqual(batch.create_uid, officer)
        entry = tax_wizard.env["l10n.id.bpmp.outcome"].create({
            "batch_id": batch.id, "state": "imported", "action_reference": "Import #1",
        })
        self.assertEqual(entry.create_uid, officer)
        for record in (batch, entry):
            with self.assertRaises(AccessError):
                record.unlink()
            with self.assertRaises(AccessError):
                record.with_user(payroll).read()
        with self.assertRaises(AccessError):
            batch.write({"filename": "tampered"})
        with self.assertRaises(AccessError):
            batch.copy()
        with self.assertRaises(AccessError):
            entry.write({"state": "issued"})
        self.employer.user_ids = [Command.unlink(officer.id)]
        with self.assertRaises(AccessError):
            batch.read(["xml_file"])
        with self.assertRaises(AccessError):
            entry.read(["action_reference"])

    def test_preparation_form_warns_when_no_verified_template(self):
        self._register()
        self.employer = self._confirm().l10n_id_pph21_snapshot_ids.employer_id
        with Form(self.env["l10n.id.bpmp.export"]) as form:
            form.employer_id = self.employer
            form.tax_period = date(2026, 2, 1)
            self.assertFalse(form.verified)
            self.assertEqual(form.ready_count, 1)

    def test_invalid_preparation_inputs_are_visible_before_generation(self):
        self.employer = self._confirm().l10n_id_pph21_snapshot_ids.employer_id
        wizard = self._prepare()
        wizard.tax_object_code = "21-100-02"
        wizard.tax_period = date(2026, 2, 2)
        self.assertIn("21-100-01", wizard.blocked_rows)
        self.assertIn("first day", wizard.blocked_rows)
        self.assertEqual(wizard.ready_count, 0)

    @fixture_layout
    def test_all_blocked_cannot_be_exported_even_as_partial(self):
        self._release()
        case = self._make_case()
        self.employer = case["employer"]
        self.employer.npwp = "0000000000000000"
        case["income_rule"].amount_python_compute = "result = 0"
        slip = case["payslip"]
        slip.action_payslip_done()
        wizard = self._prepare()
        self.assertIn("payer NPWP", wizard.blocked_rows)
        self.assertIn("NIK", wizard.blocked_rows)
        self.assertIn("gross", wizard.blocked_rows)
        wizard.allow_partial = True
        with self.assertRaisesRegex(UserError, "No eligible"):
            wizard.action_generate()

    @fixture_layout
    def test_other_tax_methods_are_outside_bpmp(self):
        self._release()
        case = self._make_case(employee_category="non_permanent", tax_id_state="valid")
        self.employer = case["employer"]
        slip = case["payslip"]
        slip.action_payslip_done()
        wizard = self._prepare()
        self.assertFalse(wizard.blocked_rows)
        self.assertEqual(wizard.ready_count, 0)
        with self.assertRaisesRegex(UserError, "No eligible"):
            wizard.action_generate()

    @fixture_layout
    def test_history_is_immutable_even_during_privileged_maintenance(self):
        self._release()
        self.employer = self._confirm().l10n_id_pph21_snapshot_ids.employer_id
        with patch("socket.socket.connect", side_effect=AssertionError("Network call")):
            action = self._prepare().action_generate()
        batch = self.env["l10n.id.bpmp.batch"].sudo().browse(action["res_id"])
        entry = self.env["l10n.id.bpmp.outcome"].create({
            "batch_id": batch.id, "state": "imported",
        })
        with self.assertRaises(UserError):
            batch.write({"snapshot_ids": [Command.clear()]})
        with self.assertRaises(UserError):
            entry.sudo().write({"state": "cancelled"})
        with self.assertRaises(UserError):
            entry.sudo().unlink()
        with self.assertRaises(UserError):
            batch.copy()
