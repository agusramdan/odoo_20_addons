{
    "name": "Indonesian Payroll: THR and PPh 21 Bridge",
    "author": "Agus Muhammad Ramdan",
    "website": "https://www.agusramdan.web.id",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "maintainers": ["agusramdan"],
    "depends": ["l10n_id_payroll_thr", "l10n_id_payroll_pph21"],
    "data": [
        "security/ir.access.csv",
        "data/thr_pph21_salary_rule.xml",
        "views/thr_classification_views.xml",
    ],
    "auto_install": True,
    "installable": True,
}
