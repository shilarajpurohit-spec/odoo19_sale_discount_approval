{
    'name': "Discount Sale Order Approval",
    'summary': "Approve sale orders based on Discount given",
    'description': """
Adds approval control to sale orders based on Discount given.
Orders violating discount thresholds require manager approval before confirmation.
""",
    'category': 'Sales/Sales',
    'author': 'Shila Rajpurohit',
    'version': '0.1',
    'depends': ['base', 'sale_management'],
    'data': [
        'security/ir.model.access.csv',
        'views/res_config_settings_view.xml',
        'views/multi_level_approval_view.xml',
        'views/res_partner_view.xml',
        'views/sale_order_view.xml',
        'report/discount_report.xml',
        'views/sale_menu.xml',
        'wizard/sale_order_reject.xml',
    ],
    'installable': True,
    'auto_install': True,
    'license': 'LGPL-3',
}
