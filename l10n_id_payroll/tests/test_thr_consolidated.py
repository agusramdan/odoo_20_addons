from datetime import date, timedelta

from odoo import Command
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user

from odoo.addons.base.tests.common import BaseCommon


@tagged("-at_install", "post_install")
class TestThrConsolidated(BaseCommon):
    def test_payroll_user_can_review_holiday_occurrence_from_core_addon(self):
        company = self.env.company
        user = new_test_user(
            self.env,
            login="core_thr_payroll_user",
            groups="base.group_user,payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        event_date = date(2026, 12, 25)

        with Form(
            self.env["l10n.id.payroll.thr.event"]
            .with_user(user)
            .with_company(company)
        ) as event_form:
            event_form.name = "Core THR holiday occurrence"
            event_form.event_date = event_date
            event_form.review_evidence = "HR verified the applicable holiday date."
            event = event_form.save()

        self.assertEqual(event.holiday_year, event_date.year)
        self.assertEqual(event.payment_deadline, event_date - timedelta(days=7))
        event.action_review()
        self.assertEqual(event.state, "reviewed")
