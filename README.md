# Cloud-Based Online Banking Simulation System

A BCA Cloud Computing mini-project demonstrating a cloud-ready web banking simulation using Flask, SQLAlchemy and PostgreSQL (or SQLite for local development).

## Features
- User registration and login with password hashing
- Demo account balance
- Deposit and withdrawal simulation
- Transfers between registered demo accounts
- Transaction history
- Database-backed persistence
- Render deployment configuration

## Run locally
1. Install Python 3.10 or newer.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`
4. Run: `python app.py`
5. Open `http://127.0.0.1:5000`

SQLite is used by default. Set `DATABASE_URL` to a PostgreSQL connection string for a hosted database. Set a strong random `SECRET_KEY` in the environment before deployment.

## Demo
Register two users in separate browser sessions (or log out/in). Each new account starts with a simulated ₹5,000. Use the second account number shown on its dashboard to test transfers.

## Deploy
This repository includes `render.yaml` and `Procfile` for a Render-style deployment. Create a new web service from the Git repository and review the generated environment variables and database resource before deploying.

## Important security notice
This is an academic simulation, not a production banking product. Do not enter real personal, banking or payment information. It does not integrate with payment rails, KYC, OTP, card networks or regulated banking infrastructure. A production system would require security review, CSRF protection, rate limiting, audit controls, secrets management, monitoring, backups and compliance work.
