import base64
import binascii
import hashlib
from copy import deepcopy
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.binary import BinaryBytes


CATALOG = "https://www.pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml"
TEMPLATE_DATE = date(2024, 11, 7)
CONVERTER_DATE = date(2025, 4, 17)
IDENTITY = "DJP BP21 2024-11-07 / Converter 2025-04-17"
TEMPLATE_CHECKSUM = (
    "0cda03753cf7c9985358ed68c302e86c53c88a4e7640db55bc8b5504a1aa6f12"
)
CONVERTER_CHECKSUM = (
    "511bec3d57f61f2273112fdbae66b373be372df12c3ae13146d8373d1ca840cf"
)
FIELD_NAMES = (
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
)
VERIFIED_LAYOUTS = {
    (TEMPLATE_CHECKSUM, CONVERTER_CHECKSUM): FIELD_NAMES,
}


class Bp21Template(models.Model):
    _name = "l10n.id.bp21.template"
    _description = "Reviewed DJP BP21 Template"
    _rec_name = "checksum"
    _order = "id desc"

    template_file = fields.Binary(required=True, attachment=False)
    checksum = fields.Char(string="Template SHA-256", required=True, readonly=True)
    converter_file = fields.Binary(required=True, attachment=False)
    converter_checksum = fields.Char(
        string="Converter SHA-256", required=True, readonly=True
    )
    catalog_url = fields.Char(readonly=True)
    template_date = fields.Date(readonly=True)
    converter_date = fields.Date(readonly=True)
    state = fields.Selection(
        [("draft", "Registered"), ("reviewed", "Reviewed")], readonly=True
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    reviewed_at = fields.Datetime(readonly=True)
    officially_verified = fields.Boolean(compute="_compute_verified")

    @api.depends("template_file", "converter_file", "state")
    def _compute_verified(self):
        for release in self:
            release.officially_verified = bool(release._verified_layout())

    def _verified_layout(self):
        self.ensure_one()
        if self.state != "reviewed":
            return None
        return VERIFIED_LAYOUTS.get((self.checksum, self.converter_checksum))

    def _artifact_bytes(self, value):
        if isinstance(value, dict):
            value = value.get("content")
        if hasattr(value, "content"):
            value = value.content
        elif isinstance(value, str):
            try:
                value = base64.b64decode(value, validate=True)
            except (binascii.Error, ValueError) as error:
                raise ValidationError(
                    self.env._("Invalid BP21 template or converter file.")
                ) from error
        if not isinstance(value, bytes):
            raise ValidationError(
                self.env._("Invalid BP21 template or converter file.")
            )
        return value

    @api.model_create_multi
    def create(self, vals_list):
        registered = []
        for values in vals_list:
            if not values.get("template_file") or not values.get("converter_file"):
                raise ValidationError(self.env._("Upload both official BP21 files."))
            template = self._artifact_bytes(values["template_file"])
            converter = self._artifact_bytes(values["converter_file"])
            if not template or not converter:
                raise ValidationError(self.env._("Upload both official BP21 files."))
            registered.append({
                **values,
                "template_file": BinaryBytes(template),
                "converter_file": BinaryBytes(converter),
                "checksum": hashlib.sha256(template).hexdigest(),
                "converter_checksum": hashlib.sha256(converter).hexdigest(),
                "state": "draft",
                "catalog_url": CATALOG,
                "template_date": TEMPLATE_DATE,
                "converter_date": CONVERTER_DATE,
                "reviewed_by_id": False,
                "reviewed_at": False,
            })
        return super().create(registered)

    def write(self, vals):
        raise UserError(self.env._("Register a new BP21 template for any changes."))

    def unlink(self):
        raise UserError(self.env._("Reviewed BP21 template history cannot be deleted."))

    def action_review(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(self.env._("This BP21 template was already reviewed."))
        self._layout()
        return super().write({
            "state": "reviewed",
            "reviewed_by_id": self.env.uid,
            "reviewed_at": fields.Datetime.now(),
        })

    def _layout(self):
        self.ensure_one()
        if (self.catalog_url, self.template_date, self.converter_date) != (
            CATALOG,
            TEMPLATE_DATE,
            CONVERTER_DATE,
        ):
            raise ValidationError(self.env._("Outdated BP21 template."))
        template_bytes = self.template_file.content
        converter_bytes = self.converter_file.content
        checksum_pair = (
            hashlib.sha256(template_bytes).hexdigest(),
            hashlib.sha256(converter_bytes).hexdigest(),
        )
        if (
            checksum_pair not in VERIFIED_LAYOUTS
            or checksum_pair != (self.checksum, self.converter_checksum)
        ):
            raise ValidationError(
                self.env._("This BP21 template and converter pair is not verified.")
            )
        root = self._parse(self._zip_entry(template_bytes, "bp21.xml"))
        if (
            root.tag != "Bp21Bulk"
            or len(root) != 2
            or root[0].tag != "TIN"
            or len(root[0])
            or root[1].tag != "ListOfBp21"
        ):
            raise ValidationError(
                self.env._("Unsupported official BP21 XML structure.")
            )
        rows = root[1].findall("Bp21")
        if not rows or any(
            tuple(field.tag for field in row) != FIELD_NAMES for row in rows
        ):
            raise ValidationError(
                self.env._("The BP21 template row layout is unsupported.")
            )
        self._check_converter_layout(converter_bytes)
        schema = self._converter_schema(converter_bytes)
        if not schema.validate(root):
            raise ValidationError(
                self.env._(
                    "The official BP21 template does not match its converter schema."
                )
            )
        return root

    def _check_converter_layout(self, content):
        workbook_map = self._parse(self._zip_entry(content, "xl/xmlMaps.xml"))
        workbook_table = self._parse(
            self._zip_entry(content, "xl/tables/table1.xml")
        )
        schema = workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        )
        bp21_type = (
            schema.find(
                "{http://www.w3.org/2001/XMLSchema}complexType"
                "[@name='Bp21Type']"
            )
            if schema is not None
            else None
        )
        sequence = (
            bp21_type.find("{http://www.w3.org/2001/XMLSchema}sequence")
            if bp21_type is not None
            else None
        )
        schema_layout = tuple(
            element.get("name")
            for element in (sequence if sequence is not None else ())
            if element.tag == "{http://www.w3.org/2001/XMLSchema}element"
        )
        namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        table_columns = workbook_table.find(f"{namespace}tableColumns")
        converter_paths = (
            [
                column.get("xpath", "")
                for column in table_columns.findall(
                    f"{namespace}tableColumn/{namespace}xmlColumnPr"
                )
            ]
            if table_columns is not None
            else []
        )
        prefix = "/Bp21Bulk/ListOfBp21/Bp21/"
        mapped_fields = tuple(
            path.removeprefix(prefix)
            for path in converter_paths
            if path.startswith(prefix)
        )
        if (
            schema_layout != FIELD_NAMES
            or table_columns is None
            or int(table_columns.get("count", "0")) != len(FIELD_NAMES)
            or len(converter_paths) != len(FIELD_NAMES)
            or len(set(converter_paths)) != len(FIELD_NAMES)
            or len(mapped_fields) != len(FIELD_NAMES)
            or set(mapped_fields) != set(FIELD_NAMES)
        ):
            raise ValidationError(
                self.env._("The BP21 converter field map is unsupported.")
            )

    def _render(self, snapshots, reference_documents):
        self.ensure_one()
        columns = self._verified_layout()
        if not columns:
            raise UserError(
                self.env._(
                    "Export blocked. This release has no verified official BP21 layout."
                )
            )
        root = self._layout()
        root[0].text = snapshots[0].employer_npwp
        list_of_bp21 = root[1]
        prototype = list_of_bp21[0]
        del list_of_bp21[:]
        for source in snapshots:
            document = reference_documents[source.id]
            deemed = 50 if source.calculation_method == "article17_half" else 100
            rate = self._effective_rate(source, deemed)
            values = {
                "TaxPeriodMonth": str(source.tax_period.month),
                "TaxPeriodYear": str(source.tax_year),
                "CounterpartTin": source.tax_id_number,
                "IDPlaceOfBusinessActivityOfIncomeRecipient": (
                    source.bp21_recipient_nitku
                ),
                "StatusTaxExemption": source.ptkp_code,
                "TaxCertificate": "N/A",
                "TaxObjectCode": source._bp21_tax_object_code(),
                "Gross": str(int(source.taxable_gross)),
                "Deemed": str(deemed),
                "Rate": rate,
                "Document": document["document_type"],
                "DocumentNumber": document["document_number"],
                "DocumentDate": document["document_date"].isoformat(),
                "IDPlaceOfBusinessActivity": source.nitku,
                "WithholdingDate": source.payment_date.isoformat(),
            }
            row = deepcopy(prototype)
            for field, name in zip(row, columns, strict=True):
                field.text = values[name]
            list_of_bp21.append(row)
        xml = etree.tostring(
            root, encoding="UTF-8", xml_declaration=True, pretty_print=True
        )
        schema = self._converter_schema(self.converter_file.content)
        result = etree.fromstring(xml, etree.XMLParser(no_network=True))
        if not schema.validate(result):
            raise ValidationError(
                self.env._(
                    "Generated BP21 XML does not match the verified schema: %(error)s",
                    error=schema.error_log.last_error.message,
                )
            )
        return xml

    def _effective_rate(self, source, deemed):
        if source.withholding_amount == 0:
            return "0"
        gross = Decimal(str(source.taxable_gross))
        tax = Decimal(str(source.withholding_amount))
        rate = tax * Decimal("10000") / (gross * Decimal(str(deemed)))
        rate = rate.quantize(Decimal("0.00000001"), rounding=ROUND_HALF_UP)
        return format(rate.normalize(), "f")

    def _converter_schema(self, content):
        workbook_map = self._parse(self._zip_entry(content, "xl/xmlMaps.xml"))
        schema_node = workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        )
        if schema_node is None:
            raise ValidationError(self.env._("The BP21 converter has no XML schema."))
        try:
            return etree.XMLSchema(schema_node)
        except etree.XMLSchemaParseError as error:
            raise ValidationError(
                self.env._("Invalid BP21 converter XML schema.")
            ) from error

    def _zip_entry(self, content, name):
        try:
            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()
                if len(entries) > 64 or sum(
                    entry.file_size for entry in entries
                ) > 2_000_000:
                    raise ValidationError(
                        self.env._("BP21 artifact archive is too large.")
                    )
                entry = archive.getinfo(name)
                if entry.file_size > 500_000:
                    raise ValidationError(
                        self.env._("BP21 artifact file is too large.")
                    )
                return archive.read(entry)
        except (BadZipFile, KeyError, OSError, RuntimeError) as error:
            raise ValidationError(
                self.env._("Invalid BP21 template or converter archive.")
            ) from error

    def _parse(self, data):
        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            load_dtd=False,
            huge_tree=False,
        )
        try:
            return etree.fromstring(data, parser)
        except etree.XMLSyntaxError as error:
            raise ValidationError(
                self.env._("Invalid BP21 template or converter XML.")
            ) from error
