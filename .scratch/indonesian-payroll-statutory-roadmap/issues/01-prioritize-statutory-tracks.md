# 01. Prioritize the next Indonesian statutory payroll tracks

Status: resolved
Type: grilling
Blocked by: None

## Question

Rank up to three of the following uncovered Indonesian statutory feature tracks for the prioritized roadmap spec. Mark any that should be excluded even if they are not top priorities. Add another track if needed.

- BPJS operations: participant/employer administration, agency reporting, billing, payment, and reconciliation.
- PPh administration: withholding certificates, correction/cancellation, Coretax import or filing outputs.
- Additional tax populations or facilities: PPh 26/non-residents, non-employees or pension recipients, and DTP or other special facilities.
- Employment termination settlement: statutory severance/compensation calculations and related tax withholding.
- Cross-company statutory reporting for BPJS and THR, including shared employer identity and branch context.
- Annual statutory data lifecycle: official table updates, effective dates, release gates, and historical version support.

The roadmap remains limited to Indonesian statutory localization for non-government employers. Ranking is for roadmap order, not a commitment to implement every candidate in the first release.

## Answer

The user accepted this priority order:

1. PPh administration through Coretax XML export, initially for manual import; no direct submission/API in the first slice.
2. Cross-company BPJS/THR reporting.
3. BPJS operations.

Treat annual statutory table updates as release maintenance because effective dating/versioning and release gates already exist in the addon suite. Additional tax populations/facilities and termination-related severance/compensation remain later roadmap candidates; they are not ruled out of scope.
