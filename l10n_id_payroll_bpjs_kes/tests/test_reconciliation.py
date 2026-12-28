from datetime import date

from dateutil.relativedelta import relativedelta

from odoo import Command, fields
from odoo.exceptions import AccessError
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsReconciliationSummary(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def _confirmed_payslip(
        self,
        name,
        wage=8_000_000,
        *,
        period_start=date(2026, 12, 1),
        adjustments=(),
        family_count=0,
        confirm=True,
    ):
        period_end = period_start + relativedelta(months=1, days=-1)
        idr = self.env.ref("base.IDR")
        idr.active = True
        company = self.env["res.company"].create(
            {
                "name": f"{name} Company",
                "currency_id": idr.id,
            }
        )
        location = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Workplace",
                    "company_id": company.id,
                }
            )
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Employee",
                    "company_id": company.id,
                }
            )
        )
        version = employee.version_id
        version.write(
            {
                "contract_date_start": period_start,
                "wage": wage,
                "work_location_id": location.id,
            }
        )
        version.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.payroll.minimum.wage"].with_company(company).create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 5_000_000,
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        self.env["l10n.id.bpjs.kes.participation"].with_company(company).create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "status": "applicable",
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        if family_count:
            self.env["l10n.id.bpjs.kes.additional.family"].with_company(company).create(
                {
                    "employee_id": employee.id,
                    "company_id": company.id,
                    "additional_family_count": family_count,
                    "written_authorization_on_file": True,
                    "date_start": period_start,
                    "date_end": period_end,
                }
            )
        self.env["l10n.id.bpjs.kes.floor.policy"].with_company(company).create(
            {
                "company_id": company.id,
                "floor_type": "regional",
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        adjustment_rule_ids = {
            "employee": "salary_rule_adjustment_employee",
            "employer": "salary_rule_adjustment_employer",
            "additional_family_em"
            "ployee": "salary_rule_adjustment_additional_family_employee",
        }
        structure = (
            self.env["payroll.structure"]
            .with_company(company)
            .create(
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
                                            "l10n_id_payroll_bpjs_kes.salary_rule_additional_family_employee"
                                        ).id
                                    ]
                                    if family_count
                                    else []
                                ),
                                *[
                                    self.env.ref(
                                        f"l10n_id_payroll_bpjs_kes.{adjustment_rule_ids[adjustment['share']]}"
                                    ).id
                                    for adjustment in adjustments
                                ],
                            ]
                        )
                    ],
                }
            )
        )
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": version.id,
                    "struct_id": structure.id,
                    "date_from": period_start,
                    "date_to": period_end,
                }
            )
        )
        if adjustments:
            self.env["l10n.id.bpjs.kes.contribution.adjustment"].create(
                [{**adjustment, "payslip_id": payslip.id} for adjustment in adjustments]
            )
        payslip.compute_sheet()
        if confirm:
            payslip.action_payslip_done()
        return company, employee, payslip

    def _report_values(self, company, reporting_month, user=None):
        Wizard = (
            self.env["l10n.id.bpjs.kes.reconciliation.wizard"]
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        Report = (
            self.env["report.l10n_id_payroll_bpjs_kes.bpjs_recon_summary"]
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        if user:
            Wizard = Wizard.with_user(user)
            Report = Report.with_user(user)
        wizard = Wizard.create(
            {
                "company_id": company.id,
                "reporting_month": reporting_month,
            }
        )
        self.assertEqual(wizard.action_print()["type"], "ir.actions.report")
        return Report._get_report_values(wizard.ids)

    def _additional_confirmed_payslip(
        self,
        company,
        structure,
        name,
        department=None,
        confirm=True,
    ):
        period_start = date(2026, 12, 1)
        period_end = date(2026, 12, 31)
        location = self.env["hr.work.location"].search(
            [
                ("company_id", "=", company.id),
            ],
            limit=1,
        )
        employee = (
            self.env["hr.employee"]
            .with_company(company)
            .create(
                {
                    "name": f"{name} Employee",
                    "company_id": company.id,
                    "department_id": department.id if department else False,
                }
            )
        )
        employee.version_id.write(
            {
                "contract_date_start": period_start,
                "wage": 8_000_000,
                "work_location_id": location.id,
            }
        )
        employee.version_id.l10n_id_bpjs_kes_wage_reviewed = True
        self.env["l10n.id.bpjs.kes.participation"].with_company(company).create(
            {
                "employee_id": employee.id,
                "company_id": company.id,
                "status": "applicable",
                "date_start": period_start,
                "date_end": period_end,
            }
        )
        payslip = (
            self.env["payroll.payslip"]
            .with_company(company)
            .create(
                {
                    "employee_id": employee.id,
                    "contract_id": employee.version_id.id,
                    "struct_id": structure.id,
                    "date_from": period_start,
                    "date_to": period_end,
                }
            )
        )
        payslip.compute_sheet()
        if confirm:
            payslip.action_payslip_done()
        return employee, payslip

    def _add_february_parameters(self):
        self.env["l10n.id.bpjs.kes.parameter"].create(
            {
                "date_start": date(2026, 2, 1),
                "date_end": date(2026, 2, 28),
                "employee_rate": 1.0,
                "employer_rate": 4.0,
                "additional_family_rate": 1.0,
                "wage_ceiling": 12_000_000,
                "cha"
                "nge"
                "_re"
                "aso"
                "n": "Provide statutory values for the February reconciliation test.",
            }
        )

    def test_reconciliation_reports_employee_deduction_and_employer_cost_as_due(self):
        company, employee, payslip = self._confirmed_payslip("Reconciliation Signs")
        self.assertEqual(payslip.state, "done")
        self.assertEqual(
            {
                line.l10n_id_bpjs_kes_result_kind: line.total
                for line in payslip.line_ids.filtered("l10n_id_bpjs_kes_result_kind")
            },
            {"standard_employee": -80_000, "standard_employer": 320_000},
        )
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        self.env.invalidate_all()
        self.assertEqual(payslip.l10n_id_bpjs_kes_reporting_month, date(2026, 12, 1))
        officer_slips = (
            self.env["payroll.payslip"]
            .with_user(user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        stored = officer_slips.browse(payslip.id)
        self.assertEqual(
            (
                stored.company_id.id,
                stored.state,
                stored.date_from,
                stored.l10n_id_bpjs_kes_reporting_month,
            ),
            (company.id, "done", date(2026, 12, 1), date(2026, 12, 1)),
        )
        reporting_month = date(2026, 12, 1)
        report_month_domain = fields.Domain(
            "l10n_id_bpjs_kes_reporting_month", "=", reporting_month
        ) | (
            fields.Domain("l10n_id_bpjs_kes_reporting_month", "=", False)
            & fields.Domain("date_from", "=", reporting_month)
        )
        report_domain = (
            fields.Domain("company_id", "=", company.id)
            & fields.Domain("state", "=", "done")
            & report_month_domain
        )
        report_search = officer_slips.search(report_domain)
        self.assertEqual(report_search.ids, [payslip.id], report_search.ids)
        self.assertEqual(
            report_search.mapped("line_ids.l10n_id_bpjs_kes_result_kind"),
            ["standard_employee", "standard_employer"],
        )
        wizard = (
            self.env["l10n.id.bpjs.kes.reconciliation.wizard"]
            .with_user(user)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
            .create(
                {
                    "company_id": company.id,
                    "reporting_month": date(2026, 12, 1),
                }
            )
        )
        action = wizard.action_print()
        self.assertEqual(action["type"], "ir.actions.report", action)

        report = self.env.ref(
            "l10n_id_payroll_bpjs_kes.l10n_id_bpjs_kes_reconciliation_report_action"
        )
        html, _ = (
            self.env["ir.actions.report"]
            .with_user(user)
            .with_company(company)
            ._render_qweb_html(
                report.report_name,
                wizard.ids,
            )
        )
        rendered = html.decode()
        self.assertIn(employee.name, rendered)
        self.assertIn("80000", rendered)
        self.assertIn("320000", rendered)
        self.assertIn("400000", rendered)
        self.assertIn("Partial employee scope", rendered)

    def test_reporting_month_tracks_payslip_period_until_explicitly_overridden(self):
        _, _, payslip = self._confirmed_payslip(
            "Reconciliation Reporting Month Default",
            confirm=False,
        )
        payslip.action_payslip_draft()
        payslip.write(
            {
                "date_from": date(2027, 1, 1),
                "date_to": date(2027, 1, 31),
            }
        )
        self.assertEqual(payslip.l10n_id_bpjs_kes_reporting_month, date(2027, 1, 1))

        payslip.write(
            {
                "date_from": date(2027, 3, 1),
                "date_to": date(2027, 3, 31),
                "l10n_id_bpjs_kes_reporting_month": date(2027, 4, 1),
            }
        )
        self.assertEqual(payslip.l10n_id_bpjs_kes_reporting_month, date(2027, 4, 1))

    def test_reconciliation_reports_signed_adjustments_and_original_month(self):
        company, _, payslip = self._confirmed_payslip(
            "Reconciliation Adjustments",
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
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_adjustment_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 12, 1), user)

        self.assertEqual(payslip.state, "done")
        self.assertEqual(values["totals"]["employee"], 90_000)
        self.assertEqual(values["totals"]["employer"], 315_000)
        self.assertEqual(values["totals"]["net"], 405_000)
        adjustment_rows = [
            row for row in values["rows"] if row["transaction_label"] == "Adjustment"
        ]
        self.assertEqual([row["amount"] for row in adjustment_rows], [10_000, -5_000])
        self.assertEqual(
            [row["original_contribution_month"] for row in adjustment_rows],
            [date(2026, 11, 1), date(2026, 11, 1)],
        )

    def test_reconciliation_reports_additional_family_share(self):
        company, _, _ = self._confirmed_payslip(
            "Reconciliation Additional Family",
            family_count=1,
        )
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_family_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 12, 1), user)

        self.assertEqual(values["totals"]["employee"], 80_000)
        self.assertEqual(values["totals"]["employer"], 320_000)
        self.assertEqual(values["totals"]["additional_family"], 80_000)
        self.assertEqual(values["totals"]["net"], 480_000)

    def test_reconciliation_reports_february_refund_in_selected_march_month(self):
        self._add_february_parameters()
        company, employee, original = self._confirmed_payslip(
            "Reconciliation February Refund",
            period_start=date(2026, 2, 1),
            adjustments=(
                {
                    "share": "employee",
                    "amount": 10_000,
                    "contribution_month": date(2026, 1, 1),
                    "reason": "Reverse the original January employee adjustment.",
                },
            ),
        )
        original.refund_sheet()
        refund = original.refunded_id
        refund.write({"l10n_id_bpjs_kes_reporting_month": date(2026, 3, 1)})
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_refund_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 3, 1), user)

        self.assertEqual(refund.state, "done")
        self.assertTrue(refund.credit_note)
        self.assertEqual(refund.l10n_id_bpjs_kes_reporting_month, date(2026, 3, 1))
        self.assertEqual(values["totals"]["net"], -410_000)
        self.assertEqual(values["totals"]["due"], 0)
        self.assertEqual(values["totals"]["credit"], 410_000)
        self.assertEqual(len(values["rows"]), 3)
        reversal_rows = [
            row for row in values["rows"] if row["transaction_label"] == "Reversal"
        ]
        self.assertEqual(len(reversal_rows), 2)
        self.assertTrue(
            all(row["transaction_label"] == "Reversal" for row in reversal_rows)
        )
        adjustment_reversal = next(
            row
            for row in values["rows"]
            if row["transaction_label"] == "Adjustment reversal"
        )
        self.assertEqual(adjustment_reversal["amount"], -10_000)
        self.assertEqual(
            adjustment_reversal["original_contribution_month"], date(2026, 1, 1)
        )
        self.assertEqual(
            adjustment_reversal["reason"],
            "Reverse the original January employee adjustment.",
        )
        self.assertTrue(
            all(row["reporting_month"] == date(2026, 3, 1) for row in values["rows"])
        )
        self.assertTrue(
            all(
                row["original_contribution_month"] == date(2026, 2, 1)
                for row in reversal_rows
            )
        )
        self.assertTrue(
            all(row["reverses"] == original.number for row in values["rows"])
        )
        self.assertTrue(all(row["employee"] == employee.name for row in values["rows"]))

    def test_reconciliation_reports_backdated_contribution_in_selected_reporting_month(
        self,
    ):
        self._add_february_parameters()
        company, _, payslip = self._confirmed_payslip(
            "Reconciliation Backdated Replacement",
            period_start=date(2026, 2, 1),
        )
        payslip.write({"l10n_id_bpjs_kes_reporting_month": date(2026, 3, 1)})
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_backdated_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 3, 1), user)

        self.assertEqual(values["totals"]["net"], 400_000)
        self.assertTrue(
            all(row["transaction_label"] == "Contribution" for row in values["rows"])
        )
        self.assertTrue(
            all(row["reporting_month"] == date(2026, 3, 1) for row in values["rows"])
        )
        self.assertTrue(
            all(
                row["original_contribution_month"] == date(2026, 2, 1)
                for row in values["rows"]
            )
        )

    def test_reconciliation_shows_net_overpayment_as_credit(self):
        company, _, _ = self._confirmed_payslip(
            "Reconciliation Credit",
            adjustments=(
                {
                    "share": "employee",
                    "amount": -500_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the employee overpayment.",
                },
                {
                    "share": "employer",
                    "amount": -500_000,
                    "contribution_month": date(2026, 11, 1),
                    "reason": "Credit the employer overpayment.",
                },
            ),
        )
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_credit_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 12, 1), user)

        self.assertEqual(values["totals"]["net"], -600_000)
        self.assertEqual(values["totals"]["due"], 0)
        self.assertEqual(values["totals"]["credit"], 600_000)

    def test_reconciliation_respects_accessible_employees_and_manager_company_scope(
        self,
    ):
        company, employee, payslip = self._confirmed_payslip("Reconciliation Access")
        department = (
            self.env["hr.department"]
            .with_company(company)
            .create(
                {
                    "name": "Restricted Reconciliation Department",
                    "company_id": company.id,
                }
            )
        )
        hidden_employee, _ = self._additional_confirmed_payslip(
            company,
            payslip.struct_id,
            "Restricted Reconciliation",
            department,
        )
        officer = new_test_user(
            self.env,
            login="bpjs_reconciliation_partial_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        employee.user_id = officer
        self.env.invalidate_all()

        officer_values = self._report_values(company, date(2026, 12, 1), officer)
        manager = new_test_user(
            self.env,
            login="bpjs_reconciliation_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        manager_values = self._report_values(company, date(2026, 12, 1), manager)
        other_company = self.env["res.company"].create(
            {
                "name": "Reconciliation Unavailable Company",
                "currency_id": self.env.ref("base.IDR").id,
            }
        )
        wizard_model = (
            self.env["l10n.id.bpjs.kes.reconciliation.wizard"]
            .with_user(manager)
            .with_context(allowed_company_ids=[company.id])
            .with_company(company)
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            wizard_model.create(
                {
                    "company_id": other_company.id,
                    "reporting_month": date(2026, 12, 1),
                }
            )

        self.assertTrue(officer_values["is_partial_scope"])
        self.assertEqual(
            {row["employee"] for row in officer_values["rows"]}, {employee.name}
        )
        self.assertEqual(officer_values["totals"]["net"], 400_000)
        self.assertFalse(manager_values["is_partial_scope"])
        self.assertEqual(
            {row["employee"] for row in manager_values["rows"]},
            {employee.name, hidden_employee.name},
        )
        self.assertEqual(manager_values["totals"]["net"], 800_000)

    def test_reconciliation_excludes_draft_and_canceled_activity(self):
        company, _, confirmed = self._confirmed_payslip("Reconciliation Confirmed Only")
        draft_employee, draft = self._additional_confirmed_payslip(
            company,
            confirmed.struct_id,
            "Reconciliation Draft",
            confirm=False,
        )
        canceled_employee, canceled = self._additional_confirmed_payslip(
            company,
            confirmed.struct_id,
            "Reconciliation Canceled",
            confirm=False,
        )
        draft.action_payslip_draft()
        canceled.action_payslip_cancel()
        user = new_test_user(
            self.env,
            login="bpjs_reconciliation_confirmed_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        values = self._report_values(company, date(2026, 12, 1), user)

        self.assertEqual((draft.state, canceled.state), ("draft", "cancel"))
        self.assertEqual(values["totals"]["net"], 400_000)
        self.assertEqual(
            {row["employee"] for row in values["rows"]}, {confirmed.employee_id.name}
        )
        self.assertNotIn(
            draft_employee.name, {row["employee"] for row in values["rows"]}
        )
        self.assertNotIn(
            canceled_employee.name, {row["employee"] for row in values["rows"]}
        )
