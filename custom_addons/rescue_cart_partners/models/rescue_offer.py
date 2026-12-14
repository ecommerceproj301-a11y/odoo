from datetime import timedelta

from odoo import Command, api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import format_duration

OFFER_STATES = [
    ('draft', 'Draft'),
    ('submitted', 'Submitted'),
    ('approved', 'Approved'),
    ('published', 'Published'),
    ('sold_out', 'Sold Out'),
    ('expired', 'Expired'),
    ('cancelled', 'Cancelled'),
]


class RescueOffer(models.Model):
    _name = 'rescue.offer'
    _description = 'Surplus Offer'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'expiry_datetime, id desc'

    _check_quantity = models.Constraint(
        'CHECK(quantity > 0)',
        'The surplus quantity must be at least 1.',
    )
    _check_discount = models.Constraint(
        'CHECK(discount_percent > 0 AND discount_percent <= 90)',
        'The discount must be more than 0% and at most 90%.',
    )
    _check_pickup_window = models.Constraint(
        'CHECK(pickup_end > pickup_start)',
        'The pickup window must end after it starts.',
    )

    name = fields.Char(string='Reference', required=True, readonly=True, copy=False, default='New')
    state = fields.Selection(OFFER_STATES, default='draft', required=True, tracking=True, copy=False)
    color = fields.Integer()
    notes = fields.Html()

    business_id = fields.Many2one(
        'rescue.business', string='Business', required=True, index=True, tracking=True,
        domain=[('state', '=', 'approved')],
    )
    business_type = fields.Selection(related='business_id.business_type', store=True)
    product_id = fields.Many2one(
        'product.product', string='Product', required=True, tracking=True,
        domain=[('sale_ok', '=', True), ('is_storable', '=', True)],
    )
    product_categ_id = fields.Many2one(related='product_id.categ_id', store=True, string='Product Category')
    image_128 = fields.Image(related='product_id.image_128')
    quantity = fields.Integer(string='Surplus Quantity', default=1, required=True, tracking=True)

    currency_id = fields.Many2one(
        'res.currency', required=True, default=lambda self: self.env.company.currency_id,
    )
    original_price = fields.Monetary(
        compute='_compute_original_price', store=True, readonly=False, required=True, precompute=True,
        help="Regular price of the product, before the rescue discount.",
    )
    discount_percent = fields.Float(string='Discount (%)', default=30.0, required=True, tracking=True)
    discounted_price = fields.Monetary(
        string='Rescue Price', compute='_compute_discounted_price', store=True, precompute=True,
    )
    savings_amount = fields.Monetary(
        string='Customer Savings', compute='_compute_savings_amount', store=True, precompute=True,
        help="What customers save if the whole surplus is sold.",
    )

    expiry_datetime = fields.Datetime(
        string='Best Before', required=True, tracking=True,
        default=lambda self: fields.Datetime.now() + timedelta(hours=12),
    )
    pickup_start = fields.Float(default=18.0)
    pickup_end = fields.Float(default=22.0)
    published_date = fields.Datetime(readonly=True, copy=False)
    sold_quantity = fields.Float(compute='_compute_sold_quantity', help="Quantity ordered since publication.")

    @api.depends('product_id')
    def _compute_original_price(self):
        for offer in self:
            product = offer.product_id
            offer.original_price = product.compare_list_price or product.list_price

    @api.depends('original_price', 'discount_percent', 'currency_id')
    def _compute_discounted_price(self):
        for offer in self:
            offer.discounted_price = offer.currency_id.round(
                offer.original_price * (1 - offer.discount_percent / 100)
            )

    @api.depends('original_price', 'discounted_price', 'quantity')
    def _compute_savings_amount(self):
        for offer in self:
            offer.savings_amount = (offer.original_price - offer.discounted_price) * offer.quantity

    @api.depends('product_id', 'published_date', 'state')
    def _compute_sold_quantity(self):
        for offer in self:
            if not offer.published_date:
                offer.sold_quantity = 0.0
                continue
            lines = self.env['sale.order.line'].sudo().search([
                ('product_id', '=', offer.product_id.id),
                ('order_id.state', '=', 'sale'),
                ('create_date', '>=', offer.published_date),
            ])
            offer.sold_quantity = sum(lines.mapped('product_uom_qty'))

    @api.constrains('business_id')
    def _check_business_approved(self):
        for offer in self:
            if offer.business_id.state != 'approved':
                raise ValidationError(self.env._(
                    "%s is not an approved partner yet, so it cannot offer surplus.", offer.business_id.name,
                ))

    @api.constrains('pickup_start', 'pickup_end', 'business_id')
    def _check_pickup_within_opening_hours(self):
        for offer in self:
            business = offer.business_id
            if offer.pickup_start < business.opening_hour or offer.pickup_end > business.closing_hour:
                raise ValidationError(self.env._(
                    "The pickup window must fall within the opening hours of %(business)s (%(open)s - %(close)s).",
                    business=business.name,
                    open=format_duration(business.opening_hour),
                    close=format_duration(business.closing_hour),
                ))

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get('name', 'New') == 'New':
                vals['name'] = self.env['ir.sequence'].next_by_code('rescue.offer') or 'New'
        return super().create(vals_list)

    # Workflow

    def _ensure_state(self, allowed_states, action):
        labels = dict(OFFER_STATES)
        for offer in self:
            if offer.state not in allowed_states:
                raise UserError(self.env._(
                    "%(offer)s cannot be %(action)s while it is %(state)s.",
                    offer=offer.name, action=action, state=labels[offer.state],
                ))

    def _ensure_not_expired(self):
        for offer in self:
            if offer.expiry_datetime <= fields.Datetime.now():
                raise UserError(self.env._(
                    "%s is past its Best Before date. Update the date or cancel the offer.", offer.name,
                ))

    def action_submit(self):
        self._ensure_state(['draft'], self.env._("submitted"))
        self._ensure_not_expired()
        self.state = 'submitted'

    def action_approve(self):
        self._ensure_state(['submitted'], self.env._("approved"))
        self.state = 'approved'

    def action_publish(self):
        self._ensure_state(['approved'], self.env._("published"))
        self._ensure_not_expired()
        for offer in self:
            live_offer = self.search([
                ('product_id', '=', offer.product_id.id),
                ('state', '=', 'published'),
                ('id', '!=', offer.id),
            ], limit=1)
            if live_offer:
                raise UserError(self.env._(
                    "%(product)s already has a live offer (%(offer)s). End it before publishing a new one.",
                    product=offer.product_id.display_name, offer=live_offer.name,
                ))
        self._add_to_shop()
        self.write({'state': 'published', 'published_date': fields.Datetime.now()})

    def action_mark_sold_out(self):
        self._ensure_state(['published'], self.env._("marked as sold out"))
        self._remove_from_shop()
        self.state = 'sold_out'

    def action_expire(self):
        self._ensure_state(['published'], self.env._("expired"))
        self._remove_from_shop()
        self.state = 'expired'

    def action_cancel(self):
        self._ensure_state(['draft', 'submitted', 'approved', 'published'], self.env._("cancelled"))
        self.filtered(lambda o: o.state == 'published')._remove_from_shop()
        self.state = 'cancelled'

    def action_reset_to_draft(self):
        self._ensure_state(['cancelled', 'expired'], self.env._("reset to draft"))
        self.write({'state': 'draft', 'published_date': False})

    def _add_to_shop(self):
        """List the product at the rescue price in Last Chance Deals and put the surplus in stock."""
        last_chance = self.env.ref('rescue_cart_shop.public_category_last_chance')
        stock_location = self.env.ref('stock.warehouse0').lot_stock_id
        quants = self.env['stock.quant'].sudo()
        for offer in self:
            product = offer.product_id.sudo()
            product.write({
                'list_price': offer.discounted_price,
                'compare_list_price': offer.original_price,
                'is_published': True,
                'public_categ_ids': [Command.link(last_chance.id)],
            })
            quant = quants._gather(product, stock_location, strict=True)[:1]
            if quant:
                quant.inventory_quantity = quant.quantity + offer.quantity
            else:
                quant = quants.create({
                    'product_id': product.id,
                    'location_id': stock_location.id,
                    'inventory_quantity': offer.quantity,
                })
            quant.action_apply_inventory()

    def _remove_from_shop(self):
        """Back to the regular price, out of Last Chance Deals."""
        last_chance = self.env.ref('rescue_cart_shop.public_category_last_chance')
        for offer in self:
            offer.product_id.sudo().write({
                'list_price': offer.original_price,
                'compare_list_price': 0.0,
                'public_categ_ids': [Command.unlink(last_chance.id)],
            })

    @api.model
    def _rescue_cart_publish_sample_offer(self):
        """Put the sample sourdough offer on the shop so the countdown banner is visible."""
        offer = self.env.ref('rescue_cart_partners.offer_sourdough_loaf', raise_if_not_found=False)
        if not offer or offer.state != 'approved':
            return
        if not offer.expiry_datetime or offer.expiry_datetime <= fields.Datetime.now() + timedelta(hours=6):
            offer.expiry_datetime = fields.Datetime.now() + timedelta(hours=36)
        offer.action_publish()
