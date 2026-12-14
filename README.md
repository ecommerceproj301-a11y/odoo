# RescueCart

RescueCart is a surplus-food marketplace. Bakeries and cafés list food that is still good but will not sell at full price. Customers buy it at a discount, then pick it up or get it delivered. The pilot shop is **Fresh Bites** in Maadi, Cairo. Prices are in Egyptian pounds (EGP).

This repository is the Phase 2 build: the shop, the partner workflow, the discount rules, and the dashboard, written as Odoo 20 modules. It does not contain the Odoo framework itself. Odoo 20 Community stays on the machine that runs the site. These folders are copied into that checkout under `custom_addons/`, and the Docker files sit at the root of that checkout.

## Modules

| Module | What it does |
|---|---|
| `rescue_cart_shop` | Catalogue, categories, Last Chance prices, stock, pickup, Cairo delivery, card payment (test) and pay at pickup, wishlist, compare, reviews, loyalty, homepage, colours, logo and favicon |
| `rescue_cart_partners` | Partner businesses and surplus offers, approval workflow, back-office menus, and the public "Partner with us" page |
| `rescue_cart_logic` | Discounts that rise as the Best Before time gets closer, automatic expiry, sold-out when stock is ordered, countdown on the product page, and a savings line in the cart |
| `rescue_cart_dashboard` | Back-office dashboard: top-selling products and abandoned carts, with a button that opens the recovery email |

`rescue_cart_shop` also installs the Egyptian chart of accounts so the company currency stays EGP and card payments have a journal to post to.

## Course requirements

| # | Requirement | Where it is |
|---|---|---|
| 1 | Products, categories, payment, shipping, cart, favourites | `rescue_cart_shop` |
| 2 | Database connected to the development environment | Docker Compose, database `rescuecart` on PostgreSQL 16 |
| 3 | Custom menu with its own fields | Website → Configuration → RescueCart |
| 4 | Workflow on that menu | Offers: Draft → Submitted → Approved → Published → Sold out / Expired. Businesses: Pending → Approved or Rejected |
| 5 | Form with several groups | Both forms have four groups |
| 6 | Filters and group-by | Search views on businesses and offers |
| 7 | Custom CSS, no prebuilt theme | `rescue_cart_shop/static/src/scss/rescue_cart.scss` |
| 8 | Custom website icon stored in the database | Logo and favicon applied by `models/website.py` |
| 9 | New business logic | `rescue_cart_logic`: smart discount, expiry, sold-out |
| 10 | Bonus dashboard | `rescue_cart_dashboard`: top sellers and abandoned-cart recovery |

## Shop contents

Twelve products, each with one variant. Six public categories: Last Chance Deals, Croissants & Bakery, Muffins & Donuts, Cookies & Cakes, Sandwiches & Meals, and Drinks.

Last Chance examples:

| Product | Regular | Rescue price |
|---|---|---|
| Croissant Box | 150 | 90 |
| Chocolate Muffin | 60 | 40 |
| Donut Box | 120 | 80 |
| Cookies Box | 100 | 70 |

Cross-sell: Croissant and Donut suggest coffee, Muffin suggests orange juice, Cheese Sandwich suggests fresh juice.

Shipping: pick up at Fresh Bites, or local delivery in Cairo for 30 EGP (free over 300 EGP).

Payment: card in test mode, or pay at pickup.

Loyalty: 1 Rescue Point per 10 EGP. 50 points take 25 EGP off the order.

Wishlist, product comparison, and reviews are turned on. Comparison uses three attributes: diet, portion, and best before.

## Business rules

A scheduled job runs every 10 minutes on published offers:

- More than 24 hours left: the offer keeps the discount the business chose.
- 24 hours or less: the discount rises to at least 40%.
- 6 hours or less: the discount rises to at least 50%.
- The discount never goes down, and it never passes that offer's maximum (default 60%).
- After the Best Before time, the offer expires, leaves Last Chance Deals, and the regular price comes back.
- When a confirmed order uses up the stock, the offer is marked sold out immediately.

The product page shows how long the offer has left and the pickup window. The cart shows how many items were rescued and how much was saved against regular prices.

## How to run

These files belong at the root of an Odoo 20 Community source tree that is already set up to build with the included `Dockerfile`. From that folder:

```bash
cp .env.example .env
docker compose up -d --build
```

On Windows PowerShell, copy the env file with `copy .env.example .env`.

The first build takes several minutes. Then open:

- Shop: http://localhost:8069/shop
- Back office: http://localhost:8069/web/login

Log in with **admin** / **admin**.

The startup database is `rescuecart`. Demo data is off, so Odoo's sample products are not loaded. The four RescueCart modules are installed on first start.

Useful commands, run from the Odoo source folder:

```bash
docker compose logs -f odoo
docker compose restart odoo
docker compose exec odoo /opt/odoo/odoo-bin -d rescuecart -u rescue_cart_shop,rescue_cart_partners,rescue_cart_logic,rescue_cart_dashboard --stop-after-init --no-http
docker compose --profile tools up -d
```

The last command starts pgAdmin at http://localhost:5050 (`admin@rescuecart.local` / `admin` in `.env.example`). Change those passwords before any real deployment. The database manager password is `admin_passwd` in `config/odoo.conf`.

Python changes in `custom_addons` apply after `docker compose restart odoo`. XML and data changes need the module upgrade command above.

## Where to look in the back office

**Website → Configuration → RescueCart**

- **Dashboard** shows confirmed orders, revenue, savings against regular prices, the five best sellers, and abandoned carts. **Send recovery emails** opens Odoo's recovery message for carts that still have no follow-up.
- **Surplus Offers** is the offer workflow.
- **Partner Businesses** is the application workflow.

The public page for new partners is http://localhost:8069/partner-with-us.

## Sample records

Loaded once, so they are not recreated on upgrade:

- Businesses: Fresh Bites (approved), Sunrise Café (approved), Green Basket Grocery (pending).
- Offers: a sourdough loaf that is published so the countdown is visible, a chocolate cake slice waiting for approval, and a chicken wrap still in draft.
- Two confirmed shop orders and one abandoned cart (Nour Hassan, a donut box) so the dashboard is not empty.

The published sourdough offer expires about two days after the database is created. To show the countdown again, open that offer, set a later Best Before time, and publish it.

## Project layout

```
custom_addons/rescue_cart_shop/       shop, theme, branding
custom_addons/rescue_cart_partners/   businesses, offers, partner page
custom_addons/rescue_cart_logic/      smart discount, expiry, sold-out
custom_addons/rescue_cart_dashboard/  top sellers and abandoned carts
docker-compose.yml                    PostgreSQL 16, Odoo, optional pgAdmin
docker/entrypoint.sh                  creates the rescuecart database
config/odoo.conf                      server options
```
