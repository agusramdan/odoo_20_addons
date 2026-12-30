{
    "name": "Indonesian Payroll: BPJS Kesehatan Operations",
    "summary": "Track manual BPJS Kesehatan employer and participant operations",
    "author": "Odoo Community Association (OCA)",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "depends": ["l10n_id_payroll_bpjs_kes"],
    "data": [
        "security/bpjs_kes_operation_security.xml",
        "security/ir.access.csv",
        "views/bpjs_kes_operation_views.xml",
    ],
    "installable": True,
}
