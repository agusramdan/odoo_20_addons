# 06. Research BPJS and THR employer identity boundaries

Status: resolved
Type: research
Blocked by: None

## Question

What statutory and official agency employer identifiers determine reporting and aggregation boundaries for BPJS Kesehatan, BPJS Ketenagakerjaan, and THR? Distinguish branches or NITKU under the same legal employer from subsidiaries or separate employers, and identify which records and obligations can be combined across Odoo companies.

Use current official legal and agency sources. Do not infer that matching NPWP alone makes BPJS or THR data aggregable. Report unresolved cases and access/privacy implications separately.

## Answer

Keep the legal employer, each agency's registration/reporting unit, and the Odoo source company as distinct mapped identities. Matching NPWP alone is not an aggregation key. BPJS Kesehatan uses a participant ID integrated with NIK but public sources do not settle branch/account grouping; BPJS Ketenagakerjaan uses NPP and division operationally; THR follows the actual employer-worker relationship and continuous-service evidence. See the [cited research report](../research/06-employer-identities.md), including privacy boundaries and current Perpres 117/2026 reporting requirements.
