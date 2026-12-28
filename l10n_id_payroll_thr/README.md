# Indonesian Payroll: THR Keagamaan

This Community addon depends only on `l10n_id_payroll`. Its first workflow creates a separate payslip for one company holiday occurrence and a monthly-paid worker with at least 12 completed service months. The calculation uses an HR-reviewed monthly wage basis and effective THR employer policy, accepts IDR companies only, and freezes its source values and result when the payslip is confirmed.

Create a dedicated `payroll.structure` containing the installed **THR Keagamaan** salary rule, then choose that structure on the THR payslip. Create the holiday occurrence and review the worker's wage basis under Payroll. Select either **Monthly Wages Without Allowances** or **Basic Wages Plus Fixed Allowances**. The second method requires an HR Manager to explicitly map fixed allowance entitlements from the applicable contract version; other salary rules and variable results are not included automatically.

Create an effective-dated THR employer policy for each applicable company or contract period. A statutory-only policy uses a zero full-service policy amount. A more-generous policy records its source type, evidence reference, version, and full-service amount, then receives HR or Payroll review. The payslip uses a contract-specific policy when one applies, otherwise the company policy; missing, unreviewed, or overlapping policies stop calculation.

When the payslip is confirmed, the snapshot stores the wage-basis method, selected contract components and their source values, effective policy details and evidence reference, statutory and policy amounts, formula version, and final result. Later contract and policy edits do not change that snapshot.

The addon does not depend on PPh 21, BPJS, or payroll accounting. Later THR tickets add additional worker categories, eligibility methods, payment tracking, and reconciliation.
