# -*- coding: utf-8 -*-

{
    'name': "cyb_portal_invite",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """Long description of module's purpose""",
    'author': "Zartash",
    'category': 'Uncategorized',
    'version': '0.2',
    'depends': ['portal'],
    'data': [
        # 'security/ir.model.access.csv',
        'data/mail_template_portal_welcome_letter.xml',
        'views/res_partner.xml',
    ],
    'application': True,
}

