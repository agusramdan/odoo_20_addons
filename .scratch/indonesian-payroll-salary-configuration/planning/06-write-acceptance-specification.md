# 06. Write acceptance specification

Status: resolved
Type: task
Blocked by: None

## Goal

Turn the agreed company-editable monthly salary template scope into a detailed
specification with observable payroll examples and explicit module boundaries.

## Include

- Basic wage and the existing fixed monthly allowance entitlements.
- The agreed employee-deduction inputs and net-pay semantics.
- Supported proration choices, their inputs, edge cases, and rounding.
- Company-scoped structure setup, customization, access, and upgrade behavior.
- The two-addon responsibility split and accepted migration path.
- Explicit boundaries for statutory add-ons and optional accounting.

## Acceptance

The spec has concrete monthly payslip scenarios for each included component
and proration path, and identifies a clear blocking outcome for incomplete or
ambiguous configuration.

## Answer

- Published the complete `spec.md` with the `ready-for-agent` triage status.
- The user approved a single public Payroll Form/ORM integration seam.
- Exact proration methods and deduction source types remain company-configured
  and are not fixed by this spec.
- Existing addon migration remains a separate release gate in issues 09 and 10.
