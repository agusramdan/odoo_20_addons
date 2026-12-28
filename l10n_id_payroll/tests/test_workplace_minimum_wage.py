from datetime import date
from threading import Event, Thread

from psycopg2 import IntegrityError

from odoo import SUPERUSER_ID, Command, api, sql_db
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests import Form, tagged
from odoo.tests.common import new_test_user
from odoo.tools import mute_logger

from odoo.addons.base.tests.common import BaseCommon


class TestWorkplaceMinimumWage(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_manager_selects_a_workplace_reference_for_its_period(self):
        company = self.env.company
        location = self.env["hr.work.location"].create(
            {
                "name": "Jakarta Office",
                "company_id": company.id,
            }
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        with Form(Wage) as form:
            form.company_id = company
            form.work_location_id = location
            form.reference_type = "umk"
            form.amount = 5_000_000
            form.date_start = date(2026, 1, 1)
            form.date_end = date(2026, 12, 31)
        selected = Wage._get_applicable_wage(company, location, date(2026, 7, 1))
        self.assertEqual(selected.reference_type, "umk")
        self.assertEqual(selected.amount, 5_000_000)

    def test_overlapping_reference_types_are_rejected(self):
        company = self.env.company
        location = self.env["hr.work.location"].create(
            {"name": "Bandung Office", "company_id": company.id}
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        Wage.create(
            {
                "company_id": company.id,
                "work_location_id": location.id,
                "reference_type": "ump",
                "amount": 4_000_000,
                "date_start": "2026-01-01",
                "date_end": "2026-12-31",
            }
        )
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            Wage.create(
                {
                    "company_id": company.id,
                    "work_location_id": location.id,
                    "reference_type": "umk",
                    "amount": 4_500_000,
                    "date_start": "2026-12-31",
                    "date_end": "2027-12-31",
                }
            )

    def test_regional_minimum_must_be_positive(self):
        company = self.env.company
        location = self.env["hr.work.location"].create(
            {"name": "Invalid Wage Office", "company_id": company.id}
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        for amount in (-1, 0):
            with (
                self.subTest(amount=amount),
                self.assertRaises(IntegrityError),
                self.cr.savepoint(),
                mute_logger("odoo.sql_db"),
            ):
                Wage.create(
                    {
                        "company_id": company.id,
                        "work_location_id": location.id,
                        "reference_type": "ump",
                        "amount": amount,
                        "date_start": "2026-01-01",
                    }
                )

    def test_effective_end_cannot_precede_start(self):
        company = self.env.company
        location = self.env["hr.work.location"].create(
            {"name": "Invalid Period Office", "company_id": company.id}
        )
        with (
            self.assertRaises(IntegrityError),
            self.cr.savepoint(),
            mute_logger("odoo.sql_db"),
        ):
            self.env["l10n.id.payroll.minimum.wage"].create(
                {
                    "company_id": company.id,
                    "work_location_id": location.id,
                    "reference_type": "ump",
                    "amount": 3_000_000,
                    "date_start": "2026-02-01",
                    "date_end": "2026-01-31",
                }
            )

    def test_workplace_must_belong_to_company_or_an_ancestor(self):
        company = self.env.company
        other_company = self.env["res.company"].create(
            {"name": "Unrelated Workplace Company"}
        )
        foreign = self.env["hr.work.location"].create(
            {"name": "Foreign Office", "company_id": other_company.id}
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Wage.create(
                {
                    "company_id": company.id,
                    "work_location_id": foreign.id,
                    "reference_type": "ump",
                    "amount": 3_000_000,
                    "date_start": "2026-01-01",
                }
            )

    def test_reference_uses_rupiah_even_if_company_or_input_uses_another_currency(self):
        idr = self.env.ref("base.IDR")
        usd = self.env.ref("base.USD")
        usd.write({"active": True, "rounding": 1.0})
        company = self.env["res.company"].create(
            {"name": "Dollar Workplace Company", "currency_id": usd.id}
        )
        location = (
            self.env["hr.work.location"]
            .with_company(company)
            .create(
                {
                    "name": "Dollar Company Office",
                    "company_id": company.id,
                }
            )
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"].with_company(company)
        values = {
            "company_id": company.id,
            "work_location_id": location.id,
            "reference_type": "umk",
            "amount": 4_000_125.55,
            "date_start": "2026-01-01",
        }
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Wage.create(dict(values, currency_id=usd.id))
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Wage.with_context(default_currency_id=usd.id).create(values)
        wage = Wage.create(values)
        self.assertEqual(wage.currency_id, idr)
        self.assertEqual(wage.amount, 4_000_125.55)
        with self.assertRaises(ValidationError), self.cr.savepoint():
            wage.write({"currency_id": usd.id, "amount": 4_100_125.55})
        self.env.invalidate_all()
        self.assertEqual(wage.currency_id, idr)
        self.assertEqual(wage.amount, 4_000_125.55)

    def test_historical_references_are_selected_by_company_workplace_and_date(self):
        company = self.env.company
        subsidiary = self.env["res.company"].create(
            {"name": "Wage Subsidiary", "parent_id": company.id}
        )
        locations = self.env["hr.work.location"].create(
            [
                {"name": "Shared Office", "company_id": company.id},
                {"name": "Second Office", "company_id": company.id},
                {"name": "Unconfigured Office", "company_id": company.id},
            ]
        )
        shared, second, missing = locations
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        old, current, subsidiary_wage, second_wage = Wage.create(
            [
                {
                    "company_id": company.id,
                    "work_location_id": shared.id,
                    "reference_type": "ump",
                    "amount": 4_000_000,
                    "date_start": "2025-01-01",
                    "date_end": "2025-12-31",
                },
                {
                    "company_id": company.id,
                    "work_location_id": shared.id,
                    "reference_type": "umk",
                    "amount": 5_000_000,
                    "date_start": "2026-01-01",
                    "date_end": "2026-12-31",
                },
                {
                    "company_id": subsidiary.id,
                    "work_location_id": shared.id,
                    "reference_type": "ump",
                    "amount": 4_300_000,
                    "date_start": "2026-01-01",
                },
                {
                    "company_id": company.id,
                    "work_location_id": second.id,
                    "reference_type": "umk",
                    "amount": 5_500_000,
                    "date_start": "2026-01-01",
                },
            ]
        )
        self.assertEqual(
            Wage._get_applicable_wage(company, shared, date(2025, 12, 31)), old
        )
        self.assertEqual(
            Wage._get_applicable_wage(company, shared, date(2026, 1, 1)), current
        )
        self.assertEqual(
            Wage._get_applicable_wage(company, shared, date(2026, 12, 31)).amount,
            5_000_000,
        )
        self.assertEqual(
            Wage._get_applicable_wage(subsidiary, shared, date(2026, 1, 1)),
            subsidiary_wage,
        )
        self.assertEqual(
            Wage._get_applicable_wage(company, second, date(2026, 1, 1)), second_wage
        )
        for location, day in [
            (shared, date(2024, 12, 31)),
            (shared, date(2027, 1, 1)),
            (missing, date(2026, 1, 1)),
        ]:
            with (
                self.subTest(location=location.name, day=day),
                self.assertRaises(UserError),
            ):
                Wage._get_applicable_wage(company, location, day)

    def test_workplace_company_consistency_cannot_be_bypassed_by_defaults_or_writes(
        self,
    ):
        company = self.env.company
        other = self.env["res.company"].create({"name": "Other Workplace Company"})
        own_location, foreign_location = self.env["hr.work.location"].create(
            [
                {"name": "Own Workplace", "company_id": company.id},
                {"name": "Foreign Workplace", "company_id": other.id},
            ]
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        values = {
            "reference_type": "ump",
            "amount": 3_000_000,
            "date_start": "2026-01-01",
        }
        with self.assertRaises(ValidationError), self.cr.savepoint():
            Wage.with_context(
                default_company_id=company.id,
                default_work_location_id=foreign_location.id,
            ).create(values)
        wage = Wage.create(
            dict(values, company_id=company.id, work_location_id=own_location.id)
        )
        with self.assertRaises(ValidationError), self.cr.savepoint():
            wage.write({"work_location_id": foreign_location.id})
        with self.assertRaises(ValidationError), self.cr.savepoint():
            wage.write({"company_id": other.id})
        self.assertEqual(wage.work_location_id, own_location)
        self.assertEqual(wage.company_id, company)

    def test_payroll_roles_are_restricted_to_their_allowed_companies(self):
        company = self.env.company
        other = self.env["res.company"].create(
            {"name": "Other Restricted Wage Company"}
        )
        own_location, other_location = self.env["hr.work.location"].create(
            [
                {"name": "Visible Office", "company_id": company.id},
                {"name": "Restricted Office", "company_id": other.id},
            ]
        )
        manager = new_test_user(
            self.env,
            login="minimum_wage_manager",
            groups="payroll.group_payroll_manager",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        officer = new_test_user(
            self.env,
            login="minimum_wage_officer",
            groups="payroll.group_payroll_user",
            company_id=company.id,
            company_ids=[Command.set([company.id])],
        )
        Wage = self.env["l10n.id.payroll.minimum.wage"]
        values = {
            "reference_type": "ump",
            "amount": 3_000_000,
            "date_start": "2026-01-01",
        }
        own, foreign = Wage.create(
            [
                dict(values, company_id=company.id, work_location_id=own_location.id),
                dict(values, company_id=other.id, work_location_id=other_location.id),
            ]
        )
        self.env.invalidate_all()
        restricted = Wage.with_user(manager).with_context(
            allowed_company_ids=[company.id]
        )
        self.assertEqual(
            restricted.search([("id", "in", (own | foreign).ids)]).ids, own.ids
        )
        self.assertEqual(
            restricted.browse(own.id).read(["amount"])[0]["amount"], 3_000_000
        )
        with self.assertRaises(AccessError):
            restricted.browse(foreign.id).read(["amount"])
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(foreign.id).write({"amount": 1_000_000})
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(foreign.id).unlink()
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.create(
                dict(values, company_id=other.id, work_location_id=other_location.id)
            )
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.with_context(
                default_company_id=other.id, default_work_location_id=other_location.id
            ).create(values)
        with self.assertRaises(AccessError), self.cr.savepoint():
            restricted.browse(own.id).write(
                {"company_id": other.id, "work_location_id": other_location.id}
            )
        with self.assertRaises(UserError):
            restricted._get_applicable_wage(other, other_location, date(2026, 1, 1))
        new_location = self.env["hr.work.location"].create(
            {"name": "Allowed Office", "company_id": company.id}
        )
        new_wage = restricted.create(
            dict(values, company_id=company.id, work_location_id=new_location.id)
        )
        new_wage.write({"amount": 3_500_000})
        self.assertEqual(new_wage.amount, 3_500_000)
        new_wage.unlink()
        read_only = Wage.with_user(officer).with_context(
            allowed_company_ids=[company.id]
        )
        self.env.invalidate_all()
        self.assertEqual(read_only.browse(own.id).amount, 3_000_000)
        with self.assertRaises(AccessError), self.cr.savepoint():
            read_only.browse(own.id).write({"amount": 1_000_000})
        with self.assertRaises(AccessError), self.cr.savepoint():
            read_only.create(
                dict(values, company_id=company.id, work_location_id=new_location.id)
            )


@tagged("-at_install", "post_install")
class TestWorkplaceMinimumWageConcurrency(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
    )

    def test_concurrent_overlapping_references_cannot_both_commit(self):
        database = sql_db.db_connect(self.env.cr.dbname)
        with database.cursor() as cr:
            env = api.Environment(cr, SUPERUSER_ID, {})
            company_id = env.ref("base.main_company").id
            location_id = (
                env["hr.work.location"]
                .create(
                    {
                        "name": "Concurrent Minimum Wage Office",
                        "company_id": company_id,
                    }
                )
                .id
            )

        snapshot_ready = Event()
        finished = Event()
        observed = []
        outcome = []
        domain = [
            ("company_id", "=", company_id),
            ("work_location_id", "=", location_id),
        ]
        competing_cr = database.cursor()
        competing_env = api.Environment(competing_cr, SUPERUSER_ID, {})

        def insert_competing_reference():
            try:
                competing_cr.execute("SET LOCAL lock_timeout = '10s'")
                Wage = competing_env["l10n.id.payroll.minimum.wage"]
                observed.append(Wage.search_count(domain))
                snapshot_ready.set()
                Wage.create(
                    {
                        "company_id": company_id,
                        "work_location_id": location_id,
                        "reference_type": "umk",
                        "amount": 4_500_000,
                        "date_start": "2026-06-01",
                        "date_end": "2026-12-31",
                    }
                )
                competing_env.flush_all()
                outcome.append("inserted")
            except Exception as exc:  # noqa: BLE001 -- relay worker failure to test
                outcome.append(exc)
            finally:
                finished.set()

        worker = Thread(target=insert_competing_reference, daemon=True)
        try:
            with mute_logger("odoo.sql_db"), competing_cr:
                with database.cursor() as cr:
                    env = api.Environment(cr, SUPERUSER_ID, {})
                    env["l10n.id.payroll.minimum.wage"].create(
                        {
                            "company_id": company_id,
                            "work_location_id": location_id,
                            "reference_type": "ump",
                            "amount": 4_000_000,
                            "date_start": "2026-01-01",
                            "date_end": "2026-12-31",
                        }
                    )
                    env.flush_all()
                    worker.start()
                    snapshot_seen = snapshot_ready.wait(10)
                    was_waiting = not finished.wait(0.5)
                worker.join(15)
                if worker.is_alive():
                    self.fail("The competing transaction did not finish")
                if outcome and isinstance(outcome[0], Exception):
                    competing_cr.rollback()
            self.assertTrue(
                snapshot_seen, "The competing transaction did not establish a snapshot"
            )
            self.assertTrue(
                was_waiting,
                "The competing insert did not wait for the first transaction",
            )
            self.assertEqual(observed, [0])
            self.assertEqual(len(outcome), 1)
            self.assertIsInstance(outcome[0], IntegrityError)
            with database.cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                wages = env["l10n.id.payroll.minimum.wage"].search(domain)
                self.assertEqual(len(wages), 1)
                self.assertEqual(wages.reference_type, "ump")
        finally:
            if worker.is_alive():
                worker.join(15)
            if not competing_cr.closed and not worker.is_alive():
                competing_cr.close()
            with database.cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                env["l10n.id.payroll.minimum.wage"].search(domain).unlink()
                env["hr.work.location"].browse(location_id).unlink()
