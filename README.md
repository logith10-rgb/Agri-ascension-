# Agri Ascension

**Agri Ascension – One India. All Agricultural Products. One Marketplace.**

A deployable Flask + SQLAlchemy B2B marketplace foundation with multi-user registration, role selection, product listings, buyer offers, order creation, direct messages and a government-scheme directory.

## Run locally
1. Install Python 3.11 or newer.
2. `python -m venv .venv`
3. Activate it, then run `pip install -r requirements.txt`
4. `python app.py`
5. Open http://127.0.0.1:5000

SQLite is used locally. Set `DATABASE_URL` to a PostgreSQL connection string in production. Set a strong `SECRET_KEY` before deployment.

## Deploy on Render
Push this folder's contents to the root of a new GitHub repository. In Render, choose **New + → Blueprint**, select the repository and apply `render.yaml`. Render will provision the web service and PostgreSQL database.

## Current scope and honest limitations
This is a working marketplace foundation, not a finished regulated payments/logistics platform. Orders are recorded in the database; no money is collected. OTP/SMS, payment gateway, live courier tracking, document/KYC verification, image uploads, moderation, email notifications, audit logging, CSRF protection, rate limiting and production backup/monitoring still require integration and testing. Never collect card details directly in this app.
