Status: ready-for-agent

# Indonesian Payroll release-readiness implementation

Implement the accepted gaps recorded in the [canonical Indonesian Payroll spec](../indonesian-payroll-salary-configuration/spec.md) and [current-release gap audit](../indonesian-payroll-salary-configuration/current-release-gap-audit.md).

The package supports new databases only. Preserve BPMP, BPA1, and BP21 as target Coretax exports, with independent official-artifact validation before enabling each. Treat 2027 BPJS parameter values and 2027 THR guidance as explicit annual release gates. Later PPh populations, DTP/special facilities, termination settlement, and former-addon database migration are outside this work.

Use the public Odoo Payroll Form/ORM workflow as the highest integration seam. Verify generated XML against the independently reviewed official artifact for each enabled Coretax type; synthetic fixtures do not establish compatibility.
