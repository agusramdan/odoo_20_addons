from datetime import date
from uuid import uuid4

from dateutil.relativedelta import relativedelta
from odoo import Command
from odoo.addons.base.tests.common import BaseCommon
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import new_test_user


class TestBpjsKetBillReconciliation(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "hr.group_hr_user",
        "payroll.group_payroll_user",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_bpjs_ket_reconciliation."
        "group_bpjs_ket_bill_reconciliation_user",
    )

    def _make_payslip(
        self, *, month=date(2026, 12, 1), company=None, confirm=True, adjustments=()
    ):
        month_end = month + relativedelta(months=1, days=-1)
        if not company:
            idr = self.env.ref("base.IDR")
            idr.sudo().active = True
            company = self.env["res.company"].sudo().create(
                {
                    "name": f"BPJS Ketenagakerjaan Bill {uuid4().hex}",
                    "currency_id": idr.id,
                }
            )
        employee = self.env["hr.employee"].with_company(company).create(
            {
                "name": "Reconciliation Source Employee",
                "company_id": company.id,
            }
        )
        version = employee.version_id
        version.write({"contract_date_start": month, "wage": 10_000_000})
        version.l10n_id_bpjs_ket_no_fixed_allowances_confirmed = True
        version.l10n_id_bpjs_ket_wage_reviewed = True
        participation_model = self.env[
            "l10n.id.bpjs.ket.participation"
        ].with_company(company)
        for program in ("jht", "jkk", "jkm", "jp"):
            participation_model.create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "program": program,
                    "status": "applicable",
                    "date_start": month,
                    "date_end": month_end,
                }
            )
        self.env["l10n.id.bpjs.ket.risk.class"].with_company(company).create(
            {
                "company_id": company.id,
                "risk_class": "2",
                "date_start": month,
                "date_end": month_end,
            }
        )
        rules = [
            self.env.ref(f"l10n_id_payroll_bpjs_ket.salary_rule_{name}")
            for name in (
                "jht_employee",
                "jht_employer",
                "jkk_employer",
                "jkm_employer",
                "jp_employee",
                "jp_employer",
            )
        ]
        adjustment_rules = {
            ("jht", "employee"): "jht_employee_adjustment",
            ("jht", "employer"): "jht_employer_adjustment",
            ("jkk", "employer"): "jkk_employer_adjustment",
            ("jkm", "employer"): "jkm_employer_adjustment",
            ("jp", "employee"): "jp_employee_adjustment",
            ("jp", "employer"): "jp_employer_adjustment",
        }
        rules.extend(
            self.env.ref(
                "l10n_id_payroll_bpjs_ket.salary_rule_"
                f"{adjustment_rules[(item['program'], item['share'])]}"
            )
            for item in adjustments
        )
        structure = self.env["payroll.structure"].with_company(company).create(
            {
                "name": "BPJS Ketenagakerjaan Bill Reconciliation",
                "rule_ids": [Command.set([rule.id for rule in rules])],
            }
        )
        payslip = self.env["payroll.payslip"].with_company(company).create(
            {
                "employee_id": employee.id,
                "contract_id": version.id,
                "struct_id": structure.id,
                "date_from": month,
                "date_to": month_end,
            }
        )
        if adjustments:
            self.env["l10n.id.bpjs.ket.contribution.adjustment"].with_company(
                company
            ).create(
                [
                    {**adjustment, "payslip_id": payslip.id}
                    for adjustment in adjustments
                ]
            )
        if confirm:
            payslip.action_payslip_done()
        return company, payslip

    def _bill_values(self, company, **values):
        return {
            "company_id": company.id,
            "npp": "00AB123",
            "division": "003",
            "npp_verified": True,
            "npp_evidence": "Verified against the agency contribution statement.",
            "contribution_month": date(2026, 12, 1),
            "bill_reference": "KET-DEC-001",
            "bill_date": date(2026, 12, 10),
            "bill_amount": 954_000,
            **values,
        }

    def test_reconciliation_captures_finalized_components_for_unit_and_month(self):
        company, confirmed = self._make_payslip()
        _, draft = self._make_payslip(
            company=company, month=date(2027, 1, 1), confirm=False
        )

        reconciliation = self.env[
            "l10n.id.bpjs.ket.bill.reconciliation"
        ].create(self._bill_values(company))

        self.assertEqual(confirmed.state, "done")
        self.assertEqual(draft.state, "draft")
        self.assertEqual(reconciliation.source_payslip_count, 1)
        self.assertEqual(reconciliation.jht_employee_amount, 200_000)
        self.assertEqual(reconciliation.jht_employer_amount, 370_000)
        self.assertEqual(reconciliation.jkk_employer_amount, 54_000)
        self.assertEqual(reconciliation.jkm_employer_amount, 30_000)
        self.assertEqual(reconciliation.jp_employee_amount, 100_000)
        self.assertEqual(reconciliation.jp_employer_amount, 200_000)
        self.assertEqual(reconciliation.expected_total, 954_000)
        self.assertEqual(reconciliation.variance_amount, 0)
        self.assertEqual(len(reconciliation.source_line_ids), 6)

    def test_adjustments_and_refunds_are_signed_and_separately_inspectable(self):
        company, _ = self._make_payslip(month=date(2026, 3, 1))
        _, adjusted_payslip = self._make_payslip(
            company=company,
            month=date(2026, 4, 1),
            adjustments=(
                {
                    "program": "jht",
                    "share": "employee",
                    "amount": 12_000,
                    "contribution_month": date(2026, 3, 1),
                    "reason": "Correct the March employee JHT amount.",
                },
            ),
        )
        adjusted_payslip.refund_sheet()
        adjustment_refund = adjusted_payslip.refunded_id

        reconciliation = self.env[
            "l10n.id.bpjs.ket.bill.reconciliation"
        ].create(
            self._bill_values(
                company,
                contribution_month=date(2026, 3, 1),
                bill_reference="KET-MAR-REVERSAL",
                bill_date=date(2026, 4, 10),
                bill_amount=954_000,
            )
        )

        self.assertEqual(adjustment_refund.state, "done")
        self.assertEqual(reconciliation.jht_employee_amount, 200_000)
        self.assertEqual(reconciliation.adjustment_amount, 12_000)
        self.assertEqual(reconciliation.reversal_amount, -12_000)
        self.assertEqual(reconciliation.expected_total, 954_000)
        self.assertEqual(reconciliation.source_payslip_count, 3)
        self.assertEqual(
            reconciliation.source_line_ids.mapped("source_kind").count("component"), 6
        )
        self.assertEqual(
            reconciliation.source_line_ids.mapped("source_kind").count("adjustment"),
            1,
        )
        self.assertEqual(
            reconciliation.source_line_ids.mapped("source_kind").count("reversal"), 1
        )
        self.assertEqual(
            reconciliation.source_line_ids.filtered(
                lambda line: line.source_kind == "adjustment"
            ).reason,
            "Correct the March employee JHT amount.",
        )

    def test_full_refund_reverses_only_the_original_finalized_components(self):
        company, original = self._make_payslip(month=date(2026, 3, 1))
        original.refund_sheet()
        refund = original.refunded_id

        reconciliation = self.env[
            "l10n.id.bpjs.ket.bill.reconciliation"
        ].create(
            self._bill_values(
                company,
                contribution_month=date(2026, 3, 1),
                bill_reference="KET-MAR-REFUNDED",
                bill_date=date(2026, 4, 10),
                bill_amount=0,
            )
        )

        self.assertEqual(refund.state, "done")
        self.assertEqual(reconciliation.expected_total, 0)
        self.assertEqual(reconciliation.reversal_amount, -954_000)
        self.assertEqual(
            reconciliation.source_line_ids.mapped("source_kind").count("component"),
            6,
        )
        self.assertEqual(
            reconciliation.source_line_ids.mapped("source_kind").count("reversal"), 6
        )

    def test_reporting_unit_and_source_month_are_required_and_unique(self):
        company, _ = self._make_payslip()
        model = self.env["l10n.id.bpjs.ket.bill.reconciliation"]
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.create(self._bill_values(company, npp_verified=False))
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.create(
                self._bill_values(
                    company,
                    bill_reference=" ",
                )
            )
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.create(self._bill_values(company, bill_amount=-1))
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.with_context(
                default_payment_status="paid",
                default_payment_date=date(2026, 12, 12),
                default_payment_channel="Bank transfer",
                default_payment_reference="FORGED-DEFAULT",
                default_payment_receipt="cGF5bWVudCByZWNlaXB0",
            ).create(self._bill_values(company))
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.create(
                self._bill_values(company, contribution_month=date(2026, 12, 2))
            )
        model.create(self._bill_values(company))
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            model.create(
                self._bill_values(
                    company,
                    npp="OTHER-NPP",
                    division="009",
                    bill_reference="SECOND-UNIT",
                )
            )

    def test_variance_resolution_and_manual_payment_history_are_immutable(self):
        company, _ = self._make_payslip()
        reconciliation = self.env[
            "l10n.id.bpjs.ket.bill.reconciliation"
        ].create(
            self._bill_values(
                company,
                bill_reference="KET-DEC-VARIANCE",
                bill_amount=959_000,
                variance_reason=(
                    "The agency bill includes a five-thousand rupiah difference."
                ),
                resolution_status="open",
            )
        )
        first_history = reconciliation.history_ids[-1]
        reconciliation.write(
            {
                "npp": "00AB123",
                "division": "004",
                "npp_evidence": (
                    "Confirmed the payroll population against agency division 004."
                ),
            }
        )
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            reconciliation.write(
                {
                    "resolution_status": "resolved",
                    "resolution_note": "",
                }
            )
        reconciliation.write(
            {
                "resolution_status": "resolved",
                "resolution_note": (
                    "Agency corrected the bill by reference KET-DEC-VARIANCE."
                ),
            }
        )
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            reconciliation.write({"jht_employee_amount": 1})
        with self.cr.savepoint(), self.assertRaises(ValidationError):
            self.env["l10n.id.bpjs.ket.bill.reconciliation"].create(
                self._bill_values(
                    company,
                    bill_reference="FORGED-SOURCE",
                    jht_employee_amount=1,
                )
            )

        with self.cr.savepoint(), self.assertRaises(ValidationError):
            reconciliation.write({"payment_status": "paid"})
        reconciliation.write(
            {
                "payment_date": date(2026, 12, 12),
                "payment_channel": "Bank transfer outside Odoo",
                "payment_reference": "BANK-REF-1212",
                "payment_receipt": "cGF5bWVudCByZWNlaXB0",
                "payment_receipt_filename": "receipt.txt",
            }
        )
        reconciliation.action_record_payment()

        self.assertEqual(reconciliation.variance_amount, 5_000)
        self.assertEqual(reconciliation.resolution_status, "resolved")
        self.assertEqual(reconciliation.payment_status, "paid")
        self.assertEqual(
            reconciliation.history_ids[-1].payment_reference, "BANK-REF-1212"
        )
        self.assertEqual(reconciliation.history_ids[-1].recorded_by_id, self.env.user)
        self.assertTrue(reconciliation.history_ids[-1].recorded_at)
        self.assertEqual(len(reconciliation.history_ids), 5)
        self.assertEqual(reconciliation.history_ids[-1].division, "004")
        with self.assertRaises(UserError):
            first_history.sudo().write({"bill_reference": "FORGED"})
        with self.assertRaises(UserError):
            first_history.sudo().unlink()
        with self.cr.savepoint(), self.assertRaises(UserError):
            reconciliation.write({"payment_reference": "REPLACED"})
        with self.cr.savepoint(), self.assertRaises(UserError):
            reconciliation.write({"bill_amount": 960_000})

    def test_reconciliation_role_can_read_aggregate_without_payroll_access(self):
        company, payslip = self._make_payslip()
        user = new_test_user(
            self.env,
            login=f"ket_reconciliation_{uuid4().hex}",
            groups=(
                "base.group_user,"
                "l10n_id_payroll_bpjs_ket_reconciliation."
                "group_bpjs_ket_bill_reconciliation_user"
            ),
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        reconciliation_model = (
            self.env["l10n.id.bpjs.ket.bill.reconciliation"]
            .with_user(user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        reconciliation = reconciliation_model.create(self._bill_values(company))

        self.assertFalse(user.has_group("payroll.group_payroll_user"))
        self.assertEqual(reconciliation.jht_employee_amount, 200_000)
        self.assertEqual(len(reconciliation.source_line_ids), 6)
        self.assertEqual(reconciliation.history_ids[-1].recorded_by_id, user)
        with self.assertRaises(AccessError):
            payslip.with_user(user).check_access("read")

        other_company = self.env["res.company"].sudo().create(
            {
                "name": f"Out of Scope BPJS Company {uuid4().hex}",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )
        with self.cr.savepoint(), self.assertRaises(AccessError):
            reconciliation_model.create(self._bill_values(other_company))
