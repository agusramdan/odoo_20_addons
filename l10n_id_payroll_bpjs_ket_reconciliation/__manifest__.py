{
    "name": "Indonesian Payroll: BPJS Ketenagakerjaan Bill Reconciliation",
    "summary": "Reconcile BPJS Ketenagakerjaan bills and record manual payments",
    "author": "Odoo Community Association (OCA)",
    "version": "20.0.1.0.0",
    "category": "Payroll",
    "license": "LGPL-3",
    "depends": ["l10n_id_payroll_bpjs_ket"],
    "data": [
        "security/bpjs_ket_bill_reconciliation_security.xml",
        "security/ir.access.csv",
        "views/bpjs_ket_bill_reconciliation_views.xml",
    ],
    "installable": True,
}
