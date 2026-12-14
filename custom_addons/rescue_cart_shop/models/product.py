from odoo import api, models
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes

PRODUCT_IMAGES = {
    'rescue_cart_shop.product_coffee': 'coffee.jpg',
    'rescue_cart_shop.product_orange_juice': 'orange_juice.jpg',
    'rescue_cart_shop.product_fresh_juice': 'fresh_juice.jpg',
    'rescue_cart_shop.product_croissant_box': 'croissant_box.jpg',
    'rescue_cart_shop.product_cinnamon_rolls_box': 'cinnamon_rolls.jpg',
    'rescue_cart_shop.product_sourdough_loaf': 'sourdough.jpg',
    'rescue_cart_shop.product_chocolate_muffin': 'chocolate_muffin.jpg',
    'rescue_cart_shop.product_donut_box': 'donut_box.jpg',
    'rescue_cart_shop.product_cookies_box': 'cookies_box.jpg',
    'rescue_cart_shop.product_chocolate_cake_slice': 'chocolate_cake.jpg',
    'rescue_cart_shop.product_cheese_sandwich': 'cheese_sandwich.jpg',
    'rescue_cart_shop.product_chicken_wrap': 'chicken_wrap.jpg',
}


class ProductProduct(models.Model):
    _inherit = 'product.product'

    @api.model
    def _rescue_cart_load_images(self):
        """Put the shop photos on the catalogue. Product data is loaded once, so a later
        file cannot set the picture through a normal record."""
        for xmlid, filename in PRODUCT_IMAGES.items():
            product = self.env.ref(xmlid, raise_if_not_found=False)
            if not product:
                continue
            with file_open('rescue_cart_shop/static/src/img/products/%s' % filename, 'rb') as image_file:
                product.image_1920 = BinaryBytes(image_file.read(), filename=filename)
