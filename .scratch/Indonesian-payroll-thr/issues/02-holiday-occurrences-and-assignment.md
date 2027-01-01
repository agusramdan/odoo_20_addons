# 02: Holiday occurrences and worker assignment

**What to build:** HR can assign a worker to the correct religious holiday occurrence, including repeated occurrences and documented alternate dates, while access to the assignment remains limited to the paying company and authorized roles.

**Blocked by:**
- 01: First THR payslip for one holiday occurrence

**Status:** resolved

- [x] The same named religious holiday can have multiple dated occurrences in a year, each with a separate assignment and entitlement.
- [x] A worker's holiday assignment is reviewed per occurrence; an alternate date requires documented employer-worker agreement and reviewer evidence.
- [x] An absent or unreviewed assignment blocks payslip confirmation with an actionable message.
- [x] The addon does not require a permanent religion field on the employee, and only authorized THR HR/payroll roles can read or change event assignments.
- [x] Event and assignment records remain company-scoped, including when users have access to multiple Odoo companies.
- [x] Public workflow tests cover repeated occurrences, alternate-date evidence, missing review, role access, and cross-company access.

## Answer

Implemented company-scoped holiday occurrence and worker assignment models. Separate dated records allow the same named holiday to occur more than once in a year. Each assignment records reviewer evidence, and an alternate date requires documented employer-worker agreement. Event revisions mark linked assignments for review again. Missing or stale assignments block payslip confirmation, and confirmed payslips keep event and assignment values in the frozen calculation snapshot. No permanent religion field was added to employees.

Public workflow coverage includes repeated holiday occurrences with separate payslips, duplicate occurrence rejection, alternate-date agreement and reviewer evidence, missing or unreviewed assignments, event revision and re-review, snapshot freezing, role restrictions, and single- versus multi-company access. The T01 context-default and duplicate-payslip regression coverage remains present after merge.

The T02 follow-up adds duplicate worker-assignment prechecks on create and reassignment, so a worker cannot be assigned twice to the same holiday occurrence. Workflow tests cover a duplicate create and an attempted reassignment to an occupied occurrence, and verify the rejected reassignment leaves the original event intact. The corrected tests also pair each payslip with an assignment for that same event and compare snapshot reviewer IDs against the persisted event and assignment reviewers.

Static checks reported on the T02 implementation branch passed. Before the follow-up, the integrated branch passed `git diff --check`, Python AST parsing, and XML parsing. After the follow-up, `git diff --check HEAD^ HEAD` passed. The host has no `python3` or Ruff, so AST parsing and Ruff linting were not rerun for the follow-up; it contains no XML changes. The earlier ACL CSV check could not read the file from the temporary Docker copy. The full Odoo runtime integration test rerun remains pending; tests were not run during this merge.

## Comments

- 2026-12-28: Fresh Odoo 20/PostgreSQL 16 integration run passed all 52
  `l10n_id_payroll_thr` tests with 0 failures and 0 errors, including duplicate
  assignment and event-specific payslip workflows.
