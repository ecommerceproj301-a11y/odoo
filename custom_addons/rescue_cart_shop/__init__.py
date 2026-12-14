from . import models

INITIAL_STOCK = {
    'product_croissant_box': 12,
    'product_cinnamon_rolls_box': 8,
    'product_sourdough_loaf': 10,
    'product_chocolate_muffin': 20,
    'product_donut_box': 9,
    'product_cookies_box': 15,
    'product_chocolate_cake_slice': 6,
    'product_cheese_sandwich': 10,
    'product_chicken_wrap': 7,
    'product_coffee': 50,
    'product_orange_juice': 40,
    'product_fresh_juice': 30,
}


def post_init_hook(env):
    """Put the day's surplus quantities in the Fresh Bites store."""
    location = env.ref('stock.warehouse0').lot_stock_id
    quants = env['stock.quant']
    for xmlid, quantity in INITIAL_STOCK.items():
        product = env.ref(f'rescue_cart_shop.{xmlid}')
        quants |= quants.with_context(inventory_mode=True).create({
            'product_id': product.id,
            'location_id': location.id,
            'inventory_quantity': quantity,
        })
    quants.action_apply_inventory()
