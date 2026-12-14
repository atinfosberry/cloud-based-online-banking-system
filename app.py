import os
from decimal import Decimal, InvalidOperation
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-development-key")
db_url = os.environ.get("DATABASE_URL", "sqlite:///banking.db")
if db_url.startswith("postgres://"):
    db_url = db_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = db_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    account_number = db.Column(db.String(16), unique=True, nullable=False)
    balance_paise = db.Column(db.Integer, nullable=False, default=0)

class Transaction(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    kind = db.Column(db.String(20), nullable=False)
    amount_paise = db.Column(db.Integer, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    created_at = db.Column(db.DateTime, server_default=db.func.now(), nullable=False)

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def amount_to_paise(value):
    try:
        amount = Decimal(value).quantize(Decimal("0.01"))
        if amount <= 0 or amount > Decimal("1000000"):
            raise ValueError
        return int(amount * 100)
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Enter a valid amount greater than ₹0 and not more than ₹10,00,000.")

def current_user():
    return db.session.get(User, session.get("user_id"))

@app.route("/")
def index():
    return redirect(url_for("dashboard") if "user_id" in session else url_for("login"))

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("full_name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or len(name) > 100 or "@" not in email or len(password) < 8:
            flash("Enter a name, valid email and password of at least 8 characters.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account with that email already exists.", "danger")
            return render_template("register.html")
        account_no = str(100000000000 + User.query.count() + 1)
        user = User(full_name=name, email=email, password_hash=generate_password_hash(password),
                    account_number=account_no, balance_paise=500000)
        db.session.add(user)
        db.session.commit()
        flash("Account created with a demo opening balance of ₹5,000. Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, request.form.get("password", "")):
            session.clear()
            session["user_id"] = user.id
            return redirect(url_for("dashboard"))
        flash("Invalid email or password.", "danger")
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    transactions = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.created_at.desc()).limit(8).all()
    return render_template("dashboard.html", user=user, transactions=transactions)

@app.route("/deposit", methods=["POST"])
@login_required
def deposit():
    try:
        amount = amount_to_paise(request.form.get("amount"))
        user = current_user()
        user.balance_paise += amount
        db.session.add(Transaction(user_id=user.id, kind="Deposit", amount_paise=amount,
                                   description="Cash deposit (simulation)"))
        db.session.commit()
        flash("Deposit completed in the simulation.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("dashboard"))

@app.route("/withdraw", methods=["POST"])
@login_required
def withdraw():
    try:
        amount = amount_to_paise(request.form.get("amount"))
        user = current_user()
        if user.balance_paise < amount:
            raise ValueError("Insufficient demo balance.")
        user.balance_paise -= amount
        db.session.add(Transaction(user_id=user.id, kind="Withdrawal", amount_paise=amount,
                                   description="Cash withdrawal (simulation)"))
        db.session.commit()
        flash("Withdrawal completed in the simulation.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("dashboard"))

@app.route("/transfer", methods=["POST"])
@login_required
def transfer():
    try:
        amount = amount_to_paise(request.form.get("amount"))
        recipient_no = request.form.get("account_number", "").strip()
        sender = current_user()
        recipient = User.query.filter_by(account_number=recipient_no).first()
        if not recipient or recipient.id == sender.id:
            raise ValueError("Enter another valid demo account number.")
        if sender.balance_paise < amount:
            raise ValueError("Insufficient demo balance.")
        sender.balance_paise -= amount
        recipient.balance_paise += amount
        db.session.add(Transaction(user_id=sender.id, kind="Transfer sent", amount_paise=amount,
                                   description=f"Transfer to account {recipient.account_number}"))
        db.session.add(Transaction(user_id=recipient.id, kind="Transfer received", amount_paise=amount,
                                   description=f"Transfer from account {sender.account_number}"))
        db.session.commit()
        flash("Transfer completed in the simulation.", "success")
    except ValueError as exc:
        db.session.rollback()
        flash(str(exc), "danger")
    return redirect(url_for("dashboard"))

@app.route("/transactions")
@login_required
def transactions():
    user = current_user()
    items = Transaction.query.filter_by(user_id=user.id).order_by(Transaction.created_at.desc()).all()
    return render_template("transactions.html", items=items)

@app.cli.command("init-db")
def init_db():
    db.create_all()
    print("Database tables created.")

with app.app_context():
    db.create_all()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=False)
