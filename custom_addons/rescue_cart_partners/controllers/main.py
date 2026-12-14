from odoo import http
from odoo.http import request
from odoo.tools import email_normalize

from odoo.addons.rescue_cart_partners.models.rescue_business import BUSINESS_TYPES

REQUIRED_FIELDS = ('name', 'business_type', 'contact_name', 'phone', 'email', 'opening_hour', 'closing_hour')


class PartnerWithUs(http.Controller):

    @http.route('/partner-with-us', type='http', auth='public', website=True, sitemap=True)
    def partner_with_us(self, **kwargs):
        return request.render('rescue_cart_partners.partner_with_us', self._prepare_page_values())

    @http.route('/partner-with-us/submit', type='http', auth='public', website=True, methods=['POST'], sitemap=False)
    def partner_with_us_submit(self, **post):
        errors, values = self._validate_application(post)
        if errors:
            return request.render(
                'rescue_cart_partners.partner_with_us', self._prepare_page_values(post, errors),
            )
        business = request.env['rescue.business'].sudo().create(values)
        business.message_post(body=request.env._("Application submitted from the website."))
        return request.render('rescue_cart_partners.partner_with_us_thanks', {'business': business})

    def _prepare_page_values(self, post=None, errors=None):
        return {
            'business_types': BUSINESS_TYPES,
            'partners': request.env['rescue.business'].sudo().search([('state', '=', 'approved')]),
            'post': post or {},
            'errors': errors or {},
        }

    def _validate_application(self, post):
        _ = request.env._
        errors = {}
        for field in REQUIRED_FIELDS:
            if not (post.get(field) or '').strip():
                errors[field] = _("This field is required.")

        name = (post.get('name') or '').strip()
        if name and request.env['rescue.business'].sudo().with_context(active_test=False).search_count(
            [('name', '=ilike', name)], limit=1,
        ):
            errors['name'] = _("A business with this name has already applied.")
        if post.get('business_type') and post['business_type'] not in dict(BUSINESS_TYPES):
            errors['business_type'] = _("Choose a business type from the list.")
        if post.get('email') and not email_normalize(post['email']):
            errors['email'] = _("Enter a valid email address.")

        opening = self._time_to_float(post.get('opening_hour'))
        closing = self._time_to_float(post.get('closing_hour'))
        if post.get('opening_hour') and opening is None:
            errors['opening_hour'] = _("Use the HH:MM format.")
        if post.get('closing_hour') and closing is None:
            errors['closing_hour'] = _("Use the HH:MM format.")
        if opening is not None and closing is not None and closing <= opening:
            errors['closing_hour'] = _("Closing time must be after opening time.")

        values = {
            'name': name,
            'business_type': post.get('business_type'),
            'contact_name': (post.get('contact_name') or '').strip(),
            'phone': (post.get('phone') or '').strip(),
            'email': (post.get('email') or '').strip(),
            'street': (post.get('street') or '').strip(),
            'city': (post.get('city') or '').strip() or 'Cairo',
            'description': (post.get('description') or '').strip(),
            'opening_hour': opening,
            'closing_hour': closing,
            'offers_pickup': bool(post.get('offers_pickup')),
            'offers_delivery': bool(post.get('offers_delivery')),
        }
        return errors, values

    @staticmethod
    def _time_to_float(value):
        """'18:30' -> 18.5, None when the value is not a valid time."""
        try:
            hours, minutes = (int(part) for part in (value or '').split(':'))
        except ValueError:
            return None
        if not (0 <= hours <= 23 and 0 <= minutes <= 59):
            return None
        return hours + minutes / 60
