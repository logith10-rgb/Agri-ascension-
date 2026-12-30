# Agri Ascension — Full-stack MVP

A responsive farmer-facing web app built with Flask, SQLite, HTML, CSS and JavaScript. The five bottom tabs remain Home, Market, Rental, Schemes and Wallet. Equipment Store and savings goals live inside Wallet.

## Included
- Farmer registration/login with password hashing and server-side sessions
- Product catalogue, category/brand/search/price filters
- Savings goals and recorded demo top-ups
- Equipment rental requests with date/time slot and ₹100 demo token record
- Farmer marketplace listings
- Government scheme information links
- SQLite database auto-created on first run

## Run locally
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Deploy to Render
1. Create a GitHub repository and upload this folder.
2. In Render, choose **New → Blueprint** and connect that repository.
3. Render reads `render.yaml`, installs dependencies, starts Gunicorn, generates `SECRET_KEY`, and mounts a persistent disk for SQLite.
4. After deployment, open the generated `onrender.com` URL and test registration, savings and bookings.
5. For multi-instance production, migrate from SQLite to managed PostgreSQL.

## Demo vs production boundaries
- Prices and product availability are sample listings and must be verified with sellers.
- Savings top-ups are database demo records, not bank transfers or real wallet funds.
- Rental requests are stored, but the ₹100 token is **not charged** and driver assignment is not connected.
- Login uses a password, not SMS OTP. SMS OTP, payment gateway, live inventory, notifications and driver tracking require external provider credentials and integration.
- Before public production use, configure HTTPS, a strong secret, persistent database, backups, CSRF protection, rate limiting, privacy terms and appropriate validation/security review.
