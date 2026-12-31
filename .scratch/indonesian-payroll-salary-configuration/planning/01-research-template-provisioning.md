# 01. Research Odoo template provisioning

Type: research
Blocked by: None

## Question

How can an optional addon deliver editable salary-structure and salary-rule
templates while keeping each installed company's structure company-scoped and
safe to customize independently?

## Inspect

- Odoo Payroll data loading and company ownership for `payroll.structure` and
  `payroll.salary.rule`.
- Whether templates should be shared source records copied into a selected
  company, or company-specific records created during an explicit setup flow.
- Multi-company installation and update behavior; avoid overwriting a company
  customization during module upgrade.
- Existing OCA payroll conventions for localized salary-structure templates.

## Output

Recommend a provisioning model and list upgrade, multi-company, and
customization risks. Do not implement it in this research issue.
