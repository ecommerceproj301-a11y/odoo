from odoo import fields, models
from odoo.tools import format_duration


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    # Plain values (no link to rescue.offer) so website visitors can read them
    rescue_offer_expiry = fields.Datetime(compute='_compute_rescue_offer', compute_sudo=True)
    rescue_offer_ends_in = fields.Char(compute='_compute_rescue_offer', compute_sudo=True)
    rescue_offer_business = fields.Char(compute='_compute_rescue_offer', compute_sudo=True)
    rescue_offer_pickup = fields.Char(compute='_compute_rescue_offer', compute_sudo=True)

    def _compute_rescue_offer(self):
        offers = self.env['rescue.offer'].search([
            ('state', '=', 'published'),
            ('product_id.product_tmpl_id', 'in', self.ids),
        ])
        offer_by_template = {offer.product_id.product_tmpl_id.id: offer for offer in offers}
        now = fields.Datetime.now()
        for template in self:
            offer = offer_by_template.get(template.id)
            if not offer:
                template.rescue_offer_expiry = False
                template.rescue_offer_ends_in = False
                template.rescue_offer_business = False
                template.rescue_offer_pickup = False
                continue
            minutes_left = max(int((offer.expiry_datetime - now).total_seconds() // 60), 0)
            template.rescue_offer_expiry = offer.expiry_datetime
            if minutes_left >= 48 * 60:
                template.rescue_offer_ends_in = self.env._("%s days", minutes_left // (24 * 60))
            else:
                template.rescue_offer_ends_in = "%dh %02dm" % divmod(minutes_left, 60)
            template.rescue_offer_business = offer.business_id.name
            template.rescue_offer_pickup = "%s - %s" % (
                format_duration(offer.pickup_start), format_duration(offer.pickup_end),
            )
