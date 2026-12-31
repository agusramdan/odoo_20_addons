LEGACY_MODULE = "l10n_id_payroll_pph21"

PPH21_MODELS = (
    "l10n.id.payroll.pph21.employer",
    "l10n.id.payroll.pph21.employer.mapping",
    "l10n.id.payroll.pph21.employee.profile",
    "l10n.id.payroll.pph21.prior.employer.certificate",
    "l10n.id.payroll.pph21.calculation.snapshot",
    "l10n.id.payroll.pph21.calculation.snapshot.line",
    "l10n.id.payroll.pph21.calculation.snapshot.certificate",
    "l10n.id.payroll.pph21.statutory.year",
    "l10n.id.payroll.pph21.statutory.version",
    "l10n.id.payroll.pph21.statutory.ter.line",
    "l10n.id.payroll.pph21.statutory.ptkp.line",
    "l10n.id.payroll.pph21.statutory.article17.line",
)

LEGACY_XMLIDS = (
    "salary_category_pph21_deduction",
    "salary_rule_pph21_withholding",
    "res_groups_privilege_pph21",
    "group_pph21_user",
    "rule_pph21_snapshot_company",
    "rule_pph21_snapshot_line_company",
    "rule_pph21_prior_certificate_company",
    "rule_pph21_snapshot_certificate_company",
    "access_pph21_employer_user",
    "access_pph21_employer_mapping_user",
    "access_pph21_company_linked_read",
    "access_pph21_employee_profile_user",
    "restriction_pph21_employee_profile_company",
    "access_pph21_prior_certificate_user",
    "restriction_pph21_prior_certificate_company",
    "access_pph21_statutory_year_payroll_user",
    "access_pph21_statutory_year_pph_user",
    "access_pph21_statutory_version_payroll_user",
    "access_pph21_statutory_version_pph_user",
    "access_pph21_statutory_ter_payroll_user",
    "access_pph21_statutory_ter_pph_user",
    "access_pph21_statutory_ptkp_payroll_user",
    "access_pph21_statutory_ptkp_pph_user",
    "access_pph21_statutory_article17_payroll_user",
    "access_pph21_statutory_article17_pph_user",
    "access_pph21_snapshot_payroll_reader",
    "access_pph21_snapshot_pph_officer",
    "access_pph21_snapshot_line_payroll_reader",
    "access_pph21_snapshot_line_pph_officer",
    "access_pph21_snapshot_certificate_pph_officer",
    "payroll_salary_rule_view_form_pph21",
    "payroll_payslip_view_form_pph21",
    "payroll_payslip_view_form_pph21_weekly",
    "payroll_payslip_line_tree_pph21",
    "hr_employee_view_form_pph21_tax_profiles",
    "pph21_statutory_year_view_list",
    "pph21_statutory_year_view_form",
    "pph21_statutory_version_view_list",
    "pph21_statutory_version_view_form",
    "pph21_statutory_year_action",
    "pph21_statutory_version_action",
    "pph21_statutory_year_menu",
    "pph21_statutory_version_menu",
    "pph21_employer_view_list",
    "pph21_employer_view_form",
    "pph21_employer_action",
    "pph21_menu_root",
    "pph21_employer_menu",
)


def post_init_hook(env):
    model_data = env["ir.model.data"]
    model_records = env["ir.model"]
    for model_name in PPH21_MODELS:
        model_record = model_records.search([("model", "=", model_name)], limit=1)
        if not model_record:
            continue
        xmlid_name = "model_" + model_name.replace(".", "_")
        legacy_xmlid = model_data.search(
            [("module", "=", LEGACY_MODULE), ("name", "=", xmlid_name)], limit=1
        )
        if not legacy_xmlid:
            model_data.create(
                {
                    "module": LEGACY_MODULE,
                    "name": xmlid_name,
                    "model": "ir.model",
                    "res_id": model_record.id,
                    "noupdate": True,
                }
            )
    for xmlid_name in LEGACY_XMLIDS:
        core_xmlid = model_data.search(
            [("module", "=", "l10n_id_payroll"), ("name", "=", xmlid_name)],
            limit=1,
        )
        legacy_xmlid = model_data.search(
            [("module", "=", LEGACY_MODULE), ("name", "=", xmlid_name)], limit=1
        )
        if core_xmlid and not legacy_xmlid:
            model_data.create(
                {
                    "module": LEGACY_MODULE,
                    "name": xmlid_name,
                    "model": core_xmlid.model,
                    "res_id": core_xmlid.res_id,
                    "noupdate": True,
                }
            )
