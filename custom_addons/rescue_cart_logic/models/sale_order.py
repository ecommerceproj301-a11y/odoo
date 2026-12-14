from odoo import api, fields, models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    rescue_savings_amount = fields.Monetary(
        string='Rescue Savings', compute='_compute_rescue_savings',
        help="What the customer saves compared to regular prices.",
    )
    rescue_item_count = fields.Integer(string='Rescued Items', compute='_compute_rescue_savings')

    @api.depends('order_line.price_unit', 'order_line.product_uom_qty', 'order_line.product_id')
    def _compute_rescue_savings(self):
        for order in self:
            savings = 0.0
            items = 0
            for line in order.order_line.filtered(lambda l: not l.display_type):
                regular_price = line.product_id.compare_list_price
                if regular_price > line.price_unit:
                    savings += (regular_price - line.price_unit) * line.product_uom_qty
                    items += int(line.product_uom_qty)
            order.rescue_savings_amount = savings
            order.rescue_item_count = items

    def _action_confirm(self):
        res = super()._action_confirm()
        self.env['rescue.offer'].sudo().search([
            ('state', '=', 'published'),
            ('product_id', 'in', self.order_line.product_id.ids),
        ])._check_sold_out()
        return res
