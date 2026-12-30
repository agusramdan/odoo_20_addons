import hashlib
from datetime import date
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

CATALOG = "https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml"
TEMPLATE_DATE = date(2024, 11, 7)
CONVERTER_DATE = date(2024, 11, 7)
IDENTITY = "DJP BPA1 2024-11-07 / Converter 2024-11-07"
TEMPLATE_CHECKSUM = "8b76a89fa89c1c1d8ded0d37da2d2f0fe8ff937370cf9055bd352a0e9f61d4db"
CONVERTER_CHECKSUM = "db04e44a78b0f0411b647e2f927665c2e606bc19318e5027268119ce51ff4284"
FIELD_NAMES = (
    "WorkForSecondEmployer",
    "TaxPeriodMonthStart",
    "TaxPeriodMonthEnd",
    "TaxPeriodYear",
    "CounterpartOpt",
    "CounterpartPassport",
    "CounterpartTin",
    "TaxExemptOpt",
    "StatusOfWithholding",
    "CounterpartPosition",
    "TaxObjectCode",
    "NumberOfMonths",
    "SalaryPensionJhtTht",
    "GrossUpOpt",
    "IncomeTaxBenefit",
    "OtherBenefit",
    "Honorarium",
    "InsurancePaidByEmployer",
    "Natura",
    "TantiemBonusThr",
    "PensionContributionJhtThtFee",
    "Zakat",
    "PrevWhTaxSlip",
    "TaxCertificate",
    "Article21IncomeTax",
    "IDPlaceOfBusinessActivity",
    "WithholdingDate",
)
AMOUNT_FIELDS = (
    "SalaryPensionJhtTht",
    "IncomeTaxBenefit",
    "OtherBenefit",
    "Honorarium",
    "InsurancePaidByEmployer",
    "Natura",
    "TantiemBonusThr",
    "PensionContributionJhtThtFee",
    "Zakat",
    "Article21IncomeTax",
)
VERIFIED_LAYOUTS = {
    (TEMPLATE_CHECKSUM, CONVERTER_CHECKSUM): FIELD_NAMES,
}


class Bpa1Template(models.Model):
    _name = "l10n.id.bpa1.template"
    _description = "Reviewed DJP BPA1 Template"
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

    def _render(self, payer_tin, row_values):
        self.ensure_one()
        columns = self._verified_layout()
        if not columns:
            raise ValidationError(
                self.env._("A reviewed current BPA1 template pair is required.")
            )
        root = self._layout()
        tin, list_of_a1 = root
        tin.text = payer_tin
        rows = list_of_a1.findall("A1")
        row = rows[0]
        for extra in rows[1:]:
            list_of_a1.remove(extra)
        unknown = set(row_values) - set(columns)
        if unknown:
            raise ValidationError(
                self.env._("BPA1 row values contain unsupported fields.")
            )
        for field in row:
            value = row_values.get(field.tag)
            if value is None:
                value = "0" if field.tag in AMOUNT_FIELDS else ""
            field.text = str(value)
            if value:
                field.attrib.pop("{http://www.w3.org/2001/XMLSchema-instance}nil", None)

        xml = etree.tostring(
            root, encoding="UTF-8", xml_declaration=True, pretty_print=True
        )
        converter_schema = self._parse(
            self._zip_entry(self.converter_file.content, "xl/xmlMaps.xml")
        ).find(".//{http://www.w3.org/2001/XMLSchema}schema")
        schema = etree.XMLSchema(converter_schema)
        document = etree.fromstring(xml, etree.XMLParser(no_network=True))
        if not schema.validate(document):
            raise ValidationError(
                self.env._(
                    "Generated BPA1 XML does not match the verified schema: %(error)s",
                    error=schema.error_log.last_error.message,
                )
            )
        return xml

    @api.model_create_multi
    def create(self, vals_list):
        registered = []
        for values in vals_list:
            template = values.get("template_file")
            converter = values.get("converter_file")
            if not template or not converter:
                raise ValidationError(self.env._("Upload both official BPA1 files."))
            template = template.content if hasattr(template, "content") else template
            converter = (
                converter.content if hasattr(converter, "content") else converter
            )
            registered.append({
                **values,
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
        raise UserError(self.env._("Register a new BPA1 template for any changes."))

    def action_review(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(self.env._("This BPA1 template was already reviewed."))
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
            raise ValidationError(self.env._("Outdated BPA1 template."))
        template_bytes = self.template_file.content
        converter_bytes = self.converter_file.content
        checksum_pair = (
            hashlib.sha256(template_bytes).hexdigest(),
            hashlib.sha256(converter_bytes).hexdigest(),
        )
        columns = VERIFIED_LAYOUTS.get(checksum_pair)
        if columns is None or checksum_pair != (self.checksum, self.converter_checksum):
            raise ValidationError(
                self.env._(
                    "This BPA1 template and converter pair is not "
                    "verified for this release."
                )
            )
        template_xml = self._zip_entry(template_bytes, "bpa1.xml")
        converter_xml = self._zip_entry(converter_bytes, "xl/xmlMaps.xml")
        converter_table_xml = self._zip_entry(
            converter_bytes, "xl/tables/table1.xml"
        )
        root = self._parse(template_xml)
        workbook_map = self._parse(converter_xml)
        workbook_table = self._parse(converter_table_xml)
        if root.tag != "A1Bulk" or len(root) != 2:
            raise ValidationError(self.env._("Unsupported BPA1 XML structure."))
        tin, list_of_a1 = root
        rows = list_of_a1.findall("A1")
        if tin.tag != "TIN" or len(tin) or list_of_a1.tag != "ListOfA1" or not rows:
            raise ValidationError(self.env._("Unsupported BPA1 XML structure."))
        xml_layouts = [tuple(child.tag for child in row) for row in rows]
        if any(layout != columns for layout in xml_layouts):
            raise ValidationError(self.env._("The BPA1 XML row layout is unsupported."))
        namespace = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
        table_columns = workbook_table.find(f"{namespace}tableColumns")
        converter_columns = (
            table_columns.findall(f"{namespace}tableColumn/{namespace}xmlColumnPr")
            if table_columns is not None
            else []
        )
        converter_paths = [column.get("xpath", "") for column in converter_columns]
        converter_schema = workbook_map.find(
            ".//{http://www.w3.org/2001/XMLSchema}schema"
        )
        a1_type = (
            converter_schema.find(
                "{http://www.w3.org/2001/XMLSchema}complexType[@name='A1Type']"
            )
            if converter_schema is not None
            else None
        )
        a1_sequence = (
            a1_type.find("{http://www.w3.org/2001/XMLSchema}sequence")
            if a1_type is not None
            else None
        )
        schema_layout = tuple(
            field.get("name")
            for field in (a1_sequence if a1_sequence is not None else ())
            if field.tag == "{http://www.w3.org/2001/XMLSchema}element"
        )
        if (
            table_columns is None
            or int(table_columns.get("count", "0")) != len(columns)
            or len(converter_paths) != len(columns)
            or len(set(converter_paths)) != len(columns)
            or {
                path.removeprefix("/A1Bulk/ListOfA1/A1/")
                for path in converter_paths
                if path.startswith("/A1Bulk/ListOfA1/A1/")
            }
            != set(columns)
            or schema_layout != columns
        ):
            raise ValidationError(
                self.env._("The BPA1 converter field map is unsupported.")
            )
        return root

    def _zip_entry(self, content, name):
        try:
            with ZipFile(BytesIO(content)) as archive:
                entries = archive.infolist()
                if len(entries) > 64 or sum(
                    entry.file_size for entry in entries
                ) > 2_000_000:
                    raise ValidationError(
                        self.env._("BPA1 artifact archive is too large.")
                    )
                entry = archive.getinfo(name)
                if entry.file_size > 500_000:
                    raise ValidationError(
                        self.env._("BPA1 artifact file is too large.")
                    )
                return archive.read(entry)
        except (BadZipFile, KeyError, OSError, RuntimeError) as error:
            raise ValidationError(
                self.env._("Invalid BPA1 template or converter archive.")
            ) from error

    def _parse(self, content):
        parser = etree.XMLParser(
            resolve_entities=False,
            no_network=True,
            remove_comments=True,
            remove_pis=True,
        )
        try:
            return etree.fromstring(content, parser)
        except etree.XMLSyntaxError as error:
            raise ValidationError(self.env._("Invalid BPA1 XML.")) from error
