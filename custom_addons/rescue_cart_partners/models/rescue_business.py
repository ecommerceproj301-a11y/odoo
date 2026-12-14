from odoo import api, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import email_normalize

BUSINESS_TYPES = [
    ('bakery', 'Bakery'),
    ('cafe', 'Café'),
    ('restaurant', 'Restaurant'),
    ('dessert', 'Dessert Shop'),
    ('grocery', 'Grocery Store'),
]


class RescueBusiness(models.Model):
    _name = 'rescue.business'
    _description = 'RescueCart Partner Business'
    _inherit = ['mail.thread', 'mail.activity.mixin']
    _order = 'name'

    _name_uniq = models.Constraint(
        'UNIQUE(name)',
        'A business with this name is already registered.',
    )
    _check_opening_hours = models.Constraint(
        'CHECK(closing_hour > opening_hour)',
        'The closing hour must be after the opening hour.',
    )

    name = fields.Char(string='Business Name', required=True, tracking=True)
    business_type = fields.Selection(BUSINESS_TYPES, required=True, default='bakery', tracking=True)
    logo = fields.Image(max_width=256, max_height=256)
    description = fields.Text()
    color = fields.Integer()
    active = fields.Boolean(default=True)

    contact_name = fields.Char(string='Contact Person')
    phone = fields.Char()
    email = fields.Char()
    street = fields.Char()
    city = fields.Char(default='Cairo')

    opening_hour = fields.Float(default=8.0)
    closing_hour = fields.Float(default=22.0)
    offers_pickup = fields.Boolean(string='Click & Collect', default=True)
    offers_delivery = fields.Boolean(string='Delivery')

    state = fields.Selection(
        selection=[
            ('pending', 'Pending Approval'),
            ('approved', 'Approved'),
            ('rejected', 'Rejected'),
        ],
        default='pending',
        required=True,
        tracking=True,
        copy=False,
    )
    application_date = fields.Datetime(default=fields.Datetime.now, readonly=True, copy=False)
    approval_date = fields.Datetime(readonly=True, copy=False)
    rejection_reason = fields.Text(tracking=True, copy=False)
    partner_id = fields.Many2one('res.partner', string='Contact Record', readonly=True, copy=False)

    offer_ids = fields.One2many('rescue.offer', 'business_id', string='Surplus Offers')
    offer_count = fields.Integer(compute='_compute_offer_stats')
    live_offer_count = fields.Integer(string='Live Offers', compute='_compute_offer_stats')
    currency_id = fields.Many2one(
        'res.currency', required=True, default=lambda self: self.env.company.currency_id,
    )
    total_savings = fields.Monetary(
        string='Customer Savings', compute='_compute_offer_stats',
        help="Money saved by customers on this business's published and sold-out offers.",
    )

    @api.depends('offer_ids.state', 'offer_ids.savings_amount')
    def _compute_offer_stats(self):
        for business in self:
            offers = business.offer_ids
            business.offer_count = len(offers)
            business.live_offer_count = len(offers.filtered(lambda o: o.state == 'published'))
            business.total_savings = sum(
                offers.filtered(lambda o: o.state in ('published', 'sold_out')).mapped('savings_amount')
            )

    @api.constrains('email')
    def _check_email(self):
        for business in self:
            if business.email and not email_normalize(business.email):
                raise ValidationError(self.env._("%s is not a valid email address.", business.email))

    def action_approve(self):
        for business in self:
            if business.state != 'pending':
                raise UserError(self.env._("Only pending applications can be approved."))
            if not business.partner_id:
                business.partner_id = self.env['res.partner'].create(business._prepare_partner_values())
        self.write({
            'state': 'approved',
            'approval_date': fields.Datetime.now(),
            'rejection_reason': False,
        })

    def action_reject(self):
        for business in self:
            if business.state != 'pending':
                raise UserError(self.env._("Only pending applications can be rejected."))
            if not business.rejection_reason:
                raise UserError(self.env._(
                    "Write the reason in the Rejection Reason field before rejecting %s.", business.name,
                ))
        self.state = 'rejected'

    def action_reset_to_pending(self):
        if self.offer_ids.filtered(lambda o: o.state == 'published'):
            raise UserError(self.env._("End the live offers of this business before reviewing it again."))
        self.write({'state': 'pending', 'approval_date': False})

    def action_view_offers(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': self.env._("Surplus Offers"),
            'res_model': 'rescue.offer',
            'view_mode': 'list,kanban,form',
            'domain': [('business_id', '=', self.id)],
            'context': {'default_business_id': self.id},
        }

    def _prepare_partner_values(self):
        self.ensure_one()
        return {
            'name': self.name,
            'is_company': True,
            'phone': self.phone,
            'email': self.email,
            'street': self.street,
            'city': self.city,
            'country_id': self.env.ref('base.eg').id,
            'image_1920': self.logo,
        }
