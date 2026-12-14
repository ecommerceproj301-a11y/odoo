{
    'name': "RescueCart Shop",
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': "Surplus-food marketplace: catalogue, discounts, payment, pickup, delivery and loyalty",
    'description': """
RescueCart connects customers with businesses selling quality surplus food at a discount.

This module rebuilds the Phase 1 shop in code:
- Fresh Bites (pilot business) as the company and pickup store, Egyptian chart of accounts, prices in EGP
- Shop categories and the surplus product catalogue with "Last Chance" discounts
- Product attributes for the comparison page, cross-selling suggestions
- Card (demo), pay-on-pickup, click & collect and local delivery
- Wishlist, comparison and the RescueCart Rewards loyalty programme
- RescueCart homepage, custom storefront styles, logo and favicon
    """,
    'author': "RescueCart Team",
    'depends': [
        'l10n_eg',
        'website_sale',
        'website_sale_stock',
        'website_sale_collect',
        'website_sale_loyalty',
        'payment_demo',
        'delivery',
    ],
    'data': [
        'data/company_data.xml',
        'data/product_attribute_data.xml',
        'data/product_category_data.xml',
        'data/product_data.xml',
        'data/product_attribute_line_data.xml',
        'data/product_ribbon_data.xml',
        'data/delivery_data.xml',
        'data/payment_data.xml',
        'data/loyalty_data.xml',
        'data/website_data.xml',
        'views/website_templates.xml',
    ],
    'assets': {
        'web.assets_frontend': [
            'rescue_cart_shop/static/src/scss/rescue_cart.scss',
        ],
    },
    'post_init_hook': 'post_init_hook',
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
