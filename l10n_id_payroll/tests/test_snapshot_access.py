from odoo.exceptions import AccessError
from odoo.tests import tagged

from odoo.addons.base.tests.common import BaseCommon, new_test_user


@tagged("-at_install", "post_install")
class TestPph21SnapshotAccess(BaseCommon):
    def test_payroll_and_pph_users_have_create_read_only_snapshot_access(self):
        payroll_user = new_test_user(
            self.env,
            login="pph21_snapshot_payroll_reader",
            groups="base.group_user,payroll.group_payroll_user",
        )
        pph_user = new_test_user(
            self.env,
            login="pph21_snapshot_officer",
            groups="base.group_user,l10n_id_payroll_pph21.group_pph21_user",
        )
        access_cases = [
            ("l10n.id.payroll.pph21.calculation.snapshot", payroll_user, True),
            ("l10n.id.payroll.pph21.calculation.snapshot", pph_user, True),
            ("l10n.id.payroll.pph21.calculation.snapshot.line", payroll_user, True),
            ("l10n.id.payroll.pph21.calculation.snapshot.line", pph_user, True),
            (
                "l10n.id.payroll.pph21.calculation.snapshot.certificate",
                payroll_user,
                False,
            ),
            ("l10n.id.payroll.pph21.calculation.snapshot.certificate", pph_user, True),
        ]

        for model_name, user, can_read in access_cases:
            self.env.invalidate_all()
            model = self.env[model_name].with_user(user)
            if can_read:
                model.check_access("create")
                model.check_access("read")
            else:
                with self.assertRaises(AccessError):
                    model.check_access("create")
                with self.assertRaises(AccessError):
                    model.check_access("read")
            for operation in ("write", "unlink"):
                with self.assertRaises(AccessError):
                    model.check_access(operation)
