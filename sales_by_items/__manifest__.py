# -*- coding: utf-8 -*-
{
    'name': "Sales_by_items",
    'summary': "Short (1 phrase/line) summary of the module's purpose",
    'description': """
Long description of module's purpose
    """,
    'author': "My Company",
    'website': "https://www.yourcompany.com",
    'category': 'Uncategorized',
    'version': '0.1',
    'depends': ['sale','product'],
    'data': [
        'security/ir.model.access.csv',
        'report/report.xml',
        'report/sales_by_items.xml',
        'report/Sale_detail_by_customer.xml',
        'report/Sales_Detail_by_Customer_cost.xml',
        'wizard/Sale_product_show.xml',
    ],
}

