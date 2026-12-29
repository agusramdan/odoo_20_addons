import hashlib
from copy import deepcopy
from datetime import date

from lxml import etree

from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError

CATALOG = "https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml"
TEMPLATE_DATE = date(2024, 11, 7)
CONVERTER_DATE = date(2025, 4, 17)
# Add a checksum pair and its ordered field mapping only after verifying both
# the official template and a reference export from the current DJP converter.
VERIFIED_LAYOUTS = {}
IDENTITY = "DJP BPMP 2024-11-07 / Converter 2025-04-17"


class BpmpTemplate(models.Model):
    _name = "l10n.id.bpmp.template"
    _description = "Reviewed DJP BPMP Template"
    _rec_name = "checksum"
    _order = "id desc"

    template_file = fields.Binary(required=True, attachment=False)
    checksum = fields.Char(string="Reviewed SHA-256", required=True)
    converter_file = fields.Binary(required=True, attachment=False)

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
        if self.state != "reviewed":
            return None
        key = (
            hashlib.sha256(self.template_file.content).hexdigest(),
            hashlib.sha256(self.converter_file.content).hexdigest(),
        )
        return VERIFIED_LAYOUTS.get(key)

    @api.model_create_multi
    def create(self, vals_list):
        return super().create([
            dict(vals, state="draft", catalog_url=CATALOG, template_date=TEMPLATE_DATE,
                 converter_date=CONVERTER_DATE, reviewed_by_id=False, reviewed_at=False)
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
        if (self.catalog_url, self.template_date, self.converter_date) != (
            CATALOG, TEMPLATE_DATE, CONVERTER_DATE
        ):
            raise ValidationError(self.env._("Outdated BPMP template."))
        template = self.template_file.content
        if hashlib.sha256(template).hexdigest() != self.checksum:
            raise ValidationError(self.env._("BPMP template checksum mismatch."))
        root = self._parse(template)
        sample = self._parse(self.converter_file.content)
        if (root.tag, root[0].tag, root[1].tag) != (
            sample.tag, sample[0].tag, sample[1].tag
        ):
            raise ValidationError(self.env._("The BPMP layouts do not match."))
        row = sample[1][0]
        if (
            len(sample[1]) != 1
            or not {"Resident", "21-100-01", "N/A"} <= {f.text for f in row}
            or len({f.tag for f in row}) != len(row)
            or any(len(f) for f in row)
        ):
            raise ValidationError(self.env._("Invalid BPMP converter control row."))
        layout = (row.tag, [field.tag for field in row])
        if any((r.tag, [f.tag for f in r]) != layout for r in root[1]):
            raise ValidationError(self.env._("The BPMP row layouts do not match."))
        return root

    def _parse(self, data):
        parser = etree.XMLParser(resolve_entities=False, no_network=True,
                                 remove_comments=True, remove_pis=True)
        try:
            root = etree.fromstring(data, parser)
        except etree.XMLSyntaxError as error:
            raise ValidationError(self.env._("Invalid BPMP XML.")) from error
        if (root.getroottree().docinfo.doctype or len(root) != 2 or len(root[0])
                or not len(root[1])):
            raise ValidationError(self.env._("Unsupported BPMP XML structure."))
        return root

    def _render(self, snapshots):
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
        return etree.tostring(root, encoding="UTF-8", xml_declaration=True)
