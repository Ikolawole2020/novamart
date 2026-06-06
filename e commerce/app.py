from decimal import Decimal
from functools import wraps

from flask import (
    Flask,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from werkzeug.security import check_password_hash, generate_password_hash

from config import Config
from db import db
from models import Order, OrderItem, Product, User


def create_app():
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(Config)

    db.init_app(app)

    def money(x):
        if x is None:
            return Decimal("0.00")
        return Decimal(x)

    @app.context_processor
    def inject_globals():
        cart = session.get("cart", {})
        cart_count = sum(item.get("qty", 0) for item in cart.values())
        return {
            "cart_count": cart_count,
            "site_name": "NovaMart",
        }

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login"))
            return view(*args, **kwargs)

        return wrapped

    def get_product_or_404(product_id: int):
        prod = Product.query.get(product_id)
        if not prod:
            flash("Product not found.", "warning")
            return None
        return prod

    def cart_to_lines():
        cart = session.get("cart", {})
        lines = []
        subtotal = Decimal("0.00")

        for pid, row in cart.items():
            prod = Product.query.get(int(pid))
            if not prod:
                continue
            qty = int(row.get("qty", 0))
            if qty <= 0:
                continue
            price = money(prod.price)
            subtotal += price * qty
            lines.append(
                {
                    "product": prod,
                    "qty": qty,
                    "line_total": price * qty,
                    "unit_price": price,
                }
            )

        return lines, subtotal

    def calc_totals(subtotal: Decimal):
        shipping = (
            Decimal(str(app.config["CART_SHIPPING_FLAT"])) if subtotal > 0 else Decimal("0.00")
        )
        tax_rate = Decimal(str(app.config["CART_TAX_RATE"]))
        tax = (subtotal * tax_rate).quantize(Decimal("0.01"))
        total = (subtotal + tax + shipping).quantize(Decimal("0.01"))
        return shipping, tax, total

    # ---------- Routes ----------
    @app.get("/")
    def home():
        featured = Product.query.order_by(Product.created_at.desc()).limit(8).all()
        return render_template("index.html", featured=featured)

    @app.get("/catalog")
    def catalog():
        q = (request.args.get("q") or "").strip()
        category = (request.args.get("category") or "").strip()
        min_price = request.args.get("min_price")
        max_price = request.args.get("max_price")
        page = int(request.args.get("page") or 1)

        query = Product.query
        if q:
            query = query.filter(Product.name.ilike(f"%{q}%"))
        if category:
            query = query.filter(Product.category == category)
        if min_price:
            query = query.filter(Product.price >= Decimal(min_price))
        if max_price:
            query = query.filter(Product.price <= Decimal(max_price))

        per_page = app.config["PRODUCTS_PER_PAGE"]
        pagination = query.order_by(Product.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        categories = [
            c[0]
            for c in Product.query.with_entities(Product.category)
            .distinct()
            .order_by(Product.category)
            .all()
        ]

        return render_template(
            "catalog.html",
            products=pagination.items,
            page=page,
            pages=pagination.pages,
            q=q,
            category=category,
            min_price=min_price,
            max_price=max_price,
            categories=categories,
        )

    @app.get("/product/<slug>")
    def product(slug: str):
        prod = Product.query.filter_by(slug=slug).first_or_404()
        return render_template("product.html", product=prod)

    # ----- Auth -----
    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            name = request.form.get("name", "").strip()

            if not email or not password:
                flash("Email and password are required.", "warning")
                return redirect(url_for("register"))

            if User.query.filter_by(email=email).first():
                flash("Email already registered.", "warning")
                return redirect(url_for("register"))

            user = User(
                email=email,
                password_hash=generate_password_hash(password),
                name=name or None,
            )
            db.session.add(user)
            db.session.commit()

            session["user_id"] = user.id
            flash("Account created.", "success")
            return redirect(url_for("account"))

        return render_template("auth/register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")

            user = User.query.filter_by(email=email).first()
            if not user or not check_password_hash(user.password_hash, password):
                flash("Invalid email or password.", "warning")
                return redirect(url_for("login"))

            session["user_id"] = user.id
            flash("Welcome back!", "success")
            return redirect(url_for("account"))

        return render_template("auth/login.html")

    @app.get("/logout")
    def logout():
        session.pop("user_id", None)
        flash("Logged out.", "success")
        return redirect(url_for("home"))

    @app.get("/account")
    @login_required
    def account():
        user = User.query.get(session["user_id"])
        orders = (
            Order.query.filter_by(user_id=user.id)
            .order_by(Order.created_at.desc())
            .all()
        )
        return render_template("orders.html", user=user, orders=orders)

    # ----- Cart (session) -----
    @app.post("/cart/add")
    def cart_add():
        pid = request.form.get("product_id")
        qty = int(request.form.get("qty") or 1)
        prod = get_product_or_404(int(pid)) if pid else None
        if not prod:
            return {"ok": False, "error": "not_found"}, 404

        qty = max(1, min(qty, 99))
        cart = session.get("cart", {})
        key = str(prod.id)
        cart[key] = {"qty": cart.get(key, {}).get("qty", 0) + qty}
        session["cart"] = cart
        session.modified = True

        return {"ok": True, "cart_count": sum(item.get("qty", 0) for item in cart.values())}

    @app.post("/cart/update")
    def cart_update():
        pid = request.form.get("product_id")
        qty = int(request.form.get("qty") or 0)
        cart = session.get("cart", {})
        key = str(pid)

        if key in cart:
            if qty <= 0:
                cart.pop(key, None)
            else:
                cart[key]["qty"] = max(1, min(qty, 99))

        session["cart"] = cart
        session.modified = True
        return {"ok": True, "cart_count": sum(item.get("qty", 0) for item in cart.values())}

    @app.get("/cart")
    def cart_page():
        lines, subtotal = cart_to_lines()
        shipping, tax, total = calc_totals(subtotal)
        return render_template(
            "cart.html",
            lines=lines,
            subtotal=subtotal,
            shipping=shipping,
            tax=tax,
            total=total,
        )

    # ----- Checkout / Orders -----
    @app.route("/checkout", methods=["GET", "POST"])
    def checkout():
        if request.method == "POST":
            email = request.form.get("email", "").strip().lower()

            lines, subtotal = cart_to_lines()
            if not lines:
                flash("Your cart is empty.", "warning")
                return redirect(url_for("cart_page"))

            shipping, tax, total = calc_totals(subtotal)

            user_id = session.get("user_id")
            if user_id:
                user = User.query.get(user_id)
                email = user.email

            if not email:
                flash("Email is required.", "warning")
                return redirect(url_for("checkout"))

            order = Order(
                user_id=user_id,
                email=email,
                status="processing",
                subtotal=subtotal,
                tax=tax,
                shipping=shipping,
                total=total,
            )
            db.session.add(order)
            db.session.flush()

            for line in lines:
                prod = line["product"]
                item = OrderItem(
                    order_id=order.id,
                    product_id=prod.id,
                    name_snapshot=prod.name,
                    price_snapshot=money(prod.price),
                    qty=line["qty"],
                )
                db.session.add(item)

            session.pop("cart", None)
            session.modified = True

            db.session.commit()
            flash("Order placed!", "success")
            return redirect(url_for("order_success", order_id=order.id))

        lines, subtotal = cart_to_lines()
        shipping, tax, total = calc_totals(subtotal)
        return render_template(
            "checkout.html",
            lines=lines,
            subtotal=subtotal,
            shipping=shipping,
            tax=tax,
            total=total,
        )

    @app.get("/order/<int:order_id>")
    def order_success(order_id: int):
        order = Order.query.get_or_404(order_id)
        return render_template("order_success.html", order=order)

    return app


app = create_app()

if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(debug=True)

