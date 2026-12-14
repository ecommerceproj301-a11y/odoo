{
    'name': "RescueCart Dashboard",
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': "Top-selling surplus products and abandoned-cart recovery",
    'description': """
Back-office dashboard for the RescueCart shop.

- The five products that sell the most, with quantities and revenue.
- Abandoned carts, and a button that opens the recovery email for the ones still waiting.
    """,
    'author': "RescueCart Team",
    'depends': ['rescue_cart_logic'],
    'data': [
        'security/ir.access.csv',
        'data/dashboard_demo_data.xml',
        'views/dashboard_action.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'rescue_cart_dashboard/static/src/dashboard/dashboard.scss',
            'rescue_cart_dashboard/static/src/dashboard/dashboard.js',
            'rescue_cart_dashboard/static/src/dashboard/dashboard.xml',
        ],
    },
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
