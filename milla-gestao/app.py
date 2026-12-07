import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, g
from flask_wtf.csrf import CSRFProtect
from database import get_db, init_db, register_db_hooks
from services import authenticate, all_products, product_by_id, save_product, make_sale, sales_list, sale_detail

def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-only-change-this-before-deploy"),
        DATABASE=os.environ.get("DATABASE_PATH", os.path.join(app.instance_path, "milla.sqlite3")),
        SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.environ.get("COOKIE_SECURE", "0") == "1",
        PERMANENT_SESSION_LIFETIME=1800, MAX_CONTENT_LENGTH=2*1024*1024
    )
    if test_config: app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    CSRFProtect(app)
    register_db_hooks(app)
    with app.app_context(): init_db()

    @app.before_request
    def load_user():
        g.user = None
        uid = session.get("user_id")
        if uid:
            g.user = get_db().execute("SELECT id,username FROM users WHERE id=?", (uid,)).fetchone()
            if g.user is None: session.clear()

    def required(fn):
        @wraps(fn)
        def wrapped(*args, **kwargs):
            if g.user is None:
                flash("Entre no sistema para continuar.", "warning")
                return redirect(url_for("login"))
            return fn(*args, **kwargs)
        return wrapped

    @app.context_processor
    def user_context(): return {"current_user": g.get("user")}

    @app.route("/")
    def index():
        if not g.user: return redirect(url_for("login"))
        db = get_db()
        totals = {
          "products": db.execute("SELECT COUNT(*) FROM products WHERE active=1").fetchone()[0],
          "stock": db.execute("SELECT COALESCE(SUM(stock),0) FROM products WHERE active=1").fetchone()[0],
          "sales": db.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
        }
        low = db.execute("SELECT * FROM products WHERE active=1 AND stock<=min_stock ORDER BY name LIMIT 10").fetchall()
        return render_template("index.html", totals=totals, low_stock=low)

    @app.route("/login", methods=("GET","POST"))
    def login():
        if g.user: return redirect(url_for("index"))
        if request.method == "POST":
            user = authenticate(request.form.get("username"), request.form.get("password"))
            if user:
                session.clear()
                session["user_id"] = user["id"]
                session.permanent = True
                return redirect(url_for("index"))
            flash("Usuário ou senha inválidos.", "danger")
        return render_template("login.html")

    @app.post("/logout")
    @required
    def logout():
        session.clear()
        flash("Você saiu do sistema.", "success")
        return redirect(url_for("login"))

    @app.get("/produtos")
    @required
    def products(): return render_template("products.html", products=all_products())

    @app.route("/produtos/novo", methods=("GET","POST"))
    @required
    def new_product():
        if request.method == "POST":
            try:
                save_product(request.form)
                flash("Produto cadastrado com sucesso.", "success")
                return redirect(url_for("products"))
            except ValueError as e: flash(str(e), "danger")
        return render_template("product_form.html", product=None)

    @app.route("/produtos/<int:pid>/editar", methods=("GET","POST"))
    @required
    def edit_product(pid):
        p = product_by_id(pid)
        if not p:
            flash("Produto não encontrado.", "danger")
            return redirect(url_for("products"))
        if request.method == "POST":
            try:
                save_product(request.form, pid)
                flash("Produto atualizado com sucesso.", "success")
                return redirect(url_for("products"))
            except ValueError as e: flash(str(e), "danger")
        return render_template("product_form.html", product=p)

    @app.route("/vendas/nova", methods=("GET","POST"))
    @required
    def new_sale():
        products = all_products()
        if request.method == "POST":
            try:
                pids, quantities = request.form.getlist("product_id"), request.form.getlist("quantity")
                lines = [(pid, qty) for pid,qty in zip(pids,quantities) if pid and qty]
                sid = make_sale(lines)
                flash("Venda registrada e estoque atualizado.", "success")
                return redirect(url_for("sale", sid=sid))
            except (ValueError, TypeError) as e: flash(str(e), "danger")
        return render_template("sale_form.html", products=products)

    @app.get("/vendas")
    @required
    def sales(): return render_template("sales.html", sales=sales_list())

    @app.get("/vendas/<int:sid>")
    @required
    def sale(sid):
        detail = sale_detail(sid)
        if not detail:
            flash("Venda não encontrada.", "danger")
            return redirect(url_for("sales"))
        return render_template("sale_detail.html", detail=detail)

    @app.errorhandler(413)
    def too_large(_): return "Solicitação muito grande.", 413
    return app

app = create_app()
if __name__ == "__main__":
    # Servidor de desenvolvimento; não usar debug=True em produção.
    app.run(host="127.0.0.1", port=5000, debug=True)
