Indonesian Payroll - Coretax PPh 21 Exports
===========================================

This optional Community addon depends on l10n_id_payroll_pph21. It makes
no requests to Coretax or PJAP. Import, issuance, correction and cancellation
are manual actions in Coretax.

Release status
--------------

**BPMP production XML generation remains blocked.** The
`DJP catalog <https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml>`_
lists a BPMP template dated 7 November 2024 and a converter dated 17 April
2025. The official BPMP files were unavailable for verification. The test
fixture uses invented XML names and provides no evidence of DJP compatibility.

A system administrator can register the template XML, its independently
checked SHA-256 and a one-row XML export made with fictitious data in the
current converter under Settings / BPMP Template Reviews. The latest
registration supersedes older registrations even while awaiting review.
Record Layout Review checks structure and records the reviewer and time.
This action cannot establish official compatibility.

Before enabling a release, maintainers must obtain both official artifacts,
verify the catalog dates and files, and compare the converter output with
the template. Review the XML structure, field order, constants, optional
elements, precision, withholding date and encoding against the official
examples. Update the parser and renderer as required. Pin the SHA-256 of
the exact template and the reviewed reference XML with their column mapping
in VERIFIED_LAYOUTS. Include a regression test against that reviewed layout.
Never use the synthetic test pair as release data.

Tax officer workflow
--------------------

* In PPh 21 / Prepare BPMP, select an assigned employer, an active paying
  company and the first day of a tax month. The scope is one company.
  Final periods, non-permanent employees and refunded or cancelled payslips
  are excluded. Only ordinary resident payments with code 21-100-01 and
  no special facility are supported.
* Review the blocked snapshot IDs and reasons. The employee position is
  captured from the contract job at confirmation. Older snapshots without
  this value remain blocked. Use the payroll correction workflow for
  incorrect inputs. A confirmed replacement requires a new batch.
* Once an official layout is available, explicitly accept any partial batch,
  generate the XML and download it from BPMP Company Batches. Verify the
  file and handle the import and issuance separately in Coretax.
* Use Record Manual Coretax Outcome to append the import or rejection result.
  For issuance, correction or cancellation, select the exported snapshot and
  enter the document ID. Record the correction or cancellation reference
  separately. Entries retain the recording user and time.

Coretax BPA1 final-period export
================================

The optional BPA1 extension prepares a one-employee BPA1 row from the
confirmed permanent-employee final reconciliation snapshot. It retains the
exact monthly snapshots and any included prior-employer certificate referenced
by the final snapshot.

Official BPA1 release
---------------------

The DJP catalog lists a BPA1 template and converter workbook dated 7 November
2024. The registered release is pinned to both exact file hashes. Review checks
the template XML structure, the converter's embedded XSD order, and its unique
mapping paths against all 27 BPA1 fields. A changed file pair stays blocked
until its compatibility is checked and added to a release.

Tax officer workflow
--------------------

* In PPh 21 / Prepare BPA1, select a confirmed permanent monthly final-period
  snapshot. Confirm the withholding status, period, second-employer answer,
  gross-up and ordinary tax-certificate status from employer records, and cite
  the review evidence. DTP/ETC layouts are blocked for separate verification.
* Review every source payroll-rule mapping for the employer and company. Each
  confirmed source line must map to a supported BPA1 component with a sign
  choice, or be excluded with a written reason. Missing or unreviewed mappings
  and negative component results block generation. BPA1 amounts come from the
  confirmed source lines; Article 21 tax due comes from the confirmed final
  PPh snapshot.
* Generate and download the XML from BPA1 Export Batches. Each immutable batch
  retains the template identity and hashes, exact source snapshots, resolved
  rule decisions and values, file checksum, generation user and time.
  A corrected payroll snapshot creates a separate batch while preserving the
  earlier file and outcome history.
* Record manual Coretax import, issue, rejection, correction or cancellation
  outcomes on the batch with document and action references. Odoo does not
  submit to Coretax or PJAP.

BPA1 is an individual final-period export. It is not an employer-wide annual
return and does not replace the separate BPMP monthly workflow.
