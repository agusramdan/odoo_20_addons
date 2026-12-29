# Indonesian statutory payroll extensions

Status: ready-for-agent

Map: [Indonesian statutory payroll roadmap](./map.md)

## Problem Statement

Private employers using Odoo need to finish several Indonesian statutory payroll workflows beyond calculating payroll amounts. PPh 21 results must be prepared as valid Coretax import files. BPJS and THR records need to be reconciled across Odoo companies that represent the same legal employer. HR and payroll users also need a traceable way to track BPJS registrations, employee and wage changes, reporting status, bills, and payment evidence.

Today the addons preserve payroll snapshots and company-level results, but they do not prepare the three Coretax proof types selected for the first export tranche, consolidate statutory reports across verified employer branches, or track the full BPJS operations lifecycle. Medium-to-large employers therefore use separate records and manual checks to connect payroll with statutory agency work.

## Solution

Add three independently installable Indonesian statutory capabilities in the agreed order:

1. Prepare immutable Coretax XML batches for BPMP, BPA1, and BP21 from confirmed PPh 21 snapshots. Tax users import and issue the files manually in Coretax. Odoo records Coretax references and correction history without submitting or correcting documents through an API.
2. Provide cross-company BPJS and THR reports only for Odoo companies verified to belong to the same legal employer. Use the confirmed BPJS Kesehatan account, BPJS Ketenagakerjaan NPP/division, and THR employer relationship as separate grouping keys. Give cross-company detail only to assigned statutory roles.
3. Track BPJS registration and participant/wage changes, applicable reporting deadlines and status, monthly bill reconciliation, and manual payment evidence. Users submit through the official portals and transfer money outside Odoo. Add file exchange only after an active employer template and its validation behavior are verified.

Keep statutory tables and templates versioned and reviewed as release maintenance. Keep each feature compatible with Odoo Community and preserve the existing independent-installation boundaries.

## User Stories

1. As a tax administrator, I want to generate Coretax XML from confirmed PPh 21 snapshots, so that I can prepare DJP evidence without re-entering payroll values.
2. As a tax administrator, I want permanent employees’ ordinary monthly evidence exported as BPMP, so that the file matches the correct Coretax document type.
3. As a tax administrator, I want permanent employees’ final-period evidence exported as BPA1, so that final-period withholding reconciles to the existing PPh 21 snapshot.
4. As a tax administrator, I want supported non-permanent employee evidence exported as BP21, so that monthly or non-monthly PPh results use the corresponding Coretax document type.
5. As a tax administrator, I want each export record to link to its employee, PPh employer profile, paying company/branch, tax period, and source snapshot, so that I can trace a document to its payroll calculation.
6. As a tax administrator, I want the exporter to use the current type-specific DJP template, so that generated files match the selected Coretax artifact.
7. As a tax administrator, I want the validated template identity and checksum retained with the export batch, so that later releases can identify which format produced a file.
8. As a tax administrator, I want missing or invalid NPWP/NIK, NITKU, tax object codes, periods, or result values identified before export, so that invalid files are not silently produced.
9. As a tax administrator, I want blocked records and partial export batches clearly identified, so that I do not mistake an incomplete batch for a complete employer filing.
10. As a tax administrator, I want every generated XML batch to be immutable and tied to its exact source snapshot set, so that a later payroll correction cannot rewrite a prior export.
11. As a tax administrator, I want to record whether a file was imported, issued, or rejected in Coretax, so that Odoo reflects the manual outcome entered by the responsible user.
12. As a tax administrator, I want to record Coretax document identifiers and error/action references, so that I can reconcile an exported record with its issued or corrected document.
13. As a tax administrator, I want a corrected PPh snapshot to produce a new export batch, so that the earlier batch and calculation remain auditable.
14. As a tax administrator, I want Coretax corrections and cancellations to remain explicit manual Coretax actions, so that Odoo does not claim an unverified XML correction capability.
15. As a tax administrator, I want the export feature to make no outbound Coretax/PJAP request, so that only authorized users perform official portal actions.
16. As a payroll manager, I want to map Odoo companies and branches to one verified legal employer, so that records can be reported together when the employer relationship is confirmed.
17. As a payroll manager, I want each statutory program to keep its own employer key, so that a shared NPWP does not incorrectly merge BPJS or THR records.
18. As a BPJS Kesehatan administrator, I want a company mapping tied to a confirmed BPJS Kesehatan employer account, so that only records handled under that account are aggregated.
19. As a BPJS Ketenagakerjaan administrator, I want NPP and division retained for each source company, so that contribution and bill details follow the agency’s operational reporting units.
20. As a THR administrator, I want aggregation tied to the actual employer-worker relationship and reviewed continuous-service evidence, so that a tax ID or corporate-group relationship does not invent THR continuity.
21. As a payroll manager, I want subsidiaries and separate legal employers kept distinct, even when they share a parent or NPWP context, so that statutory obligations are not combined without a basis.
22. As a statutory reporting user, I want reports to use confirmed employer mappings only, so that ambiguous agency accounts or employment relationships are not silently included.
23. As a statutory reporting user, I want each report row to retain its source Odoo company, branch, employee, statutory period/event, and finalized result, so that an aggregate remains traceable.
24. As a statutory reporting user, I want BPJS Kesehatan, BPJS Ketenagakerjaan, and THR totals presented separately, so that amounts from different obligations are not mixed.
25. As a statutory reporting user, I want any permitted management rollup labeled as non-statutory, so that it is not mistaken for an agency report.
26. As a statutory reporting user, I want an incomplete or inaccessible source scope labeled partial, so that a partial total is not presented as the complete employer amount.
27. As an ordinary Payroll Officer, I want existing company-scoped payslip and employee access to remain in place, so that cross-company reporting does not widen my unrelated access.
28. As a statutory reporting administrator, I want cross-company detail granted only for assigned legal-employer/program mappings, so that access follows the approved reporting responsibility.
29. As a THR administrator, I want consolidated reports to keep each holiday occurrence and payslip intact, so that reporting does not merge events or transfer THR payments.
30. As a BPJS administrator, I want to record employer or participant registration activities by program, so that statutory enrollment work has an Odoo status trail.
31. As an HR user, I want to record participant and wage changes with effective dates and source evidence, so that the applicable agency change can be reviewed.
32. As a BPJS Kesehatan administrator, I want participant-data changes to show the applicable seven-day reporting deadline, so that I can follow the current JKN rule.
33. As a BPJS Ketenagakerjaan administrator, I want reporting deadlines to come only from verified current rules or agency workflows, so that the JKN deadline is not copied to another program.
34. As a payroll user, I want to record preparation, portal submission, validation, and finalization status, so that the agency workflow remains visible while authorized users perform the portal actions.
35. As a payroll user, I want to record agency reference numbers and supporting evidence, so that completed or rejected reporting can be traced.
36. As an accountant or payroll administrator, I want a monthly bill reconciliation against finalized BPJS results, so that payroll and agency charges can be compared by employer account and contribution month.
37. As a payroll user, I want employee, employer, additional-family where applicable, adjustment, and reversal amounts displayed separately, so that billing differences can be understood.
38. As a payroll user, I want to record bill variances, reasons, and resolution status, so that differences remain visible without silently changing confirmed payslips.
39. As an authorized company user, I want to record payment date, channel, reference, receipt, and paid status manually, so that the payment trail is available without Odoo initiating a transfer.
40. As a BPJS administrator, I want BPJS Kesehatan and BPJS Ketenagakerjaan operational records kept independent, so that each agency account and process has its own evidence and status.
41. As a BPJS administrator, I want portal workflows usable without file exchange, so that the addon remains useful when a supported agency template is unavailable.
42. As a BPJS administrator, I want file exchange enabled only after the active employer template and its validation behavior are verified, so that unsupported formats are not generated.
43. As a payroll manager, I want no direct BPJS API or portal automation in the first release, so that the addon uses only publicly supported and employer-authorized channels.
44. As a payroll manager, I want future statutory table and template changes reviewed as versioned release maintenance, so that historical snapshots retain their original inputs.
45. As a compliance reviewer, I want mapping, export, agency status, reconciliation, and payment-evidence changes audited by user and time, so that the statutory trail can be reviewed.
46. As an administrator, I want each optional capability to work with Odoo Community addons only, so that no Enterprise dependency blocks installation.
47. As an administrator, I want the BPJS Kesehatan and BPJS Ketenagakerjaan operations capabilities independently installable, so that a company can adopt only the program it uses.
48. As an administrator, I want the Coretax exporter to depend only on the Community PPh 21 capability, so that tax exports do not require BPJS, THR, or accounting addons.
49. As an administrator, I want cross-company reporting to remain optional, so that existing single-company payroll flows continue to work without it.

## Implementation Decisions

- Target Odoo Community 20.0 and the existing Indonesian payroll bounded context.
- Add optional companions to the current Community PPh 21, BPJS Kesehatan, BPJS Ketenagakerjaan, and THR capabilities. Keep the source calculation addons independently installable. Final addon technical names can follow the repository’s established OCA naming convention during implementation planning.
- Use the existing confirmed PPh 21 calculation snapshot as the only source for Coretax exports. Support BPMP for ordinary permanent monthly evidence, BPA1 for permanent final-period evidence, and BP21 for the supported non-permanent population.
- Generate XML using the current DJP document-type-specific templates. Because the public catalog provides update dates rather than a stable semantic schema version, retain the catalog/template identity and checksum validated for a release. Block unsupported or unvalidated formats.
- Preserve each export batch, its file checksum, exact source snapshot set, artifact type, template identity, generation user/time, and entered Coretax references. A replacement PPh snapshot creates a new batch. Coretax import, issuance, correction, and cancellation remain manual; no direct DJP or PJAP API is included.
- A Coretax tax user can manually record import/issuance status, document identifiers, error details, and correction/cancellation references. Odoo must not imply that it synchronized with Coretax.
- Introduce a reviewed statutory employer mapping between the legal employer, source Odoo companies/branches, and each program’s official reporting identity. A common NPWP does not by itself permit aggregation.
- Use the confirmed BPJS Kesehatan employer account as its mapping key, BPJS Ketenagakerjaan NPP/division as that program’s agency detail, and the actual THR employer relationship/continuous-service evidence for THR. Keep subsidiaries and separate legal employers separate.
- Grant cross-company employee-level reporting only through an assigned statutory role and verified employer/program mappings. Keep ordinary payroll access unchanged; preserve source company, branch, period/event, employee, and finalized-result provenance. Mark partial scopes and avoid presenting them as complete totals.
- Keep consolidated reports read-only with respect to finalized payroll. Do not recalculate, net, adjust, or mutate source BPJS/THR results while aggregating.
- Track BPJS employer/participant registration, participant/wage changes, applicable deadlines, portal status, responsible user, agency reference, and evidence by program.
- Track the seven-day BPJS Kesehatan participant-data change reporting deadline in line with Perpres 117/2026 Pasal 26(2). Do not apply that deadline to BPJS Ketenagakerjaan. For other deadlines, require a current verified official rule or agency workflow.
- Reconcile monthly agency bills against finalized BPJS results by program, employer account or NPP/division, and contribution month. Show variance and resolution separately. Do not automatically change payslips or create contribution adjustments.
- Record BPJS payment date, channel, reference, receipt, and status manually. Odoo does not submit to portals, transfer funds, create bank instructions, or automate portal browsers.
- Use manual portal workflows for both BPJS programs in v1. Add file exchange only after the active employer template, authorization, validation, and finalization behavior are verified. No direct employer API integration is included in v1.
- Do not make payroll accounting or the Indonesian accounting localization a dependency for Coretax export, cross-company statutory reports, or BPJS operations.
- Continue annual PPh/BPJS/THR statutory-data updates through versioned effective periods and official release review. These updates are maintenance, not a separate feature in this spec.
- Treat PPh 26/non-residents, additional recipient categories, DTP/special facilities, and termination severance/compensation as later roadmap work requiring a separate official-source review and specification.
- Keep government/ASN, generic payroll configuration, attendance/leave, non-IDR processing, direct agency submission, and payment execution out of this spec.

## Testing Decisions

- A good test exercises external behavior through the highest existing Odoo seam: set up HR/tax/employer inputs, compute and confirm a payslip through public Odoo ORM/Form interactions, then inspect exported files, report values, agency statuses, access behavior, and source provenance. Avoid assertions on private helper implementations.
- Reuse the public payroll payslip workflow as the common test seam. No new test seam is proposed.
- Test the Community PPh 21 addon and optional Coretax exporter with all three artifact types, template-version validation, blocking errors, immutable batches, correction/replacement exports, entered Coretax references, and no network/API side effects.
- Test each cross-company BPJS/THR report with verified same-employer mappings, distinct agency keys, subsidiaries/separate employers, incomplete mappings, partial totals, statutory-role access, ordinary company access, and traceability to source snapshots/events.
- Test BPJS Kesehatan operations and BPJS Ketenagakerjaan operations independently. Cover registration/participant/wage changes, supported deadlines, submission statuses/evidence, monthly bill variances, manual payment evidence, and the absence of portal submission or fund transfer.
- Use existing PPh snapshot and access tests, BPJS calculation/reconciliation/refund/access tests, and THR occurrence/payment/correction/access tests as prior art. Verify base installation and optional-companion installation without Enterprise or payroll accounting.

## Out of Scope

- Direct Coretax submission, open taxpayer API access, PJAP connectivity, eBupot issuance by Odoo, SPT filing, tax deposits, and XML correction/cancellation payloads.
- PPh 26/non-resident tax, other recipient categories such as Bukan Pegawai or pension recipients, DTP and special tax facilities, and termination severance/compensation. These remain later roadmap candidates.
- BPJS direct API integrations, browser automation, automatic portal submissions, and automated bank transfers.
- BPJS file exchange until a current employer-accessible template and validation/finalization behavior are verified.
- Automatic cross-employer wage combination, aggregation across separate legal employers, and automatic THR service transfer across a changed employer.
- Changes to finalized payroll snapshots, automatic BPJS adjustments based on invoice differences, medical records, or unrelated family/health data.
- Government payroll/ASN schemes, non-IDR calculations, generic salary structures, attendance, leave, bank payment instructions, and unrelated accounting workflows.

## Further Notes

- The existing PPh 21 addon supports permanent and non-permanent employees and has explicit snapshot and correction behavior. The Coretax exporter follows that boundary and does not broaden tax populations.
- DJP’s public Coretax types relevant to this scope are BPMP, BPA1, and BP21. The current DJP catalog exposes template/converter update dates, and public materials describe XML import followed by separate issuance. Public Coretax materials support manual correction/cancellation in eBupot, but the reviewed XML guidance does not verify those actions in an XML payload.
- Public BPJS materials document employer portals and manual uploads. SIPP describes an Excel wage-template upload, but the public sources reviewed do not expose a complete current schema. Public e-Dabu material does not establish a current upload schema or a general employer payroll API. The selected v1 therefore tracks portal outcomes manually.
- Perpres 117/2026 is already referenced by the existing BPJS Kesehatan specification. Its Pasal 26(2) requires reporting participation-data changes within seven days; Pasal 12 provides for BPJS Kesehatan/BPJS Ketenagakerjaan participation-data exchange for employer compliance. These rules do not establish that a public payroll API exists or that matching NPWP values define the same employer account.
- For cross-company reporting, distinguish the legal employer, agency account/reporting unit, and Odoo source company. The common participant identity integrated with NIK identifies a participant; it does not merge employers or contribution accounts.
- Annual statutory data and format changes remain subject to official-source checks and release-time validation. Historical results and export batches retain the rules and template identity used when they were created.
- The user selected the public Odoo ORM/Form payslip workflow as the expected test seam in the earlier addon design. No tests were run while preparing this spec.
- Official references: [DJP Coretax XML catalog](https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml), [DJP XML upload workflow](https://pajak.go.id/id/coretaxpedia/upload-xml-bupot), [PER-12/PJ/2026](https://stats.pajak.go.id/id/peraturan/yNdK4DJlB8-per-12-pj-2026), [Perpres 117/2026](https://jdih.setneg.go.id/api/hukumproduk/pdf?f=Salinan+Perpres+Nomor+117+Tahun+2026.pdf&fl=P20672&l=uploads), [SIPP user guide](https://sipp.bpjsketenagakerjaan.go.id/panduan-pengguna), and [BPJS Kesehatan JKN service guide](https://www.bpjs-kesehatan.go.id/uploads/information/4bd28c6ea8f022040f6eb93cfcd6e723.pdf).

