import hashlib
from copy import deepcopy
from datetime import date
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

CATALOG = "https://www.pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml"
TEMPLATE_URL = "https://www.pajak.go.id/media/bpmp-043e3dc2"
CONVERTER_URL = "https://www.pajak.go.id/media/bpmp-excel-to-xml-v-3-0d913cdb"
TEMPLATE_DATE = date(2024, 11, 7)
CONVERTER_DATE = date(2025, 4, 17)
TEMPLATE_SHA256 = "d4973f18262cef8a0548be1e9b6e7c05fa844ae18360a15c456bc95cd27cbfb3"
CONVERTER_SHA256 = "2170302c6a210a98ef5edacf32c803d3b4c413a8a18a8abcc0c338e6fdd52b09"
IDENTITY = "DJP BPMP template 2024-11-07 / converter v3 2025-04-17"
ROW_FIELDS = (
    ("TaxPeriodMonth", "month"),
    ("TaxPeriodYear", "year"),
    ("CounterpartOpt", "status"),
    ("CounterpartPassport", "passport"),
    ("CounterpartTin", "recipient"),
    ("StatusTaxExemption", "ptkp"),
    ("Position", "position"),
    ("TaxCertificate", "facility"),
    ("TaxObjectCode", "code"),
    ("Gross", "gross"),
    ("Rate", "rate"),
    ("IDPlaceOfBusinessActivity", "nitku"),
    ("WithholdingDate", "date"),
)
VERIFIED_LAYOUTS = {
    (TEMPLATE_SHA256, CONVERTER_SHA256): tuple(value for _field, value in ROW_FIELDS),
}
XML_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
XSD_NS = "http://www.w3.org/2001/XMLSchema"


class BpmpTemplate(models.Model):
    _name = "l10n.id.bpmp.template"
    _description = "Reviewed DJP BPMP Template"
    _rec_name = "checksum"
    _order = "id desc"

    template_file = fields.Binary(required=True, attachment=False)
    checksum = fields.Char(string="Template SHA-256", required=True)
    converter_file = fields.Binary(required=True, attachment=False)
    converter_checksum = fields.Char(
        string="Converter SHA-256", compute="_compute_converter_checksum"
    )

    catalog_url = fields.Char(readonly=True)
    template_url = fields.Char(readonly=True)
    converter_url = fields.Char(readonly=True)
    template_date = fields.Date(readonly=True)
    converter_date = fields.Date(readonly=True)
    state = fields.Selection(
        [("draft", "Registered"), ("reviewed", "Reviewed")], readonly=True
    )
    reviewed_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    reviewed_at = fields.Datetime(readonly=True)

    officially_verified = fields.Boolean(compute="_compute_verified")

    @api.depends("converter_file")
    def _compute_converter_checksum(self):
        for release in self:
            release.converter_checksum = release._artifact_hashes()[1] or False

    @api.depends(
        "template_file",
        "converter_file",
        "checksum",
        "catalog_url",
        "template_url",
        "converter_url",
        "template_date",
        "converter_date",
        "state",
    )
    def _compute_verified(self):
        for release in self:
            release.officially_verified = bool(release._verified_layout())

    def _artifact_hashes(self):
        self.ensure_one()
        template = self.template_file.content if self.template_file else b""
        converter = self.converter_file.content if self.converter_file else b""
        return (
            hashlib.sha256(template).hexdigest() if template else "",
            hashlib.sha256(converter).hexdigest() if converter else "",
        )

    def _verified_layout(self):
        self.ensure_one()
        if self.state != "reviewed" or (
            self.catalog_url,
            self.template_url,
            self.converter_url,
            self.template_date,
            self.converter_date,
        ) != (CATALOG, TEMPLATE_URL, CONVERTER_URL, TEMPLATE_DATE, CONVERTER_DATE):
            return None
        template_checksum, converter_checksum = self._artifact_hashes()
        if self.checksum != template_checksum:
            return None
        return VERIFIED_LAYOUTS.get((template_checksum, converter_checksum))

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([
            dict(
                vals,
                state="draft",
                catalog_url=CATALOG,
                template_url=TEMPLATE_URL,
                converter_url=CONVERTER_URL,
                template_date=TEMPLATE_DATE,
                converter_date=CONVERTER_DATE,
                reviewed_by_id=False,
                reviewed_at=False,
            )
            for vals in vals_list
        ])

    def write(self, vals):
        raise UserError(self.env._("Register a new BPMP template for any changes."))

    def action_review(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(self.env._("This BPMP template was already reviewed."))
        self._layout()
        return super().write({
            "state": "reviewed",
            "reviewed_by_id": self.env.uid,
            "reviewed_at": fields.Datetime.now(),
        })

    def _layout(self):
        self.ensure_one()
        if (
            self.catalog_url,
            self.template_url,
            self.converter_url,
            self.template_date,
            self.converter_date,
        ) != (CATALOG, TEMPLATE_URL, CONVERTER_URL, TEMPLATE_DATE, CONVERTER_DATE):
            raise ValidationError(self.env._("Outdated BPMP template."))
        template_checksum, converter_checksum = self._artifact_hashes()
        if self.checksum != template_checksum:
            raise ValidationError(self.env._("BPMP template checksum mismatch."))
        layout = VERIFIED_LAYOUTS.get((template_checksum, converter_checksum))
        if not layout:
            raise ValidationError(self.env._(
                "The uploaded BPMP template and converter are not a reviewed DJP pair."
            ))

        template_data = self._zip_member(self.template_file.content, "bpmp.xml")
        root = self._parse(template_data)
        converter_data = self.converter_file.content
        table = self._parse(self._zip_member(
            converter_data, "xl/tables/table1.xml"
        ))
        single_cells = self._parse(self._zip_member(
            converter_data, "xl/tables/tableSingleCells1.xml"
        ))
        xml_map = self._parse(self._zip_member(converter_data, "xl/xmlMaps.xml"))
        schema = self._converter_schema(table, single_cells, xml_map, layout)

        expected_fields = tuple(field for field, _value in ROW_FIELDS)
        rows = root.find("ListOfMmPayroll") if root.tag == "MmPayrollBulk" else None
        if (
            len(root) != 2
            or root[0].tag != "TIN"
            or len(root[0])
            or not (root[0].text or "").strip()
            or rows is None
            or not len(rows)
            or any(row.tag != "MmPayroll" for row in rows)
            or any(tuple(field.tag for field in row) != expected_fields for row in rows)
        ):
            raise ValidationError(self.env._("The BPMP layouts do not match."))

        control = rows[0]
        control_values = dict(zip(expected_fields, (field.text for field in control), strict=True))
        if (
            control_values["CounterpartOpt"] != "Resident"
            or control_values["TaxCertificate"] != "N/A"
            or control_values["TaxObjectCode"] != "21-100-01"
        ):
            raise ValidationError(self.env._("Invalid BPMP converter control row."))
        reviewed_control = deepcopy(root)
        for row in reviewed_control[1][1:]:
            reviewed_control[1].remove(row)
        if not schema.validate(etree.ElementTree(reviewed_control)):
            raise ValidationError(self.env._(
                "The BPMP control row does not match the reviewed schema."
            ))
        return root, schema

    def _converter_schema(self, table, single_cells, xml_map, layout):
        namespaces = {"ss": XML_NS, "xsd": XSD_NS}
        expected_fields = tuple(field for field, _value in ROW_FIELDS)
        columns = table.xpath("./ss:tableColumns/ss:tableColumn", namespaces=namespaces)
        if len(columns) != len(layout):
            raise ValidationError(self.env._("The BPMP converter columns do not match."))
        expected_path = "/MmPayrollBulk/ListOfMmPayroll/MmPayroll/{}"
        mapped_fields = []
        for column in columns:
            field = column.get("uniqueName")
            xml_column = column.find("ss:xmlColumnPr", namespaces)
            if (
                field not in expected_fields
                or xml_column is None
                or xml_column.get("xpath") != expected_path.format(field)
            ):
                raise ValidationError(self.env._("The BPMP converter columns do not match."))
            mapped_fields.append(field)
        if len(set(mapped_fields)) != len(expected_fields):
            raise ValidationError(self.env._("The BPMP converter columns do not match."))

        tin_cells = single_cells.xpath(".//ss:singleXmlCell", namespaces=namespaces)
        if len(tin_cells) != 1:
            raise ValidationError(self.env._("The BPMP payer mapping does not match."))
        tin_column = tin_cells[0].find("ss:xmlCellPr", namespaces)
        tin_xml = tin_column.find("ss:xmlPr", namespaces) if tin_column is not None else None
        if (
            tin_column is None
            or tin_column.get("uniqueName") != "TIN"
            or tin_xml is None
            or tin_xml.get("xpath") != "/MmPayrollBulk/TIN"
        ):
            raise ValidationError(self.env._("The BPMP payer mapping does not match."))

        schemas = xml_map.xpath(".//xsd:schema", namespaces=namespaces)
        if len(schemas) != 1:
            raise ValidationError(self.env._("The BPMP converter XML schema is missing."))
        schema_fields = schemas[0].xpath(
            "./xsd:complexType[@name='MmPayrollType']/xsd:sequence/xsd:element/@name",
            namespaces=namespaces,
        )
        if tuple(schema_fields) != expected_fields:
            raise ValidationError(self.env._("The BPMP XML schema fields do not match."))
        try:
            return etree.XMLSchema(schemas[0])
        except etree.XMLSchemaParseError as error:
            raise ValidationError(self.env._("Invalid BPMP converter XML schema.")) from error

    def _zip_member(self, data, filename):
        try:
            with ZipFile(BytesIO(data)) as archive:
                member = archive.getinfo(filename)
                if member.file_size > 1_048_576:
                    raise ValidationError(self.env._("Invalid BPMP artifact size."))
                return archive.read(member)
        except (BadZipFile, KeyError) as error:
            raise ValidationError(self.env._("Invalid BPMP converter or template file.")) from error

    def _parse(self, data):
        parser = etree.XMLParser(
            resolve_entities=False,
            load_dtd=False,
            no_network=True,
            remove_comments=True,
            remove_pis=True,
        )
        try:
            root = etree.fromstring(data, parser)
        except etree.XMLSyntaxError as error:
            raise ValidationError(self.env._("Invalid BPMP XML.")) from error
        if root.getroottree().docinfo.doctype:
            raise ValidationError(self.env._("Unsupported BPMP XML structure."))
        return root

    def _render(self, snapshots):
        columns = self._verified_layout()
        if not columns:
            raise UserError(self.env._(
                "Export blocked. This release has no verified official BPMP layout "
                "for the registered template and converter output."
            ))
        root, schema = self._layout()
        root[0].text = snapshots[0].employer_npwp
        rows = root[1]
        prototype = rows[0]
        del rows[:]
        for source in snapshots:
            row = deepcopy(prototype)
            values = {
                "month": str(source.tax_period.month),
                "year": str(source.tax_year),
                "recipient": source.tax_id_number,
                "ptkp": source.ptkp_code,
                "position": source.bpmp_position,
                "gross": str(int(source.taxable_gross)),
                "rate": str(source.ter_rate_percent).removesuffix(".0"),
                "nitku": source.nitku,
                "date": source.payment_date.isoformat(),
                "status": "Resident",
                "passport": None,
                "facility": "N/A",
                "code": "21-100-01",
            }
            for field, name in zip(row, columns, strict=True):
                field.text = values[name]
            rows.append(row)
        if not schema.validate(etree.ElementTree(root)):
            raise ValidationError(self.env._(
                "Generated BPMP XML does not match the reviewed schema."
            ))
        return etree.tostring(root, encoding="UTF-8", xml_declaration=True)
