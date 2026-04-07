# MotoSpare — Vehicle-aware spare-parts commerce prototype

MotoSpare is a Django project for browsing car and bike spare parts. The enhanced MCA demo adds fitment-based discovery, inventory-aware cart/checkout, persistent demo orders, order lookup, and an operations overview.

## Run on Windows / VS Code

Start **MySQL** in the XAMPP Control Panel first, then create the database once (phpMyAdmin, SQL tab):

```sql
CREATE DATABASE motospare CHARACTER SET utf8mb4;
```

The app connects to `127.0.0.1:3306` as `root` with no password. To change that, set `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD` or `DB_NAME` as environment variables.

Open this folder in VS Code. In PowerShell:

```powershell
py -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py createsuperuser
python manage.py runserver
```

If PowerShell activation is blocked, use Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

Open `http://127.0.0.1:8000/`.

## Main routes

- `/` — storefront and featured products
- `/search/` — catalogue search and filters
- `/fitment/` — make/model/year compatibility finder
- `/checkout/` — session cart, stock validation and checkout form (login needed to place an order)
- `/account/signup/`, `/account/login/` — customer accounts
- `/orders/` — the logged-in customer's own orders
- `/orders/lookup/` — order lookup using order number + checkout email
- `/operations/` — local demo operations overview
- `/admin/` — Django Admin product/order management

## Demonstration data

Run `python manage.py seed_demo_data` to build a 250-item demo catalogue across popular Indian-market cars, bikes and scooters (about 40 vehicle models). New sample entries are marked as demo records and are **not manufacturer-confirmed compatibility data**. Original catalogue records are preserved, category illustrations are original local SVG artwork, and the command is safe to run repeatedly. Sample prices and compatibility ranges are not retail quotes or OEM fitment claims.

## Implemented capabilities

- Search across part name, brand, description and vehicle fitment text.
- Filter by category, vehicle type, brand, maximum price and stock availability.
- Dynamic fitment dropdowns populated from structured catalogue data.
- Compatibility filtering by make, model and year range.
- Product detail and related-parts pages.
- Customer sign-up and login with Django session authentication and hashed passwords.
- Vehicles stored in their own table; each part links to its vehicle with a foreign key.
- Session cart with quantity checks against inventory.
- Checkout creates persistent order and line-item records, checks stock again, and decrements inventory in a database transaction.
- Demo order lookup, status administration, low-stock view and basic operations metrics.
- Django Admin filters/search and automated feature tests.

## Important scope and safety notes

- This is a local academic prototype, not production e-commerce software.
- Payment options are simulated. No card number, CVV or banking credentials are requested or processed.
- There is no live carrier integration; order lookup displays the status maintained by the administrator.
- Product fitment and “verified” status are only as reliable as the data entered by the administrator. Demo rows must be checked against OEM documentation before any real-world use.
- Before deployment, configure a strong environment-provided `DJANGO_SECRET_KEY`, set `DJANGO_DEBUG=0`, configure allowed hosts, use a production database, enforce HTTPS, and review authentication/authorization, privacy and payment requirements.

## Tests

MySQL must be running. Django creates and removes its own test database.

```powershell
python manage.py test
```

## Suggested MCA review demonstration

1. Run migrations and `seed_demo_data`.
2. Open Vehicle Fitment Finder, choose Honda → SP 125 → 2024, and show matching demo products.
3. Add an item, try a quantity beyond stock, and show the validation response.
4. Create an account, then place a demo order with sample contact details; observe the order number and stock deduction.
5. Look up the order with the same email and order number.
6. Open Operations and Django Admin to show low-stock monitoring and order-status updates.
