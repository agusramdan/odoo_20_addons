# 16: Cross-company THR report

**What to build:** An assigned THR statutory user can review THR across verified companies only when the employer-work relationship and continuous service evidence support that grouping.

**Blocked by:** 13: Verified statutory employer mappings and access.

**Status:** resolved

- [x] Aggregation follows reviewed employer relationship and continuous-service evidence; matching tax IDs or corporate-group membership alone do not establish continuity.
- [x] Each row retains source company and branch, employee, holiday occurrence, payslip, and finalized THR result.
- [x] Holiday occurrences and payslips remain individually traceable; the report is read-only and does not transfer or recalculate payments.
- [x] Incomplete or inaccessible source scope is labeled partial and cross-company detail is restricted to assigned statutory roles.

## Answer

The cross-company THR report is implemented in `l10n_id_payroll` alongside THR. A report is limited to one verified THR employer scope and its verified company mappings. Rows come from finalized immutable THR snapshots and retain the source company, branch, employee, holiday occurrence, payslip, snapshot, result amount, service dates, and any snapshotted continued-service transfer evidence. The report does not use NPWP values or corporate hierarchy to infer employer identity or continuity. Refund payslips remain separate rows and are not netted into the finalized THR result total. Older audit notes may refer to `l10n_id_payroll_thr_group_report` as a pre-consolidation addon.

The report labels a scope partial when a mapped company is unavailable, unverified, lacks a branch reference or finalized result, has an unfinished THR payslip, or has a snapshot that does not match its source payslip. A continued-service result without complete reviewed transfer evidence is excluded and marked partial. Odoo `ir.access` domains limit report records to the assigned statutory user who generated them while their assignment remains active; line access is read-only and does not grant ordinary payroll access.

Test evidence: the selected public ORM/Form test failed before implementation with `KeyError: 'l10n.id.thr.group.report'`. After implementation, the full addon integration test selection ran on Odoo 20 with PostgreSQL 16 and completed with `0 failed, 0 errors`; the cross-company report and partial-scope/access tests passed. The standard Testcontainers launcher could not bind the new worktree path on the Docker host, so the tests ran through the disposable native Docker fallback on an internal network. Its PostgreSQL and Odoo containers and network were removed by the cleanup trap.
