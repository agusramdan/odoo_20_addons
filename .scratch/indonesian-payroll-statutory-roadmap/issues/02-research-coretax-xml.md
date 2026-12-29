# 02. Research official Coretax XML outputs for PPh 21

Status: resolved
Type: research
Blocked by: None

## Question

Which official Coretax PPh 21 bulk-import XML artifacts and schemas apply to the existing addon populations (permanent and non-permanent employees)? Identify the current templates/converters, required employer/recipient/result fields, schema-version/update signals, validation or error feedback, and how correction/cancellation is represented. Establish whether a supported direct API exists separately from the documented XML upload workflow.

Use current official DJP sources and distinguish facts from unresolved technical details. Do not design or implement the Odoo export.

## Answer

The official artifacts relevant to current PPh 21 support are BPMP for permanent monthly results, BPA1 for a permanent employee's final period, and BP21 for non-permanent employees (with BP21 legally broader than that population). DJP's public XML catalog supplies date-stamped templates/converters; it does not expose a stable semantic schema version or complete machine-readable field schema. XML import and issuance are separate Coretax actions; corrections and cancellations exist in eBupot, but the reviewed public material does not establish XML payload support for those actions. No public direct taxpayer API contract was found; DJP separately documents a Coretax-connected PJAP route. See the [cited research report](../research/02-coretax-xml.md) for required-field evidence and unresolved details.
