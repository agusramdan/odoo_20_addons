# Indonesian religious holiday allowance (THR Keagamaan)

Status: ready-for-agent

Addon: `l10n_id_payroll_thr`

Implementation plan: [THR implementation plan](./plan.md)

## Problem Statement

Indonesian employers need to calculate and pay statutory THR Keagamaan for workers whose religious holiday, employment history, and wage basis can differ. A normal payroll payslip does not carry a holiday occurrence, a worker's event-specific holiday assignment, a reviewed THR wage basis, the statutory service calculation, or the actual date on which the full allowance was paid.

Companies also need to preserve the reason and source values for a finalized THR amount. A later wage, holiday date, policy, or employee assignment change must not rewrite a confirmed payslip. THR should remain usable without PPh 21, BPJS, or payroll accounting addons.

## Solution

Create `l10n_id_payroll_thr` as an independently installable addon on `l10n_id_payroll`. It calculates mandatory THR Keagamaan for eligible PKWTT and PKWT workers, including part-time hourly workers, at private, BUMN, and BUMD employers. The addon creates one separate THR payslip per worker and holiday occurrence, snapshots the reviewed basis and calculation on confirmation, and provides an event reconciliation view.

An optional `l10n_id_payroll_pph21_thr` bridge connects THR results to PPh 21 when both addons are installed. The base THR addon has no PPh, BPJS, or accounting dependency. The bridge follows the PPh method for the worker's pay cadence; it must not silently apply monthly TER to non-monthly non-permanent workers.

## User Stories

1. As a payroll administrator, I want THR to install with the Indonesian payroll foundation alone, so that companies can choose payroll addons independently.
2. As a payroll manager, I want to create a dated holiday occurrence for my company and year, so that the amount and deadline use the applicable holiday.
3. As an HR user, I want two occurrences of the same named holiday to be recorded separately, so that each occurrence has its own entitlement and payment state.
4. As an HR user, I want a worker's assignment to a holiday occurrence recorded and reviewed, so that payroll does not infer a permanent religion attribute.
5. As an HR user, I want an alternate holiday date to require documented employer-worker agreement, so that the exception has a traceable basis.
6. As a payroll user, I want missing or unreviewed event assignments to block calculation, so that a worker is not silently assigned to the wrong holiday.
7. As a payroll user, I want PKWTT workers to qualify based on continuous service and event date, so that their statutory entitlement is calculated for the right occurrence.
8. As a payroll user, I want PKWT workers to qualify based on their contract dates and continuous service, so that the entitlement reflects the fixed-term relationship.
9. As a payroll user, I want service of less than one completed month to be ineligible and service of one to fewer than 12 completed months to be prorated, so that partial service follows the agreed month-count rule.
10. As a payroll user, I want 12 or more completed service months to produce one month of the applicable wage basis, so that the full statutory amount is calculated.
11. As an HR user, I want the PKWTT termination-within-30-days rule applied without extending it to a PKWT contract ending before the holiday, so that separation cases follow their different eligibility rules.
12. As a payroll user, I want to enter HR-reviewed prior service and prior THR payment evidence after a continued-service transfer, so that the receiving company can honor the entitlement without accessing another company's payroll records.
13. As a payroll manager, I want prior-payment evidence to prevent a duplicate active entitlement for the same worker and holiday occurrence, so that one event is not paid twice.
14. As an HR user, I want to review monthly wage components as wages without allowances or basic wages plus fixed allowances, so that the statutory wage basis matches the employment terms.
15. As a payroll user, I want daily-paid workers' wage basis to use the appropriate average over the last 12 months or shorter service period, so that changing daily wages are reflected.
16. As a payroll user, I want unit-result wages averaged over the supported 12-month confirmed history, with shorter histories blocked until an approved method exists, so that variable output pay has a legally reviewed monthly basis.
17. As an HR user, I want to enter reviewed historical wage values with their period and evidence when source payslips are missing, so that calculation can continue without inventing history.
18. As an HR user, I want a part-time hourly worker's reviewed hourly rate converted to monthly equivalent using 126, so that the wage basis follows the accepted PP 36/2021 formula.
19. As a payroll user, I want an effective-dated, reviewed employer policy to raise the amount above the statutory minimum, so that a more generous agreement or established practice is honored.
20. As a payroll user, I want missing wage components, incomplete history, or ambiguous policy to stop calculation with a useful error, so that an incomplete basis cannot become a zero or guessed amount.
21. As a payroll user, I want one separate THR payslip for one worker and one holiday occurrence, so that THR remains traceable independently from ordinary wages.
22. As a payroll manager, I want confirmation to freeze eligibility, service, wage sources, policy, formula version, and result, so that later edits cannot rewrite a finalized THR amount.
23. As a payroll manager, I want corrections to link cancellation, refund, replacement, or approved recalculation to the original snapshot, so that historical changes remain auditable.
24. As a payroll user, I want the whole THR amount paid once with no installments, so that the payslip matches the required full-payment workflow.
25. As a payroll user, I want the due date and manually entered actual date of full payment visible, so that the system can distinguish unpaid, on-time, and late payment without accounting integration.
26. As a payroll manager, I want an event reconciliation view with each eligible worker, wage basis, amount, payslip, deadline, paid date, and status, so that I can see which event obligations are complete.
27. As a payroll manager, I want event data and reconciliation limited to the paying Odoo company, so that ordinary company access remains intact and payroll history is not pooled automatically.
28. As a payroll manager, I want the optional PPh 21 bridge to combine supported same-period taxable THR and other income, so that split payslips do not split period withholding.
29. As a payroll user, I want the same-period PPh amount to be the cumulative period obligation less PPh already withheld, regardless of whether the ordinary or THR slip is confirmed first, so that the final withholding does not depend on slip order.
30. As a PPh manager, I want THR included in permanent-employee final-period reconciliation while retaining one active final snapshot, so that year-end or termination tax is not calculated twice.
31. As a PPh manager, I want monthly-paid non-permanent THR withholding enabled only with a reviewed taxable classification, so that the monthly method is not assumed silently.
32. As a PPh manager, I want non-monthly non-permanent THR and former-employee cases blocked until their PPh method is validated, so that monthly TER is not applied to an unsupported payment pattern.
33. As a system administrator, I want the base THR addon and its optional PPh bridge to install independently from BPJS and accounting addons, so that companies can select only the features they need.
34. As a payroll manager, I want non-IDR companies rejected by the THR calculation, so that the v1 result does not use an unsupported currency conversion.

## Implementation Decisions

- Add `l10n_id_payroll_thr` with a dependency on `l10n_id_payroll` only. Keep it independently installable from PPh 21, BPJS Kesehatan, BPJS Ketenagakerjaan, and payroll accounting. Use IDR-only processing in v1.
- V1 covers mandatory THR Keagamaan for direct PKWTT and PKWT workers of private companies, BUMN, and BUMD. Exclude government/ASN-specific payroll, non-employee recipients, and discretionary bonuses that are not a statutory THR or a more generous documented THR policy.
- Represent each religious holiday occurrence as a dated, company-owned record. HR reviews its holiday identity, year, event date, and payment deadline. The same named holiday can have more than one occurrence in one year; each is a separate occurrence with its own entitlement and payslip. HR records an alternate date only when a worker-employer agreement is documented.
- Store a worker's assignment to a holiday occurrence, not a permanent religion field on `hr.employee`. Only the roles responsible for THR setup, calculation, or review may read or change assignments and associated evidence. Retain assignment and calculation records only as long as needed for payroll audit and legal retention requirements. Religion is general personal data under UU 27/2022; event-scoped processing still follows purpose limitation and access controls.
- Determine eligibility from the worker's PKWTT/PKWT relationship, continuous service, event date, contract start and end, termination date, transfer history, and whether THR for that occurrence has already been paid. A PKWTT worker whose employment ends within 30 days before the holiday remains eligible. Do not extend that exception to a PKWT contract that ends before the holiday. A continued-service transfer can be honored by the new Odoo company when HR records verified prior service and whether the prior employer already paid the event; do not fetch another company's payroll history automatically.
- Count completed calendar months for the statutory pro-rata service calculation. Do not invent a fractional-month rule for residual days. An employer may use a more generous effective-dated policy. If policy, contract, company regulation, collective agreement, or established practice gives a higher amount, apply the higher amount and retain the source and review evidence.
- Require HR to review the wage components and wage method used per employee/contract. Monthly-paid workers use one month's reviewed wages under the applicable wage structure: wages without allowances, or basic wages plus fixed allowances. Map components explicitly; do not include variable or unrelated payroll lines by default.
- For daily-paid workers with 12 or more continuous service months, use average monthly wages from the 12 months before the holiday; below 12 months, use average monthly wages over the worker's service period. For unit-result workers, use the average wage from confirmed payslips over the 12 months before the holiday, consistent with the current 2026 circular. If available service history is shorter than 12 months, do not silently treat the shorter period as the statutory window: block automatic averaging until the applicable annual rule or a documented legal interpretation confirms the method. A legal reviewer may approve an HR-entered historical basis with its period and evidence. Stop calculation if neither a complete source history nor reviewed manual history exists.
- For part-time hourly workers, use the agreed hourly rate multiplied by 126 to obtain the monthly-equivalent wage basis. HR reviews the rate and part-time status. This follows PP 36/2021 Pasal 16; the THR-specific regulation does not provide a separate hourly allowance formula.
- For workers with at least 12 continuous months of service, calculate one month of the applicable wage basis. For service from one completed month to less than 12 months, calculate completed service months divided by 12, multiplied by one month of the applicable wage basis. A worker below one month is not eligible.
- Create a separate THR payslip for each worker and holiday occurrence. Pay the full calculated amount in one payment; do not create installments. Store the holiday occurrence, source wage items/history, completed service months, policy, calculation formula, due date, and result.
- Set the due date to seven days before the occurrence date for the configured event, consistent with the current statutory deadline. Payroll manually records the actual date the full THR amount was paid. A date after the due date marks the payment late. Do not calculate the statutory late fine or create a bank payment instruction.
- Snapshot eligibility, holiday assignment and event, service history, wage basis, source values, policy version, formula version, due date, and calculated THR when the payslip is confirmed. Freeze the snapshot. Correct a confirmed amount only through an explicit cancellation/refund/replacement or approved recalculation flow with a traceable source link.
- Keep holiday events, worker assignments, THR payslips, payment dates, and reconciliation within the paying Odoo company. Do not aggregate THR amounts across companies automatically. A transfer is handled by HR-reviewed manual service and prior-payment evidence in the new company.
- Provide an Odoo event reconciliation view showing the occurrence, eligible workers, service basis, wage basis, calculated amount, THR payslip, due date, actual payment date, and paid/on-time/late status. No CSV/PDF export, bank output, or tax reporting is included.
- Implement the optional `l10n_id_payroll_pph21_thr` bridge as a separate Community addon depending only on `l10n_id_payroll_thr` and the Community `l10n_id_payroll_pph21` addon, using the repository's `auto_install` bridge pattern. The THR addon owns stable semantic source metadata and provenance for its result; the bridge maps that source into PPh snapshot lines while the base THR addon remains tax-independent. Do not depend on Odoo Enterprise modules, models, or fields.
- For permanent employees, include taxable THR in the PPh 21 gross for the same tax period as other income. If regular and THR payslips are separate, compute the period obligation from the same-NPWP employer and employee's cumulative gross, then put only the difference from PPh already withheld in that period on the current payslip. In a final tax period, include THR in the existing final-period reconciliation and keep one active final snapshot. If a final snapshot was already confirmed before a later THR source is included, require explicit cancellation/replacement or approved recalculation; never mutate that snapshot or create a second independent final.
- For non-permanent employees paid monthly, the bridge may include THR in the same-period monthly gross and compute the delta against PPh already withheld only after a tax-role-reviewed taxable classification is configured. PMK 168/2023 applies monthly TER to monthly-paid non-permanent income but does not name THR explicitly for this category; the configured treatment is a release-time legal validation gate. For non-monthly non-permanent workers, keep the existing daily/average-daily or Article 17 method; do not apply monthly TER. PMK 168/2023 does not give an explicit formula for a separate THR payment to this category, so the bridge must stop this path with an actionable message until a tax-role-reviewed, legally supported method is supplied. Do not silently omit THR or invent workdays for it.
- If a worker has left employment before the THR payment/due event and PPh 21 would classify the payment as a former-employee payment, block the optional bridge because former employees are outside PPh 21 v1. The base THR entitlement and payslip remain available without automatic PPh calculation.
- The bridge groups only by employee, PPh employer profile/NPWP, and PPh tax period. It retains the THR source company, holiday occurrence, payslip, and snapshot reference. Cancellation, refund, or replacement must follow the existing PPh snapshot correction workflow.
- No data migration is required: the feature is unreleased and has no THR records to convert.

## Testing Decisions

- A good test exercises externally visible payroll behavior through the highest existing seam: configure HR inputs, calculate and confirm a payslip through the public Odoo ORM/Form workflow, then inspect result lines, snapshots, payment status, and reconciliation. Tests should assert outcomes and validation behavior, not private arithmetic helpers or model implementation details.
- Test `l10n_id_payroll_thr` on the shared foundation alone, and test `l10n_id_payroll_pph21_thr` only in the combination where THR and PPh 21 are both installed. Keep BPJS and accounting addons out of the base THR test combination.
- Use `payroll` payslip-flow and cancellation tests, PPh 21 monthly/final reconciliation and snapshot-access tests, and existing BPJS workflow tests as prior art for the public seam, correction flow, access control, and source snapshots.
- Verify base THR installation and calculation with `l10n_id_payroll` only. Verify the PPh bridge appears only when both THR and PPh 21 are installed, and does not require either BPJS addon or payroll accounting.
- Verify one event per actual holiday occurrence, repeated occurrences in a year, event date/deadline changes while still draft, alternate date agreement evidence, and completed event immutability after confirmation.
- Verify assignment review and access by role; confirm no permanent employee religion field is added or required. Test company access boundaries and that the assignment reveals no unrelated employee data.
- Test eligibility for PKWTT and PKWT at the one-month and 12-month boundaries, service-month rounding, PKWTT termination within and outside 30 days, PKWT end before the holiday, duplicate entitlement, same-company history, and HR-reviewed cross-company transfer with prior payment evidence.
- Test each wage basis: monthly without allowances, monthly with basic wage and fixed allowances, daily-paid 12-month average and shorter-service average, unit-result 12-month average and the blocking/legal-review path when history is shorter, incomplete/missing history, HR-reviewed manual history, hourly rate times 126, and more-generous effective-dated policy.
- Verify incomplete wage mappings, conflicting history, missing service evidence, missing holiday assignment, and ambiguous event mappings stop calculation with actionable errors.
- Verify one THR payslip per employee/event, full payment only, IDR amounts, correct due date, manually recorded paid date, on-time/late status, and no late-fine or bank-payment side effect.
- Confirm a snapshot captures all selected inputs and stays stable after assignment, wage, policy, event, and source-payslip edits. Verify cancellation, refund, and replacement preserve the original source trail and produce one active entitlement for the occurrence.
- Verify the event reconciliation view includes eligible workers and payment statuses, stays within one Odoo company, and respects THR role and company access rules.
- For PPh integration, test permanent and monthly-paid non-permanent workers with ordinary and THR slips in either confirmation order; verify same-period gross, delta withholding, THR-owned source identity and provenance, cancellation/replacement, and final-period inclusion with one final snapshot. Verify monthly-paid non-permanent THR is enabled only with its reviewed taxable classification.
- Verify an already-confirmed final PPh snapshot is not mutated when a later THR source is added, and that the bridge requires explicit replacement/recalculation or blocks the independent final result. Verify post-termination THR does not silently use an unsupported former-employee method.
- Verify non-monthly non-permanent THR does not use monthly TER or silently fabricate workdays; until a reviewed statutory method exists, the optional bridge returns a clear blocking error while the base THR calculation remains available without the PPh bridge.

## Out of Scope

- Government payroll and ASN-specific THR or tax rules.
- Non-employee recipients and discretionary bonuses that are not statutory THR or an approved more-generous THR policy.
- Automatic religion inference, a permanent religion field on the employee, and automatic religious-holiday calendars.
- Automatic cross-company transfer history, cross-company event reconciliation, or cross-company THR payment aggregation.
- Installment scheduling, actual bank transfers, accounting entries, payment-order integration, statutory late-fine calculation, and legal enforcement workflows.
- PPh 21 calculation in the base THR addon, tax certificates, Coretax, bukti potong, tax reports, deposits, and filing. The optional bridge only supplies THR source amounts to PPh 21.
- Automatic PPh 21 computation for separately paid THR to non-monthly non-permanent employees until a legally supported method is documented.
- Automatic PPh 21 computation for a THR payment after employment has ended when PPh 21 would classify the recipient as a former employee, which is outside PPh 21 v1.
- Foreign-currency amounts, exchange-rate sourcing, and non-IDR payment processing.

## Further Notes

- The design uses the already established Odoo payslip workflow as its single end-to-end test seam. HR setup, result calculation, confirmation, correction, and reconciliation should be verified from that public workflow.
- The user supplied the Markdown version of “Payroll THR di Indonesia: Aturan, PPh 21, dan rancangan proses Odoo” (`draft_owner_review`). Treat it as product background, not legal authority; this spec uses official JDIH, Ministry of Finance, and DJP sources for legal rules.
- UU 27/2026 is in force and lists THR Keagamaan within wage policy. Pasal 310 keeps prior implementing regulations in force only insofar as they do not conflict with the new law, while Pasal 312 allows up to one year for new implementing regulations. JDIH currently marks Permenaker 6/2016 as in force, so v1 uses its H-7 deadline subject to later rules. Recheck the applicable rules before each annual release; the 2026 circular is period-specific and must not be carried forward automatically.
- Keep statutory late-fine calculation out of v1. UU 27/2026 Pasal 135(9) assigns the regulation of wage-payment fines to the government, so validate the applicable implementing rule before representing the legacy 5% fine in payroll.
- The article says its Odoo 20 target database and installed addons were not tested. Before implementation, inspect the exact target Odoo 20 build and installed Indonesian payroll addons for an existing THR capability; public documentation alone does not establish whether the target contains one.
- The unit-result formula for a worker with less than 12 months of history is not explicit in the cited 2026 circular. Keep automatic calculation blocked until the applicable annual rule or a documented legal interpretation confirms the averaging period; require an approved historical basis and evidence for any supported exception.
- The optional PPh bridge has two explicit release gates: tax-role review of THR's monthly taxable classification for monthly-paid non-permanent workers, and a legally supported method before enabling separately paid THR for non-monthly non-permanent workers. Former-employee treatment remains outside PPh 21 v1.
- The base addon remains useful for THR calculation and payment tracking even when one of these optional PPh paths is blocked.

## References

- [User-provided THR payroll article](https://blog.agusramdan.web.id/artikel/2026-12-28-thr-payroll-odoo-indonesia.html) — Markdown copy dated 2026-12-28 and marked `draft_owner_review`; product background, not legal authority.
- [UU 27/2026 on Pelindungan Ketenagakerjaan, JDIH Kemnaker](https://jdih.kemnaker.go.id/peraturan/detail/3126/undang-undang-nomor-27-tahun-2026) and [digital text](https://jdih.kemnaker.go.id/peraturan/baca_digital/3126) — Pasal 134(4), 135(9), 310, and 312 affect THR classification, wage-payment fines, and the continuity of prior implementing regulations.
- [Permenaker 6/2016 status and record, JDIH Kemnaker](https://jdih.kemnaker.go.id/peraturan/detail/1207/peraturan-menteri-ketenagakerjaan-nomor-6-tahun-2016) — JDIH marks the regulation in force; apply subject to UU 27/2026 and later implementing rules.
- [Permenaker 6/2016 on THR Keagamaan](https://jdih.kemnaker.go.id/asset/data_puu/permenaker_6_2016.pdf?a=3EDPE1Z2) — eligibility, service-based amount, wage basis, event assignment, termination, and more-generous employer terms.
- [Kemnaker Circular M/3/HK.04.00/III/2026](https://jdih.kemnaker.go.id/peraturan/detail/2983/surat-edaran-menteri-nomor-m-3-hk-04-00-iii-2026) — 2026-only implementation guidance, including full payment no later than seven days before the holiday; recheck the circular for each later year.
- [PP 36/2021 on Wages](https://jdih.kemnaker.go.id/asset/data_puu/PP362021.pdf) — wage components, THR as non-wage income, hourly wage formula in Pasal 16, and piece-rate wage averaging in Pasal 19.
- [PMK 168/2023 at DJP](https://www.pajak.go.id/id/peraturan/wj1rkowdL2-168-tahun-2023) and [official Ministry of Finance copy](https://jdih.kemenkeu.go.id/api/download/e60a82e0-b218-40f5-9d18-b924aa1e11ce/2023pmkeuangan168.pdf) — PPh 21 methods by employee category and payment cadence.
- [DJP explanation of PPh 21 and THR in monthly gross](https://www.pajak.go.id/index.php/id/berita/pajak-tambora-gandeng-erajaya-group-sosialisasi-ter-pph-21) — monthly TER basis includes salary, THR, bonus, and overtime for the period.
- [UU 27/2022 on Personal Data Protection](https://peraturan.bpk.go.id/Download/224884/UU%20Nomor%2027%20Tahun%202022.pdf) — Pasal 4(3) lists religion as general personal data; the addon therefore uses purpose-limited, restricted, event-scoped assignment instead of a permanent employee attribute.
- [ADR 0010: keep Indonesian payroll features independent](../../docs/adr/0010-keep-indonesian-payroll-features-independent.md)
- [ADR 0014: scope THR by company and holiday occurrence](../../docs/adr/0014-scope-thr-by-company-and-holiday-occurrence.md)
- [ADR 0015: connect THR to PPh 21 through an optional bridge](../../docs/adr/0015-connect-thr-to-pph21-through-optional-bridge.md)
