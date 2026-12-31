# Keep the accepted Coretax export artifacts in the two-addon package

Type: grilling
Status: resolved
Blocked by: None

## Question

The earlier statutory roadmap accepted BPMP for ordinary permanent-employee monthly periods, BPA1 for permanent final periods, and BP21 for supported non-permanent periods. The current consolidated addon only contains BPMP, and BPMP XML generation is blocked until the official production layout is verified. Should the two-addon package retain all three previously accepted artifact workflows, with generation enabled separately for each only after its current DJP template/converter and mappings are independently validated?

**Recommendation:** Yes. Removing former addon identities changes upgrade support, not the accepted Coretax capability. Treat artifact validation as a release gate and do not claim generation compatibility from synthetic fixtures or catalog entries alone.

## Answer

On 2026-12-31 the user confirmed that BPMP, BPA1, and BP21 all remain in the target scope for the two-addon package. Each artifact's current official DJP template/converter pair and Odoo field mappings must be independently validated before that artifact's production XML generation is enabled. Synthetic fixtures may test workflow mechanics but do not establish DJP compatibility. Coretax import, issuance, correction, and cancellation remain manual actions recorded in Odoo.
