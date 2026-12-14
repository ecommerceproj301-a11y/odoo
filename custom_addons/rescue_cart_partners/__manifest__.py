{
    'name': "RescueCart Partners",
    'version': '20.0.1.0.0',
    'category': 'Website/Website',
    'summary': "Partner businesses and their surplus offers, with an approval workflow",
    'description': """
Adds a RescueCart menu to the Website app.

- Partner Businesses: bakeries, cafés, restaurants and groceries that apply from the "Partner with us" page and are approved or rejected.
- Surplus Offers: a quantity of a product sold at a discount until its Best Before date.
- Offer workflow: Draft, Submitted, Approved, Published, then Sold out, Expired or Cancelled.
- Publishing puts the surplus in stock and lists it in the shop's Last Chance Deals.
    """,
    'author': "RescueCart Team",
    'depends': ['rescue_cart_shop', 'mail'],
    'data': [
        'security/ir.access.csv',
        'data/ir_sequence_data.xml',
        'data/website_menu_data.xml',
        'views/rescue_business_views.xml',
        'views/rescue_offer_views.xml',
        'views/rescue_menus.xml',
        'views/website_templates.xml',
        'data/rescue_partner_data.xml',
        'data/publish_sample_offer.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
