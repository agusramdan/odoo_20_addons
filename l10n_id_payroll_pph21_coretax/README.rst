Indonesian Payroll - Coretax BPMP
=================================

This optional Community addon depends on l10n_id_payroll_pph21. It makes
no requests to Coretax or PJAP. Import, issuance, correction and cancellation
are manual actions in Coretax.

Release status
--------------

**Production XML generation is blocked.** The
`DJP catalog <https://pajak.go.id/id/kenali-coretax/spt-tahunan/template-xml>`_
lists a BPMP template dated 7 November 2024 and a converter dated 17 April
2025. The official files were unavailable for verification. The test fixture
uses invented XML names and provides no evidence of DJP compatibility.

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
