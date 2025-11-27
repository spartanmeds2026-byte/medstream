# -*- coding: utf-8 -*-
{
    'name': "Partner License Configuration",
    'description': """ Partner License Configuration """,
    'website': "https://www.cybat.net",
    'category': 'Uncategorized',
    'version': '18.0.0.1',
    'depends': ['contacts','sale'],
    'data': [
        'security/ir.model.access.csv',
        'data/ir_cron.xml',
        'security/groups.xml',
        'views/views.xml',
        'views/template.xml',

    ],
}