# 04. Research BPJS employer administration and exchange channels

Status: resolved
Type: research
Blocked by: None

## Question

For BPJS Kesehatan and BPJS Ketenagakerjaan employer workflows, what official channels and supported data-exchange methods currently cover employer/participant registration, participant changes, wage reporting, contribution bills, payments, and reconciliation? Identify documented file templates, portal workflows, APIs or partner-only interfaces, authorization requirements, and any limits on automation. Separate each BPJS program and distinguish a manual-import/export path from direct submission.

Use current official BPJS sources and report unknowns explicitly. Do not design or implement integrations.

## Answer

Public official material documents interactive employer portals and manual file uploads, not a generally available payroll API. SIPP documents mass worker entry and Excel wage-template upload, finalization, EPS payment codes and payment monitoring; e-Dabu is listed for BPJS Kesehatan but current public upload schemas and payment reconciliation interfaces were not verified. H2H references found are bank/provider or government/agency channels, not employer payroll API contracts. See the [cited research report](../research/04-bpjs-exchange.md) for program-specific flows and unknowns.
