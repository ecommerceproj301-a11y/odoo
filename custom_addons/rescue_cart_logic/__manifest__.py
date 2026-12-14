{
    'name': "RescueCart Smart Discounts",
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': "Discounts that grow as surplus food nears its Best Before date",
    'description': """
Business logic for live surplus offers.

- Smart discount: the closer an offer is to its Best Before date, the bigger its discount (at least 40% in the last 24 hours, at least 50% in the last 6 hours), never above the offer's maximum.
- Expired offers leave the shop automatically.
- Offers are marked sold out as soon as confirmed orders use up the stock.
- The product page shows a countdown and the pickup window; the cart shows how much the customer saves.
    """,
    'author': "RescueCart Team",
    'depends': ['rescue_cart_partners'],
    'data': [
        'data/ir_cron_data.xml',
        'views/rescue_offer_views.xml',
        'views/website_templates.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
