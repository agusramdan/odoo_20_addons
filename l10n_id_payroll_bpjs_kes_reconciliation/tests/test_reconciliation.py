from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import Command
from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import new_test_user


class TestBpjsKesBillReconciliation(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_bpjs_kes_reconciliation."
        "group_bpjs_kes_bill_reconciliation_user",
    )

    def _confirmed_payslip(
        self,
        name,
        *,
        confirm=True,
        family_count=0,
        adjustments=(),
        period_start=date(2026, 12, 1),
    ):
        month = period_start
        end = month + relativedelta(months=1, days=-1)
        idr = self.env.ref("base.IDR")
        idr.active = True
        company = self.env["res.company"].create(
            {"name": f"{name} Company", "currency_id": idr.id}
        )
        location = self.env["hr.work.location"].with_company(company).create(
            {"name": f"{name} Workplace", "company_id": company.id}
        )
        employee = self.env["hr.employee"].with_company(company).create(
            {"name": f"{name} Employee", "company_id": company.id}
        )
        employee.version_id.write(
            {
                "contract_date_start": month,
                "wage": 8_000_000,
                "work_location_id": location.id,
            }
        )
        employee.version_id.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": month,
                "date_end": end,
            }
        )
        self.env["l10n.id.bpjs.kes.participation"].with_company(company).create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "status": "applicable",
                "date_start": month,
                "date_end": end,
            }
        )
        if family_count:
            self.env["l10n.id.bpjs.kes.additional.family"].with_company(company).create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "additional_family_count": family_count,
                    "written_authorization_on_file": True,
                    "date_start": month,
                    "date_end": end,
                }
            )
        self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company).create(
            {
                "company_id": company.id,
                "floor_type": "regional",
                "date_start": month,
                "date_end": end,
            }
        )
        adjustment_rule_ids = {
            "employee": "salary_rule_adjustment_employee",
            "employer": "salary_rule_adjustment_employer",
            "additional_family_employee": (
                "salary_rule_adjustment_additional_family_employee"
            ),
        }
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": f"{name} Structure",
                "rule_ids": [
                    Command.set(
                        [
                            self.env.ref(
                                "l10n_id_payroll_bpjs_kes.salary_rule_standard_employee"
                            ).id,
                            self.env.ref(
                                "l10n_id_payroll_bpjs_kes.salary_rule_standard_employer"
                            ).id,
                            *(
                                [
                                    self.env.ref(
                                        "l10n_id_payroll_bpjs_kes."
                                        "salary_rule_additional_family_employee"
                                    ).id
                                ]
                                if family_count
                                else []
                            ),
                            *[
                                self.env.ref(
                                    "l10n_id_payroll_bpjs_kes."
                                    f"{adjustment_rule_ids[adjustment['share']]}"
                                ).id
                                for adjustment in adjustments
                            ],
                        ]
                    )
                ],
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": employee.version_id.id,
                "struct_id": structure.id,
                "date_from": month,
                "date_to": end,
            }
        )
        if adjustments:
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
                [{**adjustment, "payslip_id": payslip.id} for adjustment in adjustments]
            )
        payslip.compute_sheet()
        if confirm:
            payslip.action_payslip_done()
        return company, payslip

    def test_bill_reconciliation_snapshots_only_finalized_monthly_results(self):
        company, confirmed = self._confirmed_payslip("Bill Source")
        _, draft = self._confirmed_payslip("Draft Source", confirm=False)
        self.assertEqual(confirmed.state, "done")
        self.assertEqual(draft.state, "verify")
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-001",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-001",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )

        self.assertEqual(reconciliation.source_payslip_count, 1)
        self.assertEqual(reconciliation.employee_amount, 80_000)
        self.assertEqual(reconciliation.employer_amount, 320_000)
        self.assertEqual(reconciliation.additional_family_amount, 0)
        self.assertEqual(reconciliation.expected_total, 400_000)
        self.assertEqual(reconciliation.variance_amount, 0)

    def test_batch_bill_reconciliation_keeps_each_account_month_snapshot(self):
        company, _ = self._confirmed_payslip("Batch Source")
        reconciliations = self.env[
            "l10n.id.bpjs.kes.bill.reconciliation"
        ].create(
            [
                {
                    "employer_account": account,
                    "employer_account_verified": True,
                    "account_evidence": "Matched to the agency account statement.",
                    "company_ids": [Command.set([company.id])],
                    "contribution_month": date(2026, 12, 1),
                    "bill_reference": reference,
                    "bill_date": date(2026, 12, 10),
                    "bill_amount": 400_000,
                }
                for account, reference in (
                    ("JKN-ACCT-BATCH-1", "TAG-BATCH-001"),
                    ("JKN-ACCT-BATCH-2", "TAG-BATCH-002"),
                )
            ]
        )

        self.assertEqual(len(reconciliations), 2)
        self.assertEqual(reconciliations.mapped("employee_amount"), [80_000, 80_000])
        self.assertEqual(reconciliations.mapped("expected_total"), [400_000, 400_000])

    def test_bill_reconciliation_keeps_signed_adjustments_separate(self):
        company, _ = self._confirmed_payslip(
            "Adjustment Source",
            adjustments=(
                {
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Correct the November employee contribution.",
                },
                {
                    "share": "employer",
                    "amount": -5_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the November employer overcharge.",
                },
            ),
        )
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-002",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-002",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 410_000,
                "variance_reason": (
                    "Agency bill includes a five-thousand rupiah difference."
                ),
                "resolution_status": "open",
            }
        )

        self.assertEqual(reconciliation.employee_amount, 80_000)
        self.assertEqual(reconciliation.employer_amount, 320_000)
        self.assertEqual(reconciliation.adjustment_amount, 5_000)
        self.assertEqual(reconciliation.reversal_amount, 0)
        self.assertEqual(reconciliation.expected_total, 405_000)
        self.assertEqual(reconciliation.variance_amount, 5_000)

    def test_bill_reconciliation_keeps_additional_family_share_separate(self):
        company, _ = self._confirmed_payslip(
            "Additional Family Source", family_count=1
        )
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-003",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-003",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 480_000,
            }
        )

        self.assertEqual(reconciliation.employee_amount, 80_000)
        self.assertEqual(reconciliation.employer_amount, 320_000)
        self.assertEqual(reconciliation.additional_family_amount, 80_000)
        self.assertEqual(reconciliation.expected_total, 480_000)
        self.assertEqual(reconciliation.variance_amount, 0)

    def test_bill_reconciliation_keeps_refund_reversals_separate(self):
        company, original = self._confirmed_payslip(
            "Reversal Source",
            period_start=date(2026, 12, 1),
            adjustments=(
                {
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Correct the November employee contribution.",
                },
            ),
        )
        original.refund_sheet()
        refund = original.refunded_id
        refund.write({"l10n_id_bpjs_kes_reporting_month": date(2027, 1, 1)})
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-004",
                "employer_account_verified": True,
                "account_evidence": "Verified against the January agency statement.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2027, 1, 1),
                "bill_reference": "TAG-JAN-004",
                "bill_date": date(2027, 1, 10),
                "bill_amount": 0,
                "variance_reason": (
                    "Refund reversal is not present on the agency statement."
                ),
                "resolution_status": "open",
            }
        )

        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.state, "done")
        self.assertEqual(reconciliation.employee_amount, 0)
        self.assertEqual(reconciliation.employer_amount, 0)
        self.assertEqual(reconciliation.adjustment_amount, 0)
        self.assertEqual(reconciliation.reversal_amount, -410_000)
        self.assertEqual(reconciliation.expected_total, -410_000)
        self.assertEqual(reconciliation.variance_amount, 410_000)

    def test_variance_requires_reason_and_evidence_to_resolve(self):
        company, _ = self._confirmed_payslip("Variance Source")
        model = self.env["l10n.id.bpjs.kes.bill.reconciliation"]
        values = {
            "employer_account": "JKN-ACCT-005",
            "employer_account_verified": True,
            "account_evidence": "Verified against the December agency bill.",
            "company_ids": [Command.set([company.id])],
            "contribution_month": date(2026, 12, 1),
            "bill_reference": "TAG-DEC-005",
            "bill_date": date(2026, 12, 10),
            "bill_amount": 450_000,
        }
        with self.assertRaises(ValidationError):
            model.create(values)
        reconciliation = model.create(
            {
                **values,
                "variance_reason": "Agency added a manual late fee.",
                "resolution_status": "open",
            }
        )

        self.assertEqual(reconciliation.variance_amount, 50_000)
        self.assertEqual(reconciliation.resolution_status, "open")
        with self.assertRaises(ValidationError):
            reconciliation.write({"resolution_status": "resolved"})
        reconciliation.write(
            {
                "resolution_status": "resolved",
                "resolution_note": "Agency confirmed the fee on the bill detail.",
            }
        )
        self.assertEqual(reconciliation.resolution_status, "resolved")

    def test_manual_payment_requires_receipt_details_before_paid_status(self):
        company, _ = self._confirmed_payslip("Manual Payment Source")
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-006",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-006",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )
        with self.assertRaises(ValidationError):
            reconciliation.action_record_payment()

        receipt = "UkVDRUlQVC1EQVRB"
        reconciliation.write(
            {
                "payment_date": date(2026, 12, 12),
                "payment_channel": "Bank transfer",
                "payment_reference": "TRX-006",
                "payment_receipt": receipt,
                "payment_receipt_filename": "bpjs-december-receipt.pdf",
            }
        )
        reconciliation.action_record_payment()

        self.assertEqual(reconciliation.payment_status, "paid")
        self.assertEqual(reconciliation.payment_date, date(2026, 12, 12))
        self.assertEqual(reconciliation.payment_channel, "Bank transfer")
        self.assertEqual(reconciliation.payment_reference, "TRX-006")
        self.assertTrue(reconciliation.payment_receipt)
        self.assertEqual(
            reconciliation.payment_receipt_filename, "bpjs-december-receipt.pdf"
        )

    def test_create_cannot_apply_paid_payment_status_from_context_defaults(self):
        company, _ = self._confirmed_payslip("Context Payment Source")
        model = self.env["l10n.id.bpjs.kes.bill.reconciliation"].with_context(
            default_payment_status="paid",
            default_payment_date=date(2026, 12, 12),
            default_payment_channel="Bank transfer",
            default_payment_reference="TRX-CONTEXT",
            default_payment_receipt="UkVDRUlQVC1EQVRB",
            default_payment_receipt_filename="context-receipt.pdf",
        )
        with self.assertRaises(ValidationError):
            model.create(
                {
                    "employer_account": "JKN-ACCT-CONTEXT",
                    "employer_account_verified": True,
                    "account_evidence": "Verified against the December agency bill.",
                    "company_ids": [Command.set([company.id])],
                    "contribution_month": date(2026, 12, 1),
                    "bill_reference": "TAG-DEC-CONTEXT",
                    "bill_date": date(2026, 12, 10),
                    "bill_amount": 400_000,
                }
            )

    def test_bill_and_payment_changes_create_immutable_user_time_history(self):
        company, _ = self._confirmed_payslip("Audit Source")
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-007",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-007",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )
        first_history = reconciliation.history_ids[-1]
        reconciliation.write({"bill_reference": "TAG-DEC-007-CORRECTED"})

        self.assertEqual(len(reconciliation.history_ids), 2)
        self.assertEqual(first_history.bill_reference, "TAG-DEC-007")
        self.assertEqual(
            reconciliation.history_ids[-1].bill_reference, "TAG-DEC-007-CORRECTED"
        )
        reconciliation.write(
            {
                "payment_date": date(2026, 12, 12),
                "payment_channel": "Bank transfer",
                "payment_reference": "TRX-007",
                "payment_receipt": "UkVDRUlQVC1EQVRB",
                "payment_receipt_filename": "bpjs-december-receipt.pdf",
            }
        )
        reconciliation.action_record_payment()

        self.assertEqual(len(reconciliation.history_ids), 4)
        self.assertEqual(reconciliation.history_ids[-1].payment_status, "paid")
        self.assertEqual(reconciliation.history_ids[-1].payment_reference, "TRX-007")
        self.assertTrue(reconciliation.history_ids[-1].payment_receipt)
        self.assertEqual(
            reconciliation.history_ids[-1].create_uid, self.env.user
        )
        self.assertTrue(reconciliation.history_ids[-1].create_date)
        with self.assertRaises(UserError):
            first_history.sudo().write({"bill_reference": "FORGED"})
        with self.assertRaises(UserError):
            first_history.sudo().unlink()

    def test_reconciliation_role_uses_scoped_totals_without_payroll_access(self):
        company, payslip = self._confirmed_payslip("Scoped Role Source")
        user = new_test_user(
            self.env,
            login="bpjs_bill_reconciliation_user",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_bpjs_kes_reconciliation."
                "group_bpjs_kes_bill_reconciliation_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        model = (
            self.env["l10n.id.bpjs.kes.bill.reconciliation"]
            .with_user(user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        reconciliation = model.create(
            {
                "employer_account": "JKN-ACCT-008",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-008",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )

        self.assertFalse(user.has_group("payroll.group_payroll_user"))
        self.assertEqual(reconciliation.employee_amount, 80_000)
        self.assertEqual(reconciliation.employer_amount, 320_000)
        with self.assertRaises(AccessError):
            payslip.with_user(user).check_access("read")
        other_company = self.env["res.company"].create(
            {
                "name": "Out of Scope BPJS Company",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )
        with self.assertRaises((AccessError, ValidationError)):
            model.create(
                {
                    "employer_account": "JKN-ACCT-009",
                    "employer_account_verified": True,
                    "account_evidence": "Verified by the agency account owner.",
                    "company_ids": [Command.set([other_company.id])],
                    "contribution_month": date(2026, 12, 1),
                    "bill_reference": "TAG-DEC-009",
                    "bill_date": date(2026, 12, 10),
                    "bill_amount": 0,
                }
            )

    def test_source_snapshot_and_account_scope_cannot_be_changed_by_write(self):
        company, _ = self._confirmed_payslip("Immutable Source Snapshot")
        reconciliation = self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
            {
                "employer_account": "JKN-ACCT-010",
                "employer_account_verified": True,
                "account_evidence": "Verified against the December agency bill.",
                "company_ids": [Command.set([company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-010",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )

        with self.assertRaises(ValidationError):
            reconciliation.write(
                {
                    "employee_amount": 100_000,
                    "variance_reason": "Attempted direct total change.",
                    "resolution_status": "open",
                }
            )
        with self.assertRaises(ValidationError):
            reconciliation.write({"employer_account": "JKN-ACCT-OTHER"})
        with self.assertRaises(ValidationError):
            reconciliation.write({"payment_status": "paid"})
        self.assertEqual(reconciliation.employee_amount, 80_000)
        self.assertEqual(reconciliation.employer_account, "JKN-ACCT-010")
        self.assertEqual(reconciliation.payment_status, "unpaid")

    def test_employer_account_requires_explicit_verification_evidence(self):
        company, _ = self._confirmed_payslip("Unverified Account Source")
        with self.assertRaises(ValidationError):
            self.env["l10n.id.bpjs.kes.bill.reconciliation"].create(
                {
                    "employer_account": "JKN-ACCT-012",
                    "account_evidence": (
                        "Account number copied from an unverified email."
                    ),
                    "company_ids": [Command.set([company.id])],
                    "contribution_month": date(2026, 12, 1),
                    "bill_reference": "TAG-DEC-012",
                    "bill_date": date(2026, 12, 10),
                    "bill_amount": 400_000,
                }
            )

    def test_reconciliation_requires_access_to_every_mapped_company(self):
        company, _ = self._confirmed_payslip("Multi Company Scope Source")
        other_company = self.env["res.company"].create(
            {
                "name": "Second BPJS Account Company",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )
        reconciliation = self.env[
            "l10n.id.bpjs.kes.bill.reconciliation"
        ].create(
            {
                "employer_account": "JKN-ACCT-011",
                "employer_account_verified": True,
                "account_evidence": "Agency profile confirms the two mapped companies.",
                "company_ids": [Command.set([company.id, other_company.id])],
                "contribution_month": date(2026, 12, 1),
                "bill_reference": "TAG-DEC-011",
                "bill_date": date(2026, 12, 10),
                "bill_amount": 400_000,
            }
        )
        user = new_test_user(
            self.env,
            login="bpjs_single_company_reconciliation_user",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_bpjs_kes_reconciliation."
                "group_bpjs_kes_bill_reconciliation_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        model = (
            self.env["l10n.id.bpjs.kes.bill.reconciliation"]
            .with_user(user)
            .with_context(allowed_company_ids=[company.id])
        )

        self.assertFalse(model.search([("id", "=", reconciliation.id)]))
        history = self.env[
            "l10n.id.bpjs.kes.bill.reconciliation.history"
        ].with_user(user)
        self.assertFalse(
            history.search([("reconciliation_id", "=", reconciliation.id)])
        )
