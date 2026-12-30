{
    "name": "Indonesian Payroll: Cross-company BPJS Ketenagakerjaan Report",
    "author": "Agus Muhammad Ramdan",
    "website": "https://www.agusramdan.web.id",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "maintainers": ["agusramdan"],
    "depends": [
        "l10n_id_payroll_statutory_reporting",
        "l10n_id_payroll_bpjs_ket",
    ],
    "data": [
        "security/ir.access.csv",
        "views/bpjs_ket_group_report_views.xml",
    ],
    "installable": True,
}
