# -*- coding: utf-8 -*-
{
    'name': "License Report",
    'description': """ Partner License Report """,
    'website': "https://www.cybat.net",
    'category': 'Uncategorized',
    'version': '18.0.0.1',
    'depends': ['contacts', 'cyb_partner_licence', 'cyb_pharmaceutical_designator'],
    'data': [
        'security/ir.model.access.csv',
        'views/templates.xml',
        'report/report.xml',
        'wizard/licence_wizard.xml',

    ],
}
