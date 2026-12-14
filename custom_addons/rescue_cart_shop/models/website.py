from odoo import api, models
from odoo.tools import file_open
from odoo.tools.binary import BinaryBytes


class Website(models.Model):
    _inherit = 'website'

    @api.model
    def _rescue_cart_apply_branding(self):
        """Replace the default Odoo logo and icon. The website record is noupdate, so a
        normal data record cannot change it after install."""
        website = self.env.ref('base.default_website')
        self.env['ir.attachment'].search([
            ('res_model', '=', 'website'),
            ('res_id', '=', website.id),
            ('res_field', 'in', ('logo', 'favicon')),
        ]).unlink()
        with file_open('rescue_cart_shop/static/src/img/logo.svg', 'rb') as logo_file:
            logo = BinaryBytes(logo_file.read(), filename='logo.svg')
        with file_open('rescue_cart_shop/static/src/img/favicon.png', 'rb') as icon_file:
            favicon = BinaryBytes(icon_file.read(), filename='favicon.ico')
        website.write({
            'name': 'RescueCart',
            'logo': logo,
            'favicon': favicon,
        })
        # Header snippets are copied into the website, so the sample phone survives a template change.
        for view in self.env['ir.ui.view'].search([('arch_db', 'ilike', '555-555-5556')]):
            view.arch = (view.arch
                .replace('tel:+1 555-555-5556', 'tel:+20223580000')
                .replace('+1 555-555-5556', '+20 2 2358 0000')
                .replace('mailto:info@yourcompany.example.com', 'mailto:hello@rescuecart.eg')
                .replace('info@yourcompany.example.com', 'hello@rescuecart.eg'))
