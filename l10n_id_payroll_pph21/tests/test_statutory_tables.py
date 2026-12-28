from odoo.exceptions import AccessError, UserError
from odoo.tests import Form

from odoo.addons.base.tests.common import BaseCommon, new_test_user


class TestPph21StatutoryTables(BaseCommon):
    _test_user_groups = (
        "base.group_user",
        "base.group_system",
        "hr.group_hr_manager",
        "payroll.group_payroll_manager",
        "l10n_id_payroll_pph21.group_pph21_user",
    )

    def _new_pph_user(self, login):
        return new_test_user(
            self.env,
            login=login,
            groups="base.group_user,l10n_id_payroll_pph21.group_pph21_user",
        )

    def test_selection_is_tax_year_specific_and_missing_year_is_blocked(self):
        years = self.env["l10n.id.payroll.pph21.statutory.year"]

        version_2026 = years._get_active_version(2026)
        version_2027 = years._get_active_version(2027)

        self.assertNotEqual(version_2026, version_2027)
        self.assertEqual(version_2026.year_id.tax_year, 2026)
        self.assertEqual(version_2027.year_id.tax_year, 2027)
        self.assertEqual(version_2026._get_ter_rate("monthly", "a", 10_000_000), 2.0)
        self.assertEqual(version_2026._get_ter_rate("monthly", "a", 10_050_000), 2.0)
        self.assertEqual(version_2026._get_ter_rate("monthly", "a", 10_050_001), 2.25)
        self.assertEqual(version_2027._get_ter_rate("monthly", "b", 10_000_000), 1.5)
        self.assertEqual(version_2027._get_ter_rate("monthly", "c", 10_000_000), 1.5)
        self.assertEqual(version_2027._get_ter_rate("daily", "daily", 450_000), 0.0)
        self.assertEqual(version_2027._get_ter_rate("daily", "daily", 450_001), 0.5)
        self.assertEqual(version_2027._get_ter_rate("daily", "daily", 2_500_000), 0.5)
        with self.assertRaisesRegex(UserError, "No single PPh 21 daily TER rate"):
            version_2027._get_ter_rate("daily", "daily", 2_500_001)

        with self.assertRaisesRegex(
            UserError,
            "No complete PPh 21 statutory table version is selected for tax year 2028",
        ):
            years._get_active_version(2028)

    def test_seeded_tables_include_all_ptkp_codes_and_article_17_brackets(self):
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            2026
        )
        ptkp = version.ptkp_line_ids.filtered(lambda line: line.code == "tk_0")
        self.assertEqual(ptkp.amount, 54_000_000)

        brackets = version.article17_line_ids.sorted("sequence")
        self.assertEqual(len(brackets), 5)
        self.assertEqual(
            (
                brackets[0].minimum_amount,
                brackets[0].maximum_amount,
                brackets[0].rate_percent,
            ),
            (0, 60_000_000, 5.0),
        )
        self.assertEqual(
            (
                brackets[1].minimum_amount,
                brackets[1].maximum_amount,
                brackets[1].rate_percent,
            ),
            (60_000_000, 250_000_000, 15.0),
        )
        self.assertEqual(
            (
                brackets[-1].minimum_amount,
                brackets[-1].maximum_amount,
                brackets[-1].rate_percent,
            ),
            (5_000_000_000, 0, 35.0),
        )

        monthly_a = version.ter_line_ids.filtered(
            lambda line: line.period_type == "monthly" and line.category == "a"
        )
        self.assertEqual(monthly_a[-1].rate_percent, 34.0)
        self.assertFalse(monthly_a[-1].maximum_amount)

    def test_incomplete_version_cannot_be_published(self):
        manager = self._new_pph_user("pph21_statutory_manager")
        year = self.env["l10n.id.payroll.pph21.statutory.year"].search(
            [("tax_year", "=", 2027)]
        )
        self.env.invalidate_all()
        versions = self.env["l10n.id.payroll.pph21.statutory.version"].with_user(
            manager
        )
        draft = versions.create(
            {
                "year_id": year.id,
                "code": "2027-incomplete",
                "source_reference": "Incomplete statutory-table setup test",
            }
        )

        with self.assertRaisesRegex(UserError, "Monthly TER category A is incomplete"):
            draft.action_publish()
        with self.assertRaisesRegex(
            UserError, "Create a draft PPh 21 statutory version"
        ):
            versions.with_context(default_state="published").create(
                {
                    "year_id": year.id,
                    "code": "2027-context-published",
                    "source_reference": "Attempt to bypass draft setup through context",
                }
            )

    def test_builtin_table_loader_requires_installation_privileges(self):
        manager = self._new_pph_user("pph21_statutory_seed_guard")
        self.env.invalidate_all()
        versions = self.env["l10n.id.payroll.pph21.statutory.version"].with_user(
            manager
        )

        with self.assertRaises(AccessError):
            versions._load_builtin_versions()

    def test_new_version_can_be_selected_without_changing_the_published_version(self):
        manager = self._new_pph_user("pph21_statutory_version_editor")
        self.env.invalidate_all()
        years = self.env["l10n.id.payroll.pph21.statutory.year"].with_user(manager)
        old_version = years._get_active_version(2026)
        self.env.invalidate_all()
        new_version = old_version.with_user(manager).copy(
            {
                "code": "pp58-2023-2026-v2-test",
                "source_reference": "Synthetic copy used to verify version selection",
            }
        )
        self.assertEqual(new_version.state, "draft")
        new_version.action_publish()
        self.assertEqual(years._get_active_version(2026), new_version)
        self.assertEqual(old_version.state, "published")
        self.assertEqual(old_version._get_ter_rate("monthly", "a", 10_000_000), 2.0)

        self.env.invalidate_all()
        with Form(
            new_version.year_id.with_user(manager),
            view="l10n_id_payroll_pph21.pph21_statutory_year_view_form",
        ) as form:
            self.assertEqual(form.active_version_id, new_version)

    def test_published_values_are_immutable_and_manager_can_create_drafts(self):
        manager = self._new_pph_user("pph21_statutory_draft_manager")
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            2026
        )
        line = version.ter_line_ids.filtered(
            lambda row: (
                row.period_type == "monthly"
                and row.category == "a"
                and row.minimum_amount == 0
            )
        )
        self.env.invalidate_all()
        with self.assertRaisesRegex(
            UserError, "Published PPh 21 statutory table versions are immutable"
        ):
            line.with_user(manager).write({"rate_percent": 0.25})
        self.env.invalidate_all()
        with self.assertRaisesRegex(
            UserError, "Published PPh 21 statutory table versions are immutable"
        ):
            self.env["l10n.id.payroll.pph21.statutory.ter.line"].with_user(
                manager
            ).with_context(default_version_id=version.id).create(
                {
                    "period_type": "monthly",
                    "category": "a",
                    "minimum_amount": 1,
                    "maximum_amount": 2,
                    "rate_percent": 0.5,
                    "sequence": 999,
                }
            )

        self.env.invalidate_all()
        draft = (
            self.env["l10n.id.payroll.pph21.statutory.version"]
            .with_user(manager)
            .create(
                {
                    "year_id": version.year_id.id,
                    "code": "2026-edit-test",
                    "source_reference": "Test of a new reviewed statutory version",
                }
            )
        )
        self.assertEqual(draft.state, "draft")

    def test_payroll_user_has_read_only_access_to_statutory_versions(self):
        payroll_user = new_test_user(
            self.env,
            login="pph21_statutory_reader",
            groups="base.group_user,payroll.group_payroll_user",
        )
        version = self.env["l10n.id.payroll.pph21.statutory.year"]._get_active_version(
            2026
        )
        self.env.invalidate_all()
        reader_years = self.env["l10n.id.payroll.pph21.statutory.year"].with_user(
            payroll_user
        )

        self.assertEqual(
            reader_years.search([("tax_year", "=", 2026)]), version.year_id
        )
        with self.assertRaises(AccessError), self.cr.savepoint():
            reader_years.browse(version.year_id.id).write({"active_version_id": False})
