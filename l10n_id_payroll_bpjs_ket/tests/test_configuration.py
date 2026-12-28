from datetime import date

from odoo import Command
from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


class TestBpjsKetConfiguration(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_payroll_manager_configures_effective_employer_size_and_risk(self):
        company = self.env.company
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"].with_company(company)
        RiskClass = self.env["l10n.id.bpjs.ket.risk.class"].with_company(company)

        with Form(EmployerSize) as form:
            form.employer_size = "small"
            form.date_start = date(2026, 1, 1)
            form.date_end = date(2026, 12, 31)
        size = form.record

        with Form(RiskClass) as form:
            form.risk_class = "3"
            form.date_start = date(2026, 1, 1)
            form.date_end = date(2026, 12, 31)
        risk = form.record

        self.assertEqual((size.company_id, size.employer_size), (company, "small"))
        self.assertEqual((risk.company_id, risk.risk_class), (company, "3"))

    def test_company_configuration_rejects_overlapping_periods(self):
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"]
        company = self.env.company
        EmployerSize.create(
            {
                "company_id": company.id,
                "employer_size": "small",
                "date_start": "2026-01-01",
                "date_end": "2026-06-30",
            }
        )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            EmployerSize.create(
                {
                    "company_id": company.id,
                    "employer_size": "large",
                    "date_start": "2026-06-30",
                    "date_end": "2026-12-31",
                }
            )

    def test_payroll_manager_cannot_configure_another_company(self):
        company = self.env.company
        other_company = (
            self.env["res.company"].sudo().create({"name": "Restricted BPJS Employer"})
        )
        manager = new_test_user(
            self.env,
            login="bpjs_ket_company_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        EmployerSize = self.env["l10n.id.bpjs.ket.employer.size"]
        self.env.invalidate_all()
        with self.assertRaises(AccessError), self.cr.savepoint():
            EmployerSize.with_user(manager).create(
                {
                    "company_id": other_company.id,
                    "employer_size": "medium",
                    "date_start": "2026-01-01",
                }
            )

    def test_shared_statutory_parameters_use_dated_jp_ceilings(self):
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        january = self.env.ref("l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_01")
        march = self.env.ref("l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03")

        self.assertEqual(
            (january.date_start, january.date_end, january.jp_wage_ceiling),
            (
                date(2026, 1, 1),
                date(2026, 2, 28),
                10_547_400,
            ),
        )
        self.assertEqual(
            (march.date_start, march.date_end, march.jp_wage_ceiling),
            (
                date(2026, 3, 1),
                date(2026, 12, 31),
                11_086_300,
            ),
        )
        self.assertEqual(
            (january.jht_employee_rate, january.jht_employer_rate), (2.0, 3.7)
        )
        self.assertEqual(
            (january.jkk_standard_rate_class_1, january.jkk_standard_rate_class_2),
            (0.24, 0.54),
        )
        self.assertEqual(
            (
                january.jkk_standard_rate_class_3,
                january.jkk_standard_rate_class_4,
                january.jkk_standard_rate_class_5,
            ),
            (0.89, 1.27, 1.74),
        )
        self.assertEqual(
            (january.jkk_jkp_rate_class_1, january.jkk_jkp_rate_class_2), (0.10, 0.40)
        )
        self.assertEqual(
            (
                january.jkk_jkp_rate_class_3,
                january.jkk_jkp_rate_class_4,
                january.jkk_jkp_rate_class_5,
            ),
            (0.75, 1.13, 1.60),
        )
        self.assertEqual(
            (january.jkm_standard_rate, january.jkm_jkp_rate), (0.30, 0.20)
        )
        self.assertEqual((march.jp_employee_rate, march.jp_employer_rate), (1.0, 2.0))
        self.assertFalse(Parameter.search([("date_start", "=", "2027-01-01")]))

    def test_parameter_form_records_reason_and_audits_each_change(self):
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        with Form(Parameter) as form:
            form.date_start = date(2027, 1, 1)
            form.jht_employee_rate = 2.0
            form.jht_employer_rate = 3.7
            form.jkk_standard_rate_class_1 = 0.24
            form.jkk_standard_rate_class_2 = 0.54
            form.jkk_standard_rate_class_3 = 0.89
            form.jkk_standard_rate_class_4 = 1.27
            form.jkk_standard_rate_class_5 = 1.74
            form.jkk_jkp_rate_class_1 = 0.10
            form.jkk_jkp_rate_class_2 = 0.40
            form.jkk_jkp_rate_class_3 = 0.75
            form.jkk_jkp_rate_class_4 = 1.13
            form.jkk_jkp_rate_class_5 = 1.60
            form.jkm_standard_rate = 0.30
            form.jkm_jkp_rate = 0.20
            form.jp_employee_rate = 1.0
            form.jp_employer_rate = 2.0
            form.jp_wage_ceiling = 11_086_300
            form.change_reason = "Annual statutory parameter update."
        parameter = form.record
        created_audit = parameter.audit_ids
        self.assertEqual(len(created_audit), 1)
        self.assertEqual(created_audit.changed_by_id, self.env.user)
        self.assertTrue(created_audit.changed_at)
        self.assertEqual(
            created_audit.change_reason, "Annual statutory parameter update."
        )
        self.assertEqual(created_audit.after_values["jp_wage_ceiling"], 11_086_300)

        with self.assertRaises(ValidationError), self.cr.savepoint():
            parameter.write({"jht_employee_rate": 2.1})
        parameter.write(
            {
                "jht_employee_rate": 2.1,
                "change_reason": "Corrected the employee JHT rate.",
            }
        )
        audits = parameter.audit_ids.sorted(
            key=lambda audit: (audit.changed_at, audit.id)
        )
        self.assertEqual(len(audits), 2)
        self.assertEqual(audits[-1].before_values["jht_employee_rate"], 2.0)
        self.assertEqual(audits[-1].after_values["jht_employee_rate"], 2.1)
        self.assertEqual(audits[-1].change_reason, "Corrected the employee JHT rate.")

    def test_parameter_period_and_rate_validation_is_actionable(self):
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        base = {
            "date_start": "2027-01-01",
            "jht_employee_rate": 2.0,
            "jht_employer_rate": 3.7,
            "jkk_standard_rate_class_1": 0.24,
            "jkk_standard_rate_class_2": 0.54,
            "jkk_standard_rate_class_3": 0.89,
            "jkk_standard_rate_class_4": 1.27,
            "jkk_standard_rate_class_5": 1.74,
            "jkk_jkp_rate_class_1": 0.10,
            "jkk_jkp_rate_class_2": 0.40,
            "jkk_jkp_rate_class_3": 0.75,
            "jkk_jkp_rate_class_4": 1.13,
            "jkk_jkp_rate_class_5": 1.60,
            "jkm_standard_rate": 0.30,
            "jkm_jkp_rate": 0.20,
            "jp_employee_rate": 1.0,
            "jp_employer_rate": 2.0,
            "jp_wage_ceiling": 11_086_300,
            "change_reason": "Initial 2027 statutory setup.",
        }
        Parameter.create(base)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Parameter.create(dict(base, date_start="2027-12-31", date_end="2028-12-31"))
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Parameter.create(dict(base, date_start="2028-01-01", jkm_jkp_rate=-0.2))
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Parameter.create(
                dict(
                    base,
                    date_start="2028-01-01",
                    jkk_standard_rate_class_1=float("inf"),
                )
            )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Parameter.create(dict(base, date_start="2028-01-01", jp_wage_ceiling=0))

    def test_payroll_users_can_read_parameters_but_only_managers_can_change_them(self):
        company = self.env.company
        manager = new_test_user(
            self.env,
            login="bpjs_ket_parameter_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        payroll_user = new_test_user(
            self.env,
            login="bpjs_ket_parameter_user",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        Parameter = self.env["l10n.id.bpjs.ket.parameter"]
        parameter = self.env.ref("l10n_id_payroll_bpjs_ket.bpjs_ket_parameters_2026_03")
        self.env.invalidate_all()
        self.assertEqual(
            Parameter.with_user(payroll_user).browse(parameter.id).jp_wage_ceiling,
            11_086_300,
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            Parameter.with_user(payroll_user).browse(parameter.id).write(
                {
                    "jp_wage_ceiling": 11_100_000,
                    "change_reason": "Unapproved change.",
                }
            )
        self.env.invalidate_all()
        Parameter.with_user(manager).browse(parameter.id).write(
            {
                "jp_wage_ceiling": 11_100_000,
                "change_reason": "Approved test update.",
            }
        )
        self.env.invalidate_all()
        self.assertEqual(parameter.jp_wage_ceiling, 11_100_000)

    def test_risk_class_period_rejects_overlap_and_reversed_dates(self):
        RiskClass = self.env["l10n.id.bpjs.ket.risk.class"]
        company = self.env.company
        RiskClass.create(
            {
                "company_id": company.id,
                "risk_class": "2",
                "date_start": "2026-01-01",
                "date_end": "2026-06-30",
            }
        )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            RiskClass.create(
                {
                    "company_id": company.id,
                    "risk_class": "4",
                    "date_start": "2026-06-30",
                    "date_end": "2026-12-31",
                }
            )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            RiskClass.create(
                {
                    "company_id": company.id,
                    "risk_class": "4",
                    "date_start": "2026-12-31",
                    "date_end": "2026-01-01",
                }
            )
