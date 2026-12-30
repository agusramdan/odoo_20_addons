import base64
import binascii
import hashlib
from copy import deepcopy
from datetime import date
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools.binary import BinaryBytes

CATALOG = "https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml"
TEMPLATE_DATE = date(2024, 11, 7)
CONVERTER_DATE = date(2025, 4, 17)
IDENTITY = "DJP BPMP 2024-11-07 / Converter 2025-04-17"
TEMPLATE_CHECKSUM = "d4973f18262cef8a0548be1e9b6e7c05fa844ae18360a15c456bc95cd27cbfb3"
CONVERTER_CHECKSUM = "2170302c6a210a98ef5edacf32c803d3b4c413a8a18a8abcc0c338e6fdd52b09"
FIELD_NAMES = (
    "TaxPeriodMonth",
    "TaxPeriodYear",
    "CounterpartOpt",
    "CounterpartPassport",
    "CounterpartTin",
    "StatusTaxExemption",
    "Position",
    "TaxCertificate",
    "TaxObjectCode",
    "Gross",
    "Rate",
    "IDPlaceOfBusinessActivity",
    "WithholdingDate",
)
# The checksum pair and order were checked against the official DJP template,
# converter table mapping, and embedded XSD for this catalog release.
VERIFIED_LAYOUTS = {
    (TEMPLATE_CHECKSUM, CONVERTER_CHECKSUM): FIELD_NAMES,
}


class BpmpTemplate(models.Model):
    _name = "l10n.id.bpmp.template"
    _description = "Reviewed DJP BPMP Template"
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
        key = (self.checksum, self.converter_checksum)
        return VERIFIED_LAYOUTS.get(key)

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
                    self.env._("Invalid BPMP template or converter file.")
                ) from error
        if not isinstance(value, bytes):
            raise ValidationError(
                self.env._("Invalid BPMP template or converter file.")
            )
        return value

    @api.model_create_multi
    def create(self, vals_list):
        registered = []
        for values in vals_list:
            if not values.get("template_file") or not values.get("converter_file"):
                raise ValidationError(self.env._("Upload both official BPMP files."))
            template = self._artifact_bytes(values["template_file"])
            converter = self._artifact_bytes(values["converter_file"])
            if not template or not converter:
                raise ValidationError(self.env._("Upload both official BPMP files."))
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
        if (self.catalog_url, self.template_date, self.converter_date) != (
            CATALOG, TEMPLATE_DATE, CONVERTER_DATE
        ):
            raise ValidationError(self.env._("Outdated BPMP template."))
        template_bytes = self.template_file.content
        converter_bytes = self.converter_file.content
        checksum_pair = (
            hashlib.sha256(template_bytes).hexdigest(),
            hashlib.sha256(converter_bytes).hexdigest(),
        )
        columns = VERIFIED_LAYOUTS.get(checksum_pair)
        if columns is None or checksum_pair != (self.checksum, self.converter_checksum):
            raise ValidationError(
                self.env._("This BPMP template and converter pair is not verified.")
            )
        if checksum_pair == (TEMPLATE_CHECKSUM, CONVERTER_CHECKSUM):
            template_xml = self._zip_entry(template_bytes, "bpmp.xml")
            root = self._parse(template_xml)
            if (
                root.tag != "MmPayrollBulk"
                or len(root) != 2
                or root[0].tag != "TIN"
                or len(root[0])
                or root[1].tag != "ListOfMmPayroll"
            ):
                raise ValidationError(
                    self.env._("Unsupported official BPMP XML structure.")
                )
            rows = root[1].findall("MmPayroll")
            if not rows or any(
                tuple(field.tag for field in row) != FIELD_NAMES for row in rows
            ):
                raise ValidationError(
                    self.env._("The BPMP template row layout is unsupported.")
                )
            workbook_map = self._parse(
                self._zip_entry(converter_bytes, "xl/xmlMaps.xml")
            )
            workbook_table = self._parse(
                self._zip_entry(converter_bytes, "xl/tables/table1.xml")
            )
            schema = workbook_map.find(
                ".//{http://www.w3.org/2001/XMLSchema}schema"
            )
            payroll_type = (
                schema.find(
                    "{http://www.w3.org/2001/XMLSchema}complexType"
                    "[@name='MmPayrollType']"
                )
                if schema is not None
                else None
            )
            sequence = (
                payroll_type.find(
                    "{http://www.w3.org/2001/XMLSchema}sequence"
                )
                if payroll_type is not None
                else None
            )
            schema_layout = tuple(
                element.get("name")
                for element in (sequence if sequence is not None else ())
                if element.tag == "{http://www.w3.org/2001/XMLSchema}element"
            )
            namespace = (
                "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
            )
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
            path_prefix = "/MmPayrollBulk/ListOfMmPayroll/MmPayroll/"
            path_layout = tuple(
                path.removeprefix(path_prefix)
                for path in converter_paths
                if path.startswith(path_prefix)
            )
            if (
                schema_layout != FIELD_NAMES
                or table_columns is None
                or int(table_columns.get("count", "0")) != len(FIELD_NAMES)
                or len(converter_paths) != len(FIELD_NAMES)
                or len(set(converter_paths)) != len(FIELD_NAMES)
                or len(path_layout) != len(FIELD_NAMES)
                or set(path_layout) != set(FIELD_NAMES)
            ):
                raise ValidationError(
                    self.env._("The BPMP converter field map is unsupported.")
                )
            self._converter_schema(converter_bytes)
            return root

        root = self._parse(template_bytes)
        sample = self._parse(converter_bytes)
        if (
            len(root) != 2
            or len(sample) != 2
            or len(root[0])
            or len(sample[0])
            or not len(root[1])
            or not len(sample[1])
        ):
            raise ValidationError(self.env._("Unsupported BPMP XML structure."))
        if (root.tag, root[0].tag, root[1].tag) != (
            sample.tag, sample[0].tag, sample[1].tag
        ):
            raise ValidationError(self.env._("The BPMP layouts do not match."))
        row = sample[1][0]
        if (
            len(sample[1]) != 1
            or len(row) != len(columns)
            or not {"Resident", "21-100-01", "N/A"} <= {field.text for field in row}
            or len({field.tag for field in row}) != len(row)
            or any(len(field) for field in row)
        ):
            raise ValidationError(self.env._("Invalid BPMP converter control row."))
        layout = (row.tag, [field.tag for field in row])
        if any((r.tag, [field.tag for field in r]) != layout for r in root[1]):
            raise ValidationError(self.env._("The BPMP row layouts do not match."))
        return root

    def _render(self, snapshots):
        self.ensure_one()
        columns = self._verified_layout()
        if not columns:
            raise UserError(self.env._(
                "Export blocked. This release has no verified official BPMP layout "
                "for the registered template and converter output."
            ))
        root = self._layout()
        root[0].text = snapshots[0].employer_npwp
        rows = root[1]
        prototype = rows[0]
        del rows[:]
        for source in snapshots:
            row = deepcopy(prototype)
            month = str(source.tax_period.month)
            year = str(source.tax_year)
            gross = str(int(source.taxable_gross))
            rate = str(source.ter_rate_percent).removesuffix(".0")
            withholding_date = source.payment_date.isoformat()
            values = {
                "month": month,
                "year": year,
                "status": "Resident",
                "recipient": source.tax_id_number,
                "passport": None,
                "ptkp": source.ptkp_code,
                "position": source.bpmp_position,
                "facility": "N/A",
                "code": "21-100-01",
                "gross": gross,
                "rate": rate,
                "nitku": source.nitku,
                "date": withholding_date,
                "TaxPeriodMonth": month,
                "TaxPeriodYear": year,
                "CounterpartOpt": "Resident",
                "CounterpartPassport": None,
                "CounterpartTin": source.tax_id_number,
                "StatusTaxExemption": source.ptkp_code,
                "Position": source.bpmp_position,
                "TaxCertificate": "N/A",
                "TaxObjectCode": "21-100-01",
                "Gross": gross,
                "Rate": rate,
                "IDPlaceOfBusinessActivity": source.nitku,
                "WithholdingDate": withholding_date,
            }
            for field, name in zip(row, columns, strict=True):
                field.text = values[name]
            rows.append(row)
        xml = etree.tostring(root, encoding="UTF-8", xml_declaration=True)
        if (self.checksum, self.converter_checksum) == (
            TEMPLATE_CHECKSUM, CONVERTER_CHECKSUM
        ):
            schema = self._converter_schema(self.converter_file.content)
            document = etree.fromstring(xml, etree.XMLParser(no_network=True))
            if not schema.validate(document):
                raise ValidationError(self.env._(
                    "Generated BPMP XML does not match the verified schema: %(error)s",
                    error=schema.error_log.last_error.message,
                ))
        return xml

    def _converter_schema(self, content):
        workbook_map = self._parse(
            self._zip_entry(content, "xl/xmlMaps.xml")
        )
        schema_node = workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        )
        if schema_node is None:
            raise ValidationError(self.env._("The BPMP converter has no XML schema."))
        try:
            return etree.XMLSchema(schema_node)
        except etree.XMLSchemaParseError as error:
            raise ValidationError(
                self.env._("Invalid BPMP converter XML schema.")
            ) from error

    def _zip_entry(self, content, name):
        try:
            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()
                if len(entries) > 64 or sum(
                    entry.file_size for entry in entries
                ) > 2_000_000:
                    raise ValidationError(
                        self.env._("BPMP artifact archive is too large.")
                    )
                entry = archive.getinfo(name)
                if entry.file_size > 500_000:
                    raise ValidationError(
                        self.env._("BPMP artifact file is too large.")
                    )
                return archive.read(entry)
        except (BadZipFile, KeyError, OSError, RuntimeError) as error:
            raise ValidationError(
                self.env._("Invalid BPMP template or converter archive.")
            ) from error

    def _parse(self, data):
        parser = etree.XMLParser(
            resolve_entities=False,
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
