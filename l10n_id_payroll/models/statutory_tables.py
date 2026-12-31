import math

from odoo import api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError

from .statutory_defaults import (
    ARTICLE_17_BRACKETS,
    DAILY_TER_BRACKETS,
    MONTHLY_TER_BRACKETS,
    PTKP_AMOUNTS,
)

_PTKP_CODES = frozenset(PTKP_AMOUNTS)
_MONTHLY_CATEGORIES = frozenset(MONTHLY_TER_BRACKETS)
_DAILY_TER_MAXIMUM = 2_500_000
_BUILTIN_TAX_YEARS = (2026, 2027)
_BUILTIN_SOURCE = (
    "PP 58/2023 Annexes A-D; PMK 101/2016; Article 17 of the Income Tax "
    "Law, as amended by UU 7/2021"
)


def _check_draft_versions(env, vals_list):
    version_ids = {
        values.get("version_id") for values in vals_list if values.get("version_id")
    }
    versions = env["l10n.id.payroll.pph21.statutory.version"].browse(version_ids)
    if any(version.state != "draft" for version in versions):
        raise UserError(
            env._(
                "Published PPh 21 statutory table versions are immutable. Create a new "
                "version."
            )
        )


class L10nIdPayrollPph21StatutoryYear(models.Model):
    _name = "l10n.id.payroll.pph21.statutory.year"
    _description = "PPh 21 Statutory Tax Year"
    _rec_name = "tax_year"
    _order = "tax_year desc, id desc"

    tax_year = fields.Integer(required=True, index=True)
    currency_id = fields.Many2one(
        "res.currency",
        required=True,
        readonly=True,
        default=lambda self: self.env.ref("base.IDR"),
    )
    active_version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version",
        string="Selected Table Version",
        ondelete="restrict",
        domain="[('year_id', '=', id), ('state', '=', 'published')]",
    )
    version_ids = fields.One2many(
        "l10n.id.payroll.pph21.statutory.version", "year_id", readonly=True
    )

    _one_record_per_year = models.UniqueIndex(
        "(tax_year)", "Only one PPh 21 statutory configuration is allowed per tax year."
    )
    _valid_tax_year = models.Constraint(
        "CHECK (tax_year >= 2000 AND tax_year <= 9999)", "Enter a valid tax year."
    )

    @api.constrains("currency_id")
    def _check_idr_currency(self):
        idr = self.env.ref("base.IDR")
        if any(year.currency_id != idr for year in self):
            raise ValidationError(
                self.env._("PPh 21 statutory values must be denominated in IDR.")
            )

    @api.constrains("active_version_id")
    def _check_active_version(self):
        for year in self:
            if year.active_version_id and (
                year.active_version_id.year_id != year
                or year.active_version_id.state != "published"
            ):
                raise ValidationError(
                    self.env._(
                        "Select a published PPh 21 statutory version for this tax year."
                    )
                )

    @api.model
    def _get_active_version(self, tax_year):
        if not isinstance(tax_year, int) or tax_year < 2000 or tax_year > 9999:
            raise UserError(self.env._("Enter a valid PPh 21 tax year."))
        year = self.search([("tax_year", "=", tax_year)], limit=1)
        version = year.active_version_id
        if not version:
            raise UserError(
                self.env._(
                    "No complete PPh 21 statutory table version is selected for tax "
                    "year %(year)s. "
                    "Ask a PPh 21 officer to configure that tax year.",
                    year=tax_year,
                )
            )
        try:
            version._validate_complete()
        except ValidationError as error:
            raise UserError(
                self.env._(
                    "The selected PPh 21 statutory table version for tax year "
                    "%(year)s is incomplete: %(reason)s",
                    year=tax_year,
                    reason=error.args[0],
                )
            ) from error
        return version


class L10nIdPayrollPph21StatutoryVersion(models.Model):
    _name = "l10n.id.payroll.pph21.statutory.version"
    _description = "PPh 21 Statutory Table Version"
    _rec_name = "code"
    _order = "year_id, code, id"

    year_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.year",
        required=True,
        ondelete="restrict",
        index=True,
    )
    tax_year = fields.Integer(
        related="year_id.tax_year", store=True, readonly=True, index=True
    )
    currency_id = fields.Many2one(related="year_id.currency_id", readonly=True)
    code = fields.Char(required=True, index=True)
    source_reference = fields.Char(required=True)
    state = fields.Selection(
        [("draft", "Draft"), ("published", "Published")], default="draft", required=True
    )
    published_by_id = fields.Many2one("res.users", readonly=True, ondelete="restrict")
    published_at = fields.Datetime(readonly=True)
    ter_line_ids = fields.One2many(
        "l10n.id.payroll.pph21.statutory.ter.line", "version_id", copy=True
    )
    ptkp_line_ids = fields.One2many(
        "l10n.id.payroll.pph21.statutory.ptkp.line", "version_id", copy=True
    )
    article17_line_ids = fields.One2many(
        "l10n.id.payroll.pph21.statutory.article17.line", "version_id", copy=True
    )

    _version_code_unique = models.UniqueIndex(
        "(year_id, code)",
        "A PPh 21 tax year cannot contain duplicate statutory version codes.",
    )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        if any(values.get("state", "draft") != "draft" for values in vals_list):
            raise UserError(
                self.env._(
                    "Create a draft PPh 21 statutory version, then publish it after "
                    "review."
                )
            )
        return vals_list

    def write(self, values):
        self.check_access("write")
        if any(version.state == "published" for version in self):
            raise UserError(
                self.env._(
                    "Published PPh 21 statutory table versions are immutable. Create a "
                    "new version."
                )
            )
        if values.get("state") not in (None, "draft"):
            raise UserError(
                self.env._(
                    "Publish a PPh 21 statutory version with the Publish action."
                )
            )
        return super().write(values)

    def unlink(self):
        self.check_access("unlink")
        if any(version.state == "published" for version in self):
            raise UserError(
                self.env._(
                    "Published PPh 21 statutory table versions cannot be deleted."
                )
            )
        return super().unlink()

    def copy(self, default=None):
        self.ensure_one()
        default = dict(default or {})
        if not default.get("code"):
            code = f"{self.code}-copy"
            suffix = 2
            while self.search_count(
                [("year_id", "=", self.year_id.id), ("code", "=", code)]
            ):
                code = f"{self.code}-copy-{suffix}"
                suffix += 1
            default["code"] = code
        default.update(
            {"state": "draft", "published_by_id": False, "published_at": False}
        )
        return super().copy(default)

    def action_publish(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "draft":
            raise UserError(
                self.env._("Only a draft PPh 21 statutory version can be published.")
            )
        self._validate_complete()
        super().write(
            {
                "state": "published",
                "published_by_id": self.env.uid,
                "published_at": fields.Datetime.now(),
            }
        )
        self.year_id.active_version_id = self
        return True

    def action_select(self):
        self.ensure_one()
        self.check_access("write")
        if self.state != "published":
            raise UserError(
                self.env._("Publish a PPh 21 statutory version before selecting it.")
            )
        self.year_id.active_version_id = self
        return True

    def _validate_complete(self):
        self.ensure_one()
        for category in sorted(_MONTHLY_CATEGORIES):
            lines = self.ter_line_ids.filtered(
                lambda line, category=category: (
                    line.period_type == "monthly" and line.category == category
                )
            )
            label = self.env._(
                "Monthly TER category %(category)s", category=category.upper()
            )
            self._validate_contiguous_ranges(lines, label)
        daily_lines = self.ter_line_ids.filtered(
            lambda line: line.period_type == "daily" and line.category == "daily"
        )
        self._validate_contiguous_ranges(
            daily_lines, self.env._("Daily TER"), open_ended=False
        )
        daily_top = daily_lines.sorted("minimum_amount")[-1].maximum_amount
        if not self.currency_id.is_zero(daily_top - _DAILY_TER_MAXIMUM):
            raise ValidationError(
                self.env._(
                    "The daily TER table must cover payments through Rp2,500,000."
                )
            )

        if set(self.ptkp_line_ids.mapped("code")) != _PTKP_CODES or len(
            self.ptkp_line_ids
        ) != len(_PTKP_CODES):
            raise ValidationError(
                self.env._(
                    "The PTKP table must contain exactly one amount for every PTKP "
                    "code."
                )
            )
        self._validate_contiguous_ranges(
            self.article17_line_ids, self.env._("Article 17 progressive brackets")
        )
        if len(self.article17_line_ids) != len(ARTICLE_17_BRACKETS):
            raise ValidationError(
                self.env._(
                    "The Article 17 table must contain all five progressive tax "
                    "brackets."
                )
            )

    def _validate_contiguous_ranges(self, lines, label, open_ended=True):
        ordered = lines.sorted("minimum_amount")
        if not ordered:
            raise ValidationError(
                self.env._(
                    "%(label)s is incomplete: no rate rows are configured.", label=label
                )
            )
        currency = self.currency_id
        if not currency.is_zero(ordered[0].minimum_amount):
            raise ValidationError(
                self.env._("%(label)s must start at zero.", label=label)
            )
        for index, line in enumerate(ordered):
            if line.maximum_amount and line.maximum_amount < line.minimum_amount:
                raise ValidationError(
                    self.env._(
                        "%(label)s contains an invalid amount range.", label=label
                    )
                )
            if open_ended and line.maximum_amount and index == len(ordered) - 1:
                raise ValidationError(
                    self.env._(
                        "%(label)s must end with an open-ended top range.", label=label
                    )
                )
            if not open_ended and not line.maximum_amount and index == len(ordered) - 1:
                raise ValidationError(
                    self.env._(
                        "%(label)s must end at its statutory maximum.", label=label
                    )
                )
            if not line.maximum_amount and index != len(ordered) - 1:
                raise ValidationError(
                    self.env._(
                        "%(label)s has an open-ended range before its final row.",
                        label=label,
                    )
                )
            if index:
                previous = ordered[index - 1]
                if not previous.maximum_amount or not currency.is_zero(
                    line.minimum_amount - previous.maximum_amount
                ):
                    raise ValidationError(
                        self.env._(
                            "%(label)s has a gap or overlap between rate rows.",
                            label=label,
                        )
                    )

    def _get_ter_rate(self, period_type, category, amount):
        self.ensure_one()
        try:
            amount = self.currency_id.round(float(amount))
        except (TypeError, ValueError):
            raise UserError(
                self.env._("Enter a numeric PPh 21 gross amount.")
            ) from None
        if not math.isfinite(amount) or amount < 0:
            raise UserError(
                self.env._(
                    "The PPh 21 gross amount must be a finite nonnegative value."
                )
            )
        rows = self.ter_line_ids.filtered(
            lambda line: (
                line.period_type == period_type
                and line.category == category
                and (
                    amount >= line.minimum_amount
                    if not line.minimum_amount
                    else amount > line.minimum_amount
                )
                and (not line.maximum_amount or amount <= line.maximum_amount)
            )
        )
        if len(rows) != 1:
            raise UserError(
                self.env._(
                    "No single PPh 21 %(period)s TER rate is configured for "
                    "category %(category)s and gross %(amount)s.",
                    period=period_type,
                    category=category,
                    amount=amount,
                )
            )
        return rows.rate_percent

    def _get_ptkp_amount(self, code):
        self.ensure_one()
        lines = self.ptkp_line_ids.filtered(lambda line: line.code == code)
        if len(lines) != 1:
            raise UserError(
                self.env._(
                    "No single PTKP amount is configured for code %(code)s.", code=code
                )
            )
        return lines.amount

    def _l10n_id_pph21_calculate_article17(self, taxable_amount):
        self.ensure_one()
        try:
            taxable_amount = self.currency_id.round(float(taxable_amount))
        except (TypeError, ValueError, OverflowError):
            raise UserError(
                self.env._("Enter a numeric PPh 21 Article 17 taxable amount.")
            ) from None
        if not math.isfinite(taxable_amount) or taxable_amount < 0:
            raise UserError(
                self.env._(
                    "The PPh 21 Article 17 taxable amount must be a finite nonnegative "
                    "value."
                )
            )

        self._validate_complete()
        taxable_base = math.floor(taxable_amount / 1_000) * 1_000
        tax_due = 0
        for line in self.article17_line_ids.sorted("minimum_amount"):
            taxable_through = (
                min(taxable_base, line.maximum_amount)
                if line.maximum_amount
                else taxable_base
            )
            if taxable_through > line.minimum_amount:
                tax_due += (
                    (taxable_through - line.minimum_amount) * line.rate_percent / 100
                )
        return {
            "taxable_base": taxable_base,
            "tax_due": self.currency_id.round(tax_due),
        }

    @api.model
    def _load_builtin_versions(self):
        """Install separately versioned statutory tables from PP 58/2023."""
        if not self.env.su:
            raise AccessError(
                self.env._(
                    "Only module installation can load built-in PPh 21 statutory "
                    "tables."
                )
            )
        Year = self.env["l10n.id.payroll.pph21.statutory.year"]
        TerLine = self.env["l10n.id.payroll.pph21.statutory.ter.line"]
        PtkpLine = self.env["l10n.id.payroll.pph21.statutory.ptkp.line"]
        Article17Line = self.env["l10n.id.payroll.pph21.statutory.article17.line"]
        for tax_year in _BUILTIN_TAX_YEARS:
            year = Year.search([("tax_year", "=", tax_year)], limit=1)
            if not year:
                year = Year.create({"tax_year": tax_year})
            code = f"pp58-2023-{tax_year}-v1"
            version = self.search(
                [("year_id", "=", year.id), ("code", "=", code)], limit=1
            )
            if version and version.state == "published":
                continue
            if version:
                version.unlink()
            version = self.create(
                {"year_id": year.id, "code": code, "source_reference": _BUILTIN_SOURCE}
            )

            ter_values = []
            for category, brackets in MONTHLY_TER_BRACKETS.items():
                minimum_amount = 0
                for sequence, (maximum_amount, rate_percent) in enumerate(
                    brackets, start=1
                ):
                    ter_values.append(
                        {
                            "version_id": version.id,
                            "period_type": "monthly",
                            "category": category,
                            "minimum_amount": minimum_amount,
                            "maximum_amount": maximum_amount,
                            "rate_percent": rate_percent,
                            "sequence": sequence,
                        }
                    )
                    if maximum_amount is not None:
                        minimum_amount = maximum_amount
            minimum_amount = 0
            for sequence, (maximum_amount, rate_percent) in enumerate(
                DAILY_TER_BRACKETS, start=1
            ):
                ter_values.append(
                    {
                        "version_id": version.id,
                        "period_type": "daily",
                        "category": "daily",
                        "minimum_amount": minimum_amount,
                        "maximum_amount": maximum_amount,
                        "rate_percent": rate_percent,
                        "sequence": sequence,
                    }
                )
                minimum_amount = maximum_amount
            TerLine.create(ter_values)
            PtkpLine.create(
                [
                    {"version_id": version.id, "code": code, "amount": amount}
                    for code, amount in PTKP_AMOUNTS.items()
                ]
            )
            article17_values = []
            minimum_amount = 0
            for sequence, (maximum_amount, rate_percent) in enumerate(
                ARTICLE_17_BRACKETS, start=1
            ):
                article17_values.append(
                    {
                        "version_id": version.id,
                        "minimum_amount": minimum_amount,
                        "maximum_amount": maximum_amount,
                        "rate_percent": rate_percent,
                        "sequence": sequence,
                    }
                )
                if maximum_amount is not None:
                    minimum_amount = maximum_amount
            Article17Line.create(article17_values)
            version.action_publish()
        return True


class L10nIdPayrollPph21StatutoryTerLine(models.Model):
    _name = "l10n.id.payroll.pph21.statutory.ter.line"
    _description = "PPh 21 Effective Tax Rate"
    _order = "period_type, category, minimum_amount, id"

    version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version",
        required=True,
        ondelete="restrict",
        index=True,
    )
    period_type = fields.Selection(
        [("monthly", "Monthly"), ("daily", "Daily")], required=True, index=True
    )
    category = fields.Selection(
        [
            ("a", "Monthly A"),
            ("b", "Monthly B"),
            ("c", "Monthly C"),
            ("daily", "Daily"),
        ],
        required=True,
    )
    minimum_amount = fields.Monetary(
        string="Above (lower bound)",
        required=True,
        currency_field="currency_id",
        help="The first range starts at zero; later ranges exclude this lower bound.",
    )
    maximum_amount = fields.Monetary(
        string="Through (inclusive)",
        currency_field="currency_id",
        help="Leave empty for the final open-ended range.",
    )
    currency_id = fields.Many2one(
        related="version_id.year_id.currency_id", readonly=True
    )
    rate_percent = fields.Float(string="Rate (%)", required=True, digits=(16, 4))
    sequence = fields.Integer(required=True)

    _one_ter_sequence = models.UniqueIndex(
        "(version_id, period_type, category, sequence)",
        "A PPh 21 TER table cannot contain duplicate row sequences.",
    )
    _one_ter_row_per_start = models.UniqueIndex(
        "(version_id, period_type, category, minimum_amount)",
        "A PPh 21 TER table cannot contain duplicate lower bounds.",
    )
    _valid_ter_row = models.Constraint(
        "CHECK (sequence > 0 AND ((period_type = 'monthly' AND category IN ('a', 'b', "
        "'c')) "
        "OR (period_type = 'daily' AND category = 'daily')) AND minimum_amount >= 0 "
        "AND minimum_amount < 'Infinity' AND rate_percent >= 0 AND rate_percent <= 100 "
        "AND rate_percent < 'Infinity' "
        "AND (maximum_amount IS NULL OR maximum_amount = 0 "
        "OR (maximum_amount >= minimum_amount AND maximum_amount < 'Infinity')))",
        "PPh 21 TER ranges and rates must be nonnegative and ordered.",
    )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        _check_draft_versions(self.env, vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        _check_draft_versions(self.env, [{"version_id": values.get("version_id")}])
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        return super().write(values)

    def unlink(self):
        self.check_access("unlink")
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        return super().unlink()


class L10nIdPayrollPph21StatutoryPtkpLine(models.Model):
    _name = "l10n.id.payroll.pph21.statutory.ptkp.line"
    _description = "PPh 21 PTKP Amount"
    _order = "code, id"

    version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version",
        required=True,
        ondelete="restrict",
        index=True,
    )
    code = fields.Selection(
        [
            ("tk_0", "TK/0"),
            ("tk_1", "TK/1"),
            ("tk_2", "TK/2"),
            ("tk_3", "TK/3"),
            ("k_0", "K/0"),
            ("k_1", "K/1"),
            ("k_2", "K/2"),
            ("k_3", "K/3"),
        ],
        required=True,
    )
    amount = fields.Monetary(required=True, currency_field="currency_id")
    currency_id = fields.Many2one(
        related="version_id.year_id.currency_id", readonly=True
    )

    _one_ptkp_amount_per_code = models.UniqueIndex(
        "(version_id, code)",
        "A PPh 21 table version can contain one amount per PTKP code.",
    )
    _positive_ptkp_amount = models.Constraint(
        "CHECK (amount > 0 AND amount < 'Infinity')",
        "The PTKP amount must be positive.",
    )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        _check_draft_versions(self.env, vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        if values.get("version_id"):
            _check_draft_versions(self.env, [values])
        return super().write(values)

    def unlink(self):
        self.check_access("unlink")
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        return super().unlink()


class L10nIdPayrollPph21StatutoryArticle17Line(models.Model):
    _name = "l10n.id.payroll.pph21.statutory.article17.line"
    _description = "PPh 21 Article 17 Progressive Tax Bracket"
    _order = "sequence, id"

    version_id = fields.Many2one(
        "l10n.id.payroll.pph21.statutory.version",
        required=True,
        ondelete="restrict",
        index=True,
    )
    minimum_amount = fields.Monetary(
        string="Above (lower bound)",
        required=True,
        currency_field="currency_id",
        help="The first bracket starts at zero; later brackets exclude this lower "
        "bound.",
    )
    maximum_amount = fields.Monetary(
        string="Through (inclusive)",
        currency_field="currency_id",
        help="Leave empty for the final open-ended bracket.",
    )
    currency_id = fields.Many2one(
        related="version_id.year_id.currency_id", readonly=True
    )
    rate_percent = fields.Float(string="Rate (%)", required=True, digits=(16, 4))
    sequence = fields.Integer(required=True)

    _one_article17_row_per_start = models.UniqueIndex(
        "(version_id, minimum_amount)",
        "An Article 17 table cannot contain duplicate bracket lower bounds.",
    )
    _one_article17_row_per_sequence = models.UniqueIndex(
        "(version_id, sequence)",
        "An Article 17 table cannot contain duplicate bracket sequences.",
    )
    _valid_article17_row = models.Constraint(
        "CHECK (sequence > 0 AND minimum_amount >= 0 AND minimum_amount < 'Infinity' "
        "AND rate_percent >= 0 AND rate_percent <= 100 AND rate_percent < 'Infinity' "
        "AND (maximum_amount IS NULL OR maximum_amount = 0 "
        "OR (maximum_amount >= minimum_amount AND maximum_amount < 'Infinity')))",
        "Article 17 tax brackets and rates must be nonnegative and ordered.",
    )

    def _prepare_create_values(self, vals_list):
        vals_list = super()._prepare_create_values(vals_list)
        _check_draft_versions(self.env, vals_list)
        return vals_list

    def write(self, values):
        self.check_access("write")
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        if values.get("version_id"):
            _check_draft_versions(self.env, [values])
        return super().write(values)

    def unlink(self):
        self.check_access("unlink")
        _check_draft_versions(
            self.env, [{"version_id": line.version_id.id} for line in self]
        )
        return super().unlink()
