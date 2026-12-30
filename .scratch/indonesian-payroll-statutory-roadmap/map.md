# Indonesian statutory payroll roadmap

## Destination

Produce a prioritized, review-ready specification for Indonesian statutory payroll features that are not already covered by the repository's foundation, BPJS Kesehatan, BPJS Ketenagakerjaan, PPh 21, THR, and optional bridge addons. Hand the spec off for implementation after this map is complete.

## Notes

- This is one Indonesian payroll bounded context for Odoo Community 20.0 and medium-to-large private employers.
- Include only Indonesian statutory or agency-compliance features. Do not expand into generic salary structures, attendance, leave, or ordinary payroll operations.
- Read the existing specs under `.scratch/l10n_id_payroll_*/spec.md`, ADRs 0001–0015, and `GLOSSARY.md` before resolving tickets.
- Verify statutory rules and agency procedures against current official sources; treat user-provided articles as product context rather than legal authority.
- The map plans decisions and a specification; feature implementation follows the handoff.

## Decisions so far

- [Prioritize the next Indonesian statutory payroll tracks](./issues/01-prioritize-statutory-tracks.md#answer): Coretax XML export first, cross-company BPJS/THR reporting second, BPJS operations third; yearly parameter changes remain release maintenance.
- [Research BPJS employer administration and exchange channels](./issues/04-research-bpjs-agency-exchange.md#answer): public sources support interactive portals and manual file uploads, but do not expose a general employer payroll API; current e-Dabu formats remain undocumented publicly.
- [Research official Coretax XML outputs for PPh 21](./issues/02-research-coretax-xml.md#answer): BPMP, BPA1, and BP21 map to the current PPh populations; XML import is separate from issuance, XML correction support is unresolved, and no open direct taxpayer API contract was found.
- [Research BPJS and THR employer identity boundaries](./issues/06-research-employer-identities.md#answer): do not aggregate by NPWP alone; preserve legal-employer, agency-registration, and Odoo-company identities with source-level access controls.
- [Decide the first Coretax export artifacts](./issues/03-decide-coretax-export-scope.md#answer): the initial export tranche includes BPMP, BPA1, and BP21, with Coretax submission and SPT filing decided separately.
- [Decide Coretax export behavior after a PPh correction](./issues/08-decide-coretax-correction-export-behavior.md#answer): export batches are immutable per snapshot; corrected output gets a new batch while Coretax correction/cancellation remains manual and is referenced in Odoo.
- [Decide cross-company BPJS and THR reporting boundaries](./issues/07-decide-cross-company-reporting.md#answer): aggregate only verified same-employer companies using each program's own agency/employment key, with assigned statutory-role access and source-company provenance; subsidiaries stay separate.
- [Decide the first BPJS operations slice](./issues/05-decide-bpjs-operations-slice.md#answer): track registration/participant/wage changes, reporting deadlines and status, monthly bill reconciliation, and manual payment evidence; portal submission and bank transfer remain manual.
- [Decide BPJS delivery channels per operation](./issues/09-decide-bpjs-delivery-channels.md#answer): use manual portals for both programs and track status/evidence in Odoo; defer file exchange until a current employer template is verified and exclude direct APIs from v1.
- [Implement cross-company THR reporting](./issues/16-cross-company-thr-report.md#answer): report finalized THR snapshots within one verified employer scope with source traceability, reviewed transfer evidence, partial-scope signaling, and assigned-user access.

## Not yet specified


## Out of scope

- Generic payroll configuration and workflows that do not implement an Indonesian statutory obligation.
- PPh 26/non-residents, other PPh 21 recipient categories, DTP and special tax facilities, and termination severance/compensation are later roadmap candidates; the user placed them after the three current priorities, so their detailed legal methods belong in a future spec.
- Implementing addons, running implementation tests, or publishing a release during map charting; those follow the spec handoff.
