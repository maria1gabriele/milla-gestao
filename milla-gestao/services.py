from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from flask import g
from werkzeug.security import check_password_hash
from database import get_db

def cents(value):
    try:
        n = Decimal(str(value).strip().replace(",", "."))
        if not n.is_finite() or n < 0: raise ValueError
        return int((n*100).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        raise ValueError("Informe um preço válido, igual ou maior que zero.")

def integer(value, label, minimum=0):
    try:
        n = int(value)
        if n < minimum: raise ValueError
        return n
    except (TypeError, ValueError):
        raise ValueError(f"{label} deve ser um número inteiro igual ou maior que {minimum}.")

def name_value(value):
    value = (value or "").strip()
    if not value: raise ValueError("Informe o nome do produto.")
    if len(value)>100: raise ValueError("O nome deve ter até 100 caracteres.")
    return value

def authenticate(username, password):
    row = get_db().execute("SELECT * FROM users WHERE username=?", ((username or "").strip(),)).fetchone()
    return row if row and check_password_hash(row["password_hash"], password or "") else None

def all_products():
    return get_db().execute("SELECT * FROM products WHERE active=1 ORDER BY name").fetchall()

def product_by_id(pid):
    return get_db().execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()

def save_product(data, pid=None):
    name = name_value(data.get("name"))
    price = cents(data.get("price"))
    stock = integer(data.get("stock"), "Estoque")
    minimum = integer(data.get("min_stock", "0"), "Estoque mínimo")
    desc = (data.get("description") or "").strip()[:500]
    db = get_db()
    try:
        if pid:
            cur = db.execute("""UPDATE products SET name=?,description=?,price_cents=?,stock=?,min_stock=?
                                WHERE id=? AND active=1""", (name,desc,price,stock,minimum,pid))
            if cur.rowcount == 0: raise ValueError("Produto não encontrado.")
        else:
            db.execute("""INSERT INTO products(name,description,price_cents,stock,min_stock)
                          VALUES(?,?,?,?,?)""", (name,desc,price,stock,minimum))
        db.commit()
    except Exception as exc:
        db.rollback()
        if "UNIQUE" in str(exc): raise ValueError("Já existe um produto com esse nome.")
        raise

def make_sale(lines):
    if not lines: raise ValueError("Adicione pelo menos um produto à venda.")
    grouped = {}
    for pid, qty in lines:
        pid, qty = int(pid), integer(qty, "Quantidade", 1)
        grouped[pid] = grouped.get(pid, 0) + qty
    db = get_db()
    try:
        items, total = [], 0
        for pid, qty in grouped.items():
            p = db.execute("SELECT * FROM products WHERE id=? AND active=1", (pid,)).fetchone()
            if p is None: raise ValueError("Produto selecionado não está disponível.")
            if p["stock"] < qty:
                raise ValueError(f"Estoque insuficiente para {p['name']}. Disponível: {p['stock']}.")
            sub = p["price_cents"] * qty
            total += sub
            items.append((p, qty, sub))
        cur = db.execute("INSERT INTO sales(total_cents,user_id) VALUES(?,?)",
                         (total, g.user["id"]))
        sale_id = cur.lastrowid
        for p, qty, sub in items:
            db.execute("""INSERT INTO sale_items
              (sale_id,product_id,product_name,quantity,unit_price_cents,subtotal_cents)
              VALUES(?,?,?,?,?,?)""",
              (sale_id,p["id"],p["name"],qty,p["price_cents"],sub))
            db.execute("UPDATE products SET stock=stock-? WHERE id=?", (qty,p["id"]))
        db.commit()
        return sale_id
    except Exception:
        db.rollback()
        raise

def sales_list():
    return get_db().execute("SELECT * FROM sales ORDER BY id DESC LIMIT 100").fetchall()

def sale_detail(sid):
    db = get_db()
    sale = db.execute("SELECT * FROM sales WHERE id=?", (sid,)).fetchone()
    if not sale: return None
    items = db.execute("SELECT * FROM sale_items WHERE sale_id=?", (sid,)).fetchall()
    return {"sale": sale, "items": items}
