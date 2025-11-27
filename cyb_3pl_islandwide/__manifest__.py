# -*- coding: utf-8 -*-

{
    'name': "cyb_3pl_islandwide",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """Long description of module's purpose""",
    'author': "Zartash",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['stock_delivery'],
    'data': [
        # 'security/ir.model.access.csv',
        'views/res_config_settings.xml',
        'views/res_company.xml',
        'views/product_template.xml',
        'views/stock_picking.xml',
    ],
    'application': True,
}

