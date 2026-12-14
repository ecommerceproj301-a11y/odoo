from odoo import api, models
from odoo.exceptions import AccessError


class RescueDashboard(models.AbstractModel):
    _name = 'rescue.dashboard'
    _description = 'RescueCart shop dashboard'

    def _check_internal_user(self):
        if not self.env.user.has_group('base.group_user'):
            raise AccessError(self.env._("Only staff can open the RescueCart dashboard."))

    @api.model
    def get_data(self):
        """Numbers, the five best sellers, and the carts waiting for a recovery email."""
        self._check_internal_user()
        currency = self.env.company.currency_id
        money = currency.format
        Order = self.env['sale.order'].sudo()
        confirmed = Order.search([
            ('website_id', '!=', False),
            ('state', 'in', ('sale', 'done')),
        ])
        groups = self.env['sale.order.line'].sudo()._read_group(
            domain=[
                ('order_id.website_id', '!=', False),
                ('order_id.state', 'in', ('sale', 'done')),
                ('display_type', '=', False),
                ('is_delivery', '=', False),
                ('product_id', '!=', False),
            ],
            groupby=['product_id'],
            aggregates=['product_uom_qty:sum', 'price_subtotal:sum'],
            order='product_uom_qty:sum desc',
            limit=5,
        )
        top_qty = max((qty for _product, qty, _revenue in groups), default=0) or 1
        abandoned = Order.search([('is_abandoned_cart', '=', True)], order='date_order desc', limit=8)
        waiting = abandoned.filtered(lambda order: not order.cart_recovery_email_sent and order.partner_id.email)
        return {
            'currency': currency.name,
            'order_count': len(confirmed),
            'revenue': money(sum(confirmed.mapped('amount_total'))),
            'savings': money(sum(confirmed.mapped('rescue_savings_amount'))),
            'abandoned_count': len(abandoned),
            'abandoned_amount': money(sum(abandoned.mapped('amount_total'))),
            'waiting_count': len(waiting),
            'top_products': [{
                'id': product.id,
                'name': product.display_name,
                'qty': int(qty),
                'revenue': money(revenue),
                'share': round(100 * qty / top_qty),
            } for product, qty, revenue in groups],
            'abandoned_carts': [{
                'id': order.id,
                'name': order.name,
                'partner': order.partner_id.name,
                'email': order.partner_id.email or '',
                'amount': order.currency_id.format(order.amount_total),
                'since': order.date_order.strftime('%d %b %H:%M') if order.date_order else '',
                'email_sent': order.cart_recovery_email_sent,
            } for order in abandoned],
        }

    @api.model
    def action_recover_abandoned(self):
        """Open Odoo's recovery-email wizard for carts that have not been followed up."""
        self._check_internal_user()
        orders = self.env['sale.order'].search([
            ('is_abandoned_cart', '=', True),
            ('cart_recovery_email_sent', '=', False),
        ]).filtered('partner_id.email')
        if not orders:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': self.env._("Nothing to send"),
                    'message': self.env._("Every abandoned cart already has a follow-up, or the customer left no email address."),
                    'type': 'warning',
                    'sticky': False,
                },
            }
        # A raw window action from a model method skips the web client's cleanup,
        # which is what fills in `views`. Without it the recovery wizard cannot open.
        action = orders.action_recovery_email_send()
        view_id = action.get('view_id') or False
        action['views'] = [[view_id, 'form']]
        return action
