{
    "name": "Indonesian Payroll: BPJS Kesehatan Bill Reconciliation",
    "summary": "Reconcile monthly BPJS Kesehatan bills and record manual payment evidence",
    "author": "Odoo Community Association (OCA)",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "depends": ["l10n_id_payroll_bpjs_kes"],
    "data": [
        "security/bpjs_kes_bill_reconciliation_security.xml",
        "security/ir.access.csv",
        "views/bpjs_kes_bill_reconciliation_views.xml",
    ],
    "installable": True,
}
