Indonesian Payroll - Coretax PPh 21 Exports
===========================================

This optional Community addon depends on l10n_id_payroll_pph21. It makes
no requests to Coretax or PJAP. Import, issuance, correction and cancellation
are manual actions in Coretax.

Release status
--------------

**BPMP production XML generation is enabled for one verified official pair.** The
`DJP catalog <https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml>`_
lists a BPMP template dated 7 November 2024 and a converter dated 17 April
2025. This release pins the template ZIP SHA-256
``d4973f18262cef8a0548be1e9b6e7c05fa844ae18360a15c456bc95cd27cbfb3`` and
converter workbook SHA-256
``2170302c6a210a98ef5edacf32c803d3b4c413a8a18a8abcc0c338e6fdd52b09``.
Generation is enabled only for this exact pair.

A system administrator registers the official template ZIP and converter
workbook under Settings / BPMP Template Reviews. Odoo computes and displays
both checksums. The latest registration supersedes older registrations even
while awaiting review. Record Layout Review checks the template row order,
all converter workbook XML paths, and the embedded XSD sequence against the
pinned release, then records the reviewer and time. A changed or unsupported
pair cannot be reviewed for production.

The template sample includes a ``TaxCertificate`` value ``ETC``, while the
converter XSD enumerates ``ECT``. This workflow supports ordinary monthly
records only and writes ``N/A`` for that field. Every generated BPMP XML file
is validated against the converter XSD before the immutable batch is created.
Do not expand certificate support until the official value and converter
validation behavior are reviewed.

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
* Explicitly accept any partial batch, generate the XML and download it from
  BPMP Company Batches. Each batch retains the exact source snapshots, file
  checksum, template identity, template and converter checksums, and
  generation user and time. Verify the file and handle import and issuance
  separately in Coretax.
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

Coretax BP21 non-permanent employee export
==========================================

BP21 generation is enabled for supported non-permanent employee snapshots
from the Community PPh 21 addon. It remains a separate document workflow from
BPMP and BPA1. It does not add DTP/special-facility, other recipient-category,
non-resident, or termination-payment support.

Official BP21 release
---------------------

The `DJP catalog <https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml>`_
lists the BP21 XML template dated 7 November 2024 and the converter workbook
dated 17 April 2025. The verified template ZIP SHA-256 is
``0cda03753cf7c9985358ed68c302e86c53c88a4e7640db55bc8b5504a1aa6f12``; the
converter workbook SHA-256 is
``511bec3d57f61f2273112fdbae66b373be372df12c3ae13146d8373d1ca840cf``.
Generation is enabled only for this exact pair. Review checks the BP21 XML
layout, converter table mappings, and embedded XSD. Any changed or unverified
pair remains blocked.

Tax officer workflow
--------------------

* In PPh 21 / BP21 Export, select an assigned employer, an active paying
  company, and the first day of a tax month. Only confirmed non-permanent
  snapshots with supported monthly or non-monthly PPh 21 results are eligible.
  Monthly payments use BP21 code ``21-100-35``. Daily, weekly, unit, and job
  completion payments use ``21-100-24`` or ``21-100-30`` based on the recorded
  daily gross threshold. Unsupported identities, payment methods, periods,
  source values, or employer/branch identifiers are blocked.
* Enter one reference-document type, number, and date per XML row. These are
  explicit operator inputs because the verified XML layout contains these
  fields; the exporter does not infer a legal document obligation from the
  schema. Review blocked rows and explicitly accept a partial export when
  needed.
* Generate and download the XML from BP21 Export Batches. Each immutable batch
  retains its exact source snapshots, file checksum, template identity and
  checksums, and generation user and time. A later confirmed snapshot can be
  exported into a new batch without changing an earlier file.
* Record Coretax import, issue or rejection outcomes manually. Enter the
  document ID and any correction or cancellation reference on a new manual
  outcome record. Coretax corrections and cancellations remain portal actions;
  Odoo does not submit to Coretax or PJAP.
