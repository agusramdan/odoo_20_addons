from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from dateutil.relativedelta import relativedelta

from odoo import fields
from odoo.exceptions import UserError, ValidationError


@dataclass(frozen=True)
class BpjsContributionValues:
    participation_applicable: bool
    wage_version: object
    floor_version: object
    parameter: object
    floor_policy: object
    minimum_wage: object
    eligible_wage: Decimal
    floor_amount: Decimal
    wage_ceiling: Decimal
    contribution_base: Decimal
    employee_rate: Decimal
    employer_rate: Decimal
    additional_family_rate: Decimal
    employee_amount: int
    employer_amount: int
    month_review: object
    parameter_review: object


def _bpjs_decimal(value):
    return Decimal(str(value or 0))


def _bpjs_round_rupiah(amount):
    return int(amount.quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _bpjs_month_period(env, contribution_month):
    if not contribution_month or contribution_month.day != 1:
        raise UserError(
            env._(
                "Choose the first day of a calendar month for the BPJS contribution "
                "review."
            )
        )
    month_start = contribution_month
    month_end = month_start + relativedelta(months=1, days=-1)
    return month_start, month_end


def _bpjs_month_coverage_domain(employee, company, month_start):
    month_end = month_start + relativedelta(months=1, days=-1)
    return (
        fields.Domain("employee_id", "=", employee.id)
        & fields.Domain("company_id", "=", company.id)
        & fields.Domain("date_start", "<=", month_start)
        & (
            fields.Domain("date_end", "=", False)
            | fields.Domain("date_end", ">=", month_end)
        )
    )


def _bpjs_validate_idr_currency(env, values, message):
    if "currency_id" in values and values["currency_id"] != env.ref("base.IDR").id:
        raise ValidationError(env._(message))


def _bpjs_protected_version(version):
    if not version:
        return version
    readable_version = version.sudo(False)
    readable_version.check_access("read")
    if readable_version.employee_id:
        readable_version.employee_id.check_access("read")
    return version.sudo()


def _bpjs_monthly_basic_wage(protected_version):
    if not protected_version:
        return None
    if protected_version.l10n_id_bpjs_kes_wage_frequency == "monthly":
        return _bpjs_decimal(protected_version.wage)
    if not protected_version.l10n_id_bpjs_kes_monthly_wage_confirmed:
        return None
    return _bpjs_decimal(protected_version.l10n_id_bpjs_kes_monthly_basic_wage)


def _bpjs_reviewed_monthly_basic_wage(version):
    return _bpjs_monthly_basic_wage(_bpjs_protected_version(version))


def _bpjs_allowance_monthly_amount(allowance):
    protected_version = _bpjs_protected_version(allowance.version_id)
    if allowance.amount_type != "percentage":
        return _bpjs_decimal(allowance.amount)
    basic_wage = _bpjs_monthly_basic_wage(protected_version)
    if basic_wage is None:
        return Decimal(0)
    return basic_wage * _bpjs_decimal(allowance.percentage) / Decimal(100)


def _bpjs_versions(employee, company, month_start, month_end):
    versions = employee._get_versions_with_contract_overlap_with_period(
        month_start, month_end
    )
    return versions.filtered(lambda version: version.company_id == company)


def _bpjs_eligible_wage(version):
    basic_wage = _bpjs_reviewed_monthly_basic_wage(version)
    if not version.l10n_id_bpjs_kes_wage_reviewed:
        raise UserError(
            version.env._(
                "Review the BPJS monthly basic wage and fixed allowances for every "
                "contract version in this contribution month."
            )
        )
    if basic_wage is None:
        raise UserError(
            version.env._("Confirm a monthly basic wage for hourly or daily workers.")
        )
    # Payroll users can read the computed total but cannot read private allowance rows.
    protected_version = version.sudo()
    fixed_allowances = _bpjs_decimal(protected_version.l10n_id_fixed_allowance_total)
    return basic_wage + fixed_allowances
