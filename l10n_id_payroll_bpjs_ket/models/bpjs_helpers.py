from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from odoo import fields
from odoo.exceptions import ValidationError


def _bpjs_ket_decimal(value):
    return Decimal(str(value or 0))


def _bpjs_ket_round_rupiah(amount):
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _validate_non_overlapping_periods(
    model, candidates, excluded_ids=(), company_scoped=False
):
    normalized = []
    for candidate in candidates:
        date_start = fields.Date.to_date(candidate["date_start"])
        date_end = fields.Date.to_date(candidate.get("date_end")) or date.max
        if date_end < date_start:
            raise ValidationError(
                model.env._(
                    "The effective end date cannot be earlier than the start date."
                )
            )
        company_id = candidate.get("company_id") if company_scoped else None
        domain = fields.Domain("date_start", "<=", date_end) & (
            fields.Domain("date_end", "=", False)
            | fields.Domain("date_end", ">=", date_start)
        )
        if company_scoped:
            domain &= fields.Domain("company_id", "=", company_id)
        if excluded_ids:
            domain &= fields.Domain("id", "not in", tuple(excluded_ids))
        if model.search(domain, limit=1):
            raise ValidationError(
                model.env._(
                    "Effective periods cannot overlap for the same BPJS "
                    "Ketenagakerjaan setup."
                )
            )
        for other_company_id, other_start, other_end in normalized:
            if company_scoped and other_company_id != company_id:
                continue
            if date_start <= other_end and other_start <= date_end:
                raise ValidationError(
                    model.env._(
                        "Effective periods cannot overlap for the same BPJS "
                        "Ketenagakerjaan setup."
                    )
                )
        normalized.append((company_id, date_start, date_end))
