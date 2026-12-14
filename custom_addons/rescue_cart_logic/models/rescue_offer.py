from odoo import api, fields, models

# (hours left before Best Before, minimum discount %), checked from the most urgent step
DISCOUNT_LADDER = ((6, 50.0), (24, 40.0))


class RescueOffer(models.Model):
    _inherit = 'rescue.offer'

    _check_max_discount = models.Constraint(
        'CHECK(max_discount_percent > 0 AND max_discount_percent <= 90)',
        'The maximum discount must be more than 0% and at most 90%.',
    )

    auto_discount = fields.Boolean(
        string='Smart Discount', default=True,
        help="Raise the discount automatically as the Best Before date gets closer: "
             "at least 40% in the last 24 hours and at least 50% in the last 6 hours.",
    )
    max_discount_percent = fields.Float(string='Maximum Discount (%)', default=60.0)
    hours_left = fields.Float(compute='_compute_hours_left', help="Hours until the Best Before date.")

    @api.depends('expiry_datetime')
    def _compute_hours_left(self):
        now = fields.Datetime.now()
        for offer in self:
            seconds = (offer.expiry_datetime - now).total_seconds() if offer.expiry_datetime else 0
            offer.hours_left = max(seconds / 3600, 0.0)

    def _get_smart_discount(self, now):
        """Discount the offer should have at `now`; never lower than the current one."""
        self.ensure_one()
        hours_left = (self.expiry_datetime - now).total_seconds() / 3600
        for hours, minimum_discount in DISCOUNT_LADDER:
            if hours_left <= hours:
                return max(self.discount_percent, min(minimum_discount, self.max_discount_percent))
        return self.discount_percent

    def _apply_smart_discount(self, now=None):
        now = now or fields.Datetime.now()
        for offer in self.filtered('auto_discount'):
            new_discount = offer._get_smart_discount(now)
            if new_discount <= offer.discount_percent:
                continue
            old_discount = offer.discount_percent
            offer.discount_percent = new_discount
            offer.product_id.sudo().list_price = offer.discounted_price
            offer.message_post(body=self.env._(
                "Smart discount: %(old)s%% to %(new)s%% with %(left)s left before Best Before.",
                old=round(old_discount), new=round(new_discount),
                left="%dh %02dm" % divmod(int((offer.expiry_datetime - now).total_seconds() // 60), 60),
            ))

    def _check_sold_out(self):
        """Mark live offers sold out once confirmed orders have reserved all the stock."""
        for offer in self.filtered(lambda o: o.state == 'published'):
            if offer.product_id.virtual_available <= 0:
                offer.action_mark_sold_out()
                offer.message_post(body=self.env._("Sold out: every unit has been ordered."))

    def action_publish(self):
        res = super().action_publish()
        self._apply_smart_discount()
        return res

    @api.model
    def _cron_update_live_offers(self):
        now = fields.Datetime.now()
        live_offers = self.search([('state', '=', 'published')])

        expired = live_offers.filtered(lambda o: o.expiry_datetime <= now)
        for offer in expired:
            offer.action_expire()
            offer.message_post(body=self.env._("Expired automatically: the Best Before date has passed."))

        remaining = live_offers - expired
        remaining._check_sold_out()
        remaining.filtered(lambda o: o.state == 'published')._apply_smart_discount(now)
