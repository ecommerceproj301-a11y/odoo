from odoo import api, models


class ResCompany(models.Model):
    _inherit = 'res.company'

    @api.model
    def _rescue_cart_queue_egyptian_chart(self):
        """Load the Egyptian chart of accounts (journals for payments, EGP currency).

        On a new database the accounting module queues Odoo's generic chart before the company
        is Egyptian; that chart switches the currency to USD once all modules are loaded. The
        queued loader runs after the registry is ready, so replace it with the Egyptian one.
        """
        company = self.env.ref('base.main_company')
        if company.chart_template:
            return
        company_id = company.id

        def load_egyptian_chart(env):
            env['account.chart.template'].try_loading('eg', env['res.company'].browse(company_id))

        self.env.registry._auto_install_template = load_egyptian_chart

    @api.model
    def _rescue_cart_ensure_egp_pricelist(self):
        """Shop orders use an Egyptian-pound pricelist.

        The default pricelist is created in dollars, before the company currency is switched,
        and that is the list the website and the recovery email would keep using.
        """
        company = self.env.ref('base.main_company')
        egp = self.env.ref('base.EGP')
        pricelists = self.env['product.pricelist'].sudo().with_company(company)
        pricelist = pricelists.search([
            ('currency_id', '=', egp.id),
            ('company_id', 'in', [False, company.id]),
        ], limit=1)
        if not pricelist:
            pricelist = pricelists.create({
                'name': 'RescueCart (EGP)',
                'currency_id': egp.id,
                'company_id': company.id,
                'selectable': True,
            })
        else:
            pricelist.write({'selectable': True, 'active': True})
        pricelists.search([
            ('id', '!=', pricelist.id),
            ('currency_id', '!=', egp.id),
        ]).write({'selectable': False, 'active': False})

        orders = self.env['sale.order'].sudo()
        drafts = orders.search([
            ('website_id', '!=', False),
            ('state', 'in', ('draft', 'sent')),
            ('currency_id', '!=', egp.id),
        ])
        if drafts:
            drafts.write({'pricelist_id': pricelist.id})
        # Confirmed orders refuse a pricelist change. Their prices were typed in pounds
        # and never converted, so only the currency label needs correcting.
        confirmed = orders.search([
            ('website_id', '!=', False),
            ('state', 'in', ('sale', 'done')),
            ('currency_id', '!=', egp.id),
        ])
        if confirmed:
            self.env.cr.execute(
                "UPDATE sale_order SET pricelist_id = %s, currency_id = %s WHERE id IN %s",
                [pricelist.id, egp.id, tuple(confirmed.ids)],
            )
            self.env.cr.execute(
                "UPDATE sale_order_line SET currency_id = %s WHERE order_id IN %s",
                [egp.id, tuple(confirmed.ids)],
            )
            confirmed.invalidate_recordset()
