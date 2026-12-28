{
    "name": "Indonesian Payroll: PPh 21 and BPJS Kesehatan Bridge",
    "author": "Agus Muhammad Ramdan",
    "website": "https://www.agusramdan.web.id",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "maintainers": ["agusramdan"],
    "depends": ["l10n_id_payroll_pph21", "l10n_id_payroll_bpjs_kes"],
    "data": [
        "security/ir.access.csv",
        "data/bpjs_kes_pph21_classification_data.xml",
        "views/bpjs_kes_pph21_classification_views.xml",
    ],
    "auto_install": True,
    "installable": True,
}
