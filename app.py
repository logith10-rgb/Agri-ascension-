import os
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-before-deployment")
database_url = os.environ.get("DATABASE_URL", "sqlite:///agri_ascension.db")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
db = SQLAlchemy(app)

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False)
    state = db.Column(db.String(80), default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Listing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    seller_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    title = db.Column(db.String(150), nullable=False)
    category = db.Column(db.String(80), nullable=False)
    description = db.Column(db.Text, default="")
    quantity = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(30), default="kg")
    price = db.Column(db.Float, nullable=False)
    state = db.Column(db.String(80), default="")
    status = db.Column(db.String(20), default="available")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    seller = db.relationship("User", backref="listings")

class Offer(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listing.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    offered_price = db.Column(db.Float, nullable=False)
    message = db.Column(db.Text, default="")
    status = db.Column(db.String(20), default="pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    listing = db.relationship("Listing")
    buyer = db.relationship("User")

class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    listing_id = db.Column(db.Integer, db.ForeignKey("listing.id"), nullable=False)
    buyer_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    seller_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=False)
    unit_price = db.Column(db.Float, nullable=False)
    status = db.Column(db.String(30), default="confirmed")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    listing = db.relationship("Listing")
    buyer = db.relationship("User", foreign_keys=[buyer_id])
    seller = db.relationship("User", foreign_keys=[seller_id])

class Message(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    sender_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    sender = db.relationship("User", foreign_keys=[sender_id])
    receiver = db.relationship("User", foreign_keys=[receiver_id])

class Scheme(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, default="")
    url = db.Column(db.String(500), default="")
    audience = db.Column(db.String(100), default="Farmers")

def current_user():
    uid = session.get("user_id")
    return db.session.get(User, uid) if uid else None

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not current_user():
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

@app.context_processor
def inject_user():
    return {"current_user": current_user()}

@app.route("/")
def index():
    q = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Listing.query.filter_by(status="available")
    if q:
        query = query.filter(Listing.title.ilike(f"%{q}%"))
    if category:
        query = query.filter_by(category=category)
    listings = query.order_by(Listing.created_at.desc()).all()
    categories = [r[0] for r in db.session.query(Listing.category).distinct().all()]
    return render_template("index.html", listings=listings, categories=categories, q=q, selected_category=category)

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "farmer")
        state = request.form.get("state", "").strip()
        if not name or not email or len(password) < 8:
            flash("Enter all details. Password must contain at least 8 characters.", "danger")
        elif role not in ["farmer", "buyer", "wholesaler", "supplier", "logistics"]:
            flash("Choose a valid account type.", "danger")
        elif User.query.filter_by(email=email).first():
            flash("This email is already registered.", "danger")
        else:
            user = User(name=name, email=email, password_hash=generate_password_hash(password), role=role, state=state)
            db.session.add(user); db.session.commit()
            session["user_id"] = user.id
            flash("Account created successfully.", "success")
            return redirect(url_for("dashboard"))
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            session.clear(); session["user_id"] = user.id
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))

@app.route("/dashboard")
@login_required
def dashboard():
    user = current_user()
    my_listings = Listing.query.filter_by(seller_id=user.id).order_by(Listing.created_at.desc()).all()
    received = Offer.query.join(Listing).filter(Listing.seller_id == user.id).order_by(Offer.created_at.desc()).all()
    sent = Offer.query.filter_by(buyer_id=user.id).order_by(Offer.created_at.desc()).all()
    orders = Order.query.filter((Order.buyer_id == user.id) | (Order.seller_id == user.id)).order_by(Order.created_at.desc()).all()
    return render_template("dashboard.html", my_listings=my_listings, received=received, sent=sent, orders=orders)

@app.route("/listing/new", methods=["GET", "POST"])
@login_required
def new_listing():
    if request.method == "POST":
        try:
            qty = float(request.form["quantity"]); price = float(request.form["price"])
            if qty <= 0 or price <= 0: raise ValueError()
            listing = Listing(seller_id=current_user().id, title=request.form["title"].strip(),
                category=request.form["category"], description=request.form.get("description","").strip(),
                quantity=qty, unit=request.form.get("unit","kg"), price=price,
                state=request.form.get("state","").strip() or current_user().state)
            db.session.add(listing); db.session.commit()
            flash("Your product is now listed.", "success")
            return redirect(url_for("dashboard"))
        except (ValueError, KeyError):
            flash("Enter a valid quantity and price.", "danger")
    return render_template("listing_form.html")

@app.route("/listing/<int:listing_id>")
def listing_detail(listing_id):
    listing = db.get_or_404(Listing, listing_id)
    return render_template("listing.html", listing=listing)

@app.route("/offer/<int:listing_id>", methods=["POST"])
@login_required
def make_offer(listing_id):
    listing = db.get_or_404(Listing, listing_id)
    if listing.seller_id == current_user().id:
        flash("You cannot make an offer on your own listing.", "danger")
    else:
        try:
            qty = float(request.form["quantity"]); price = float(request.form["offered_price"])
            if qty <= 0 or price <= 0 or qty > listing.quantity: raise ValueError()
            offer = Offer(listing_id=listing.id, buyer_id=current_user().id, quantity=qty,
                          offered_price=price, message=request.form.get("message","").strip())
            db.session.add(offer); db.session.commit()
            flash("Offer sent to the seller.", "success")
        except (ValueError, KeyError):
            flash("Check the quantity and offered price.", "danger")
    return redirect(url_for("listing_detail", listing_id=listing.id))

@app.route("/offer/<int:offer_id>/<action>", methods=["POST"])
@login_required
def handle_offer(offer_id, action):
    offer = db.get_or_404(Offer, offer_id)
    if offer.listing.seller_id != current_user().id or action not in ["accept", "reject"]:
        flash("You are not allowed to update this offer.", "danger")
        return redirect(url_for("dashboard"))
    if offer.status != "pending":
        flash("This offer has already been processed.", "warning")
    elif action == "reject":
        offer.status = "rejected"; db.session.commit()
    elif offer.quantity > offer.listing.quantity:
        flash("Not enough stock remains for this offer.", "danger")
    else:
        offer.status = "accepted"
        order = Order(listing_id=offer.listing_id, buyer_id=offer.buyer_id, seller_id=offer.listing.seller_id,
                      quantity=offer.quantity, unit_price=offer.offered_price)
        offer.listing.quantity -= offer.quantity
        if offer.listing.quantity <= 0: offer.listing.status = "sold"
        db.session.add(order); db.session.commit()
        flash("Offer accepted and order created.", "success")
    return redirect(url_for("dashboard"))

@app.route("/messages", methods=["GET", "POST"])
@login_required
def messages():
    user = current_user()
    if request.method == "POST":
        try:
            receiver = db.get_or_404(User, int(request.form["receiver_id"]))
            body = request.form["body"].strip()
            if receiver.id != user.id and body:
                db.session.add(Message(sender_id=user.id, receiver_id=receiver.id, body=body)); db.session.commit()
                flash("Message sent.", "success")
        except (ValueError, KeyError):
            flash("Select a valid recipient.", "danger")
        return redirect(url_for("messages"))
    people = User.query.filter(User.id != user.id).order_by(User.name).all()
    chats = Message.query.filter((Message.sender_id == user.id) | (Message.receiver_id == user.id)).order_by(Message.created_at.desc()).limit(100).all()
    return render_template("messages.html", people=people, chats=list(reversed(chats)))

@app.route("/schemes")
def schemes():
    return render_template("schemes.html", schemes=Scheme.query.order_by(Scheme.title).all())

@app.route("/health")
def health():
    return jsonify(status="ok", app="Agri Ascension")

@app.cli.command("init-db")
def init_db():
    db.create_all()
    if Scheme.query.count() == 0:
        db.session.add_all([
            Scheme(title="PM-KISAN", description="Income support scheme for eligible farmer families. Check current eligibility and application status on the official portal.", url="https://pmkisan.gov.in/", audience="Eligible farmers"),
            Scheme(title="Pradhan Mantri Fasal Bima Yojana", description="Crop insurance information, enrolment windows and claim guidance.", url="https://pmfby.gov.in/", audience="Farmers"),
            Scheme(title="e-NAM", description="National Agriculture Market platform connecting agricultural markets.", url="https://enam.gov.in/", audience="Farmers and traders")
        ])
        db.session.commit()

with app.app_context():
    db.create_all()
    if Scheme.query.count() == 0:
        db.session.add_all([
            Scheme(title="PM-KISAN", description="Income support scheme for eligible farmer families. Check current eligibility and application status on the official portal.", url="https://pmkisan.gov.in/", audience="Eligible farmers"),
            Scheme(title="Pradhan Mantri Fasal Bima Yojana", description="Crop insurance information, enrolment windows and claim guidance.", url="https://pmfby.gov.in/", audience="Farmers"),
            Scheme(title="e-NAM", description="National Agriculture Market platform connecting agricultural markets.", url="https://enam.gov.in/", audience="Farmers and traders")
        ])
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
