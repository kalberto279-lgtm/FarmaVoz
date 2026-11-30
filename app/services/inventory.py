"""Inventario de medicamentos: catálogo, lotes con fecha de vencimiento, proveedores y alertas."""
import sqlite3
from datetime import date, timedelta

import pandas as pd

from app import config
from app.exceptions import NotFoundError, ValidationError
from app.validators import optional_email, optional_phone, require_int, require_number, require_text

PRODUCT_SQL = (
    "SELECT p.id, p.code, p.name, p.active_ingredient, p.presentation, p.category, p.indication, p.price, p.cost, "
    "p.requires_prescription, p.min_stock, ps.stock, ps.next_expiry, s.name AS supplier, p.location "
    "FROM products p JOIN product_stock ps ON ps.id = p.id LEFT JOIN suppliers s ON s.id = p.supplier_id "
    "WHERE p.active = 1"
)


# ── Proveedores ──────────────────────────────────────────────────────────
def add_supplier(conn, name, phone=None, email=None) -> int:
    data = (require_text(name, "Proveedor"), optional_phone(phone), optional_email(email))
    try:
        with conn:
            return conn.execute("INSERT INTO suppliers (name, phone, email) VALUES (?,?,?)", data).lastrowid
    except sqlite3.IntegrityError:
        raise ValidationError(f"Ya existe el proveedor «{data[0]}».") from None


def list_suppliers(conn) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT s.id, s.name, s.phone, s.email, COUNT(p.id) AS products FROM suppliers s "
        "LEFT JOIN products p ON p.supplier_id = s.id AND p.active = 1 WHERE s.active = 1 GROUP BY s.id ORDER BY s.name",
        conn)


# ── Medicamentos ─────────────────────────────────────────────────────────
def add_product(conn, code, name, active_ingredient, presentation, category, price, cost,
                requires_prescription=False, min_stock=10, supplier_id=None, indication="") -> int:
    data = (
        require_text(code, "Código", 20).upper(), require_text(name, "Nombre comercial"),
        require_text(active_ingredient, "Principio activo"), require_text(presentation, "Presentación"),
        require_text(category, "Categoría", 50), (indication or "").strip()[:200],
        require_number(price, "Precio", 0, exclusive=True), require_number(cost, "Costo", 0),
        1 if requires_prescription else 0, require_int(min_stock, "Stock mínimo"), supplier_id,
    )
    if data[7] > data[6]:
        raise ValidationError("El costo no puede ser mayor que el precio de venta.")
    try:
        with conn:
            return conn.execute(
                "INSERT INTO products (code, name, active_ingredient, presentation, category, indication, price, cost, "
                "requires_prescription, min_stock, supplier_id) VALUES (?,?,?,?,?,?,?,?,?,?,?)", data).lastrowid
    except sqlite3.IntegrityError:
        raise ValidationError(f"Ya existe un medicamento con el código «{data[0]}».") from None


def get_product(conn, product_id: int) -> sqlite3.Row:
    row = conn.execute(PRODUCT_SQL + " AND p.id = ?", (product_id,)).fetchone()
    if row is None:
        raise NotFoundError(f"El medicamento #{product_id} no existe.")
    return row


def list_products(conn) -> pd.DataFrame:
    return pd.read_sql_query(PRODUCT_SQL + " ORDER BY p.category, p.name", conn)


def update_price(conn, product_id: int, price, cost) -> None:
    get_product(conn, product_id)
    price, cost = require_number(price, "Precio", 0, exclusive=True), require_number(cost, "Costo", 0)
    if cost > price:
        raise ValidationError("El costo no puede ser mayor que el precio de venta.")
    with conn:
        conn.execute("UPDATE products SET price = ?, cost = ? WHERE id = ?", (price, cost, product_id))


# ── Lotes ────────────────────────────────────────────────────────────────
def receive_batch(conn, product_id: int, lot, expiry_date, quantity) -> int:
    """Registra la entrada de un lote (compra al proveedor). Rechaza lotes ya vencidos."""
    get_product(conn, product_id)
    lot = require_text(lot, "Lote", 30).upper()
    qty = require_int(quantity, "Cantidad", minimum=1)
    expiry = pd.Timestamp(expiry_date).date()
    if expiry <= date.today():
        raise ValidationError("No se puede ingresar un lote vencido o que vence hoy.")
    try:
        with conn:
            return conn.execute("INSERT INTO batches (product_id, lot, expiry_date, quantity) VALUES (?,?,?,?)",
                                (product_id, lot, expiry.isoformat(), qty)).lastrowid
    except sqlite3.IntegrityError:
        raise ValidationError(f"El lote «{lot}» ya está registrado para este medicamento.") from None


def batches(conn, product_id: int | None = None) -> pd.DataFrame:
    sql = ("SELECT b.id, p.code, p.name, b.lot, b.expiry_date, b.quantity, "
           "CAST(julianday(b.expiry_date) - julianday(date('now','localtime')) AS INTEGER) AS days_left "
           "FROM batches b JOIN products p ON p.id = b.product_id WHERE b.quantity > 0 AND p.active = 1")
    params: tuple = ()
    if product_id is not None:
        sql, params = sql + " AND p.id = ?", (product_id,)
    return pd.read_sql_query(sql + " ORDER BY b.expiry_date", conn, params=params)


def expiring(conn, days: int = config.EXPIRY_WARNING_DAYS) -> pd.DataFrame:
    """Lotes con existencias que vencen dentro de `days` días (no incluye los ya vencidos)."""
    df = batches(conn)
    return df[(df["days_left"] >= 0) & (df["days_left"] <= days)].reset_index(drop=True)


def expired(conn) -> pd.DataFrame:
    df = batches(conn)
    return df[df["days_left"] < 0].reset_index(drop=True)


def discard_expired(conn) -> int:
    """Da de baja (cantidad 0) los lotes vencidos. Devuelve las unidades retiradas."""
    today = date.today().isoformat()
    with conn:
        units = conn.execute("SELECT COALESCE(SUM(quantity),0) FROM batches WHERE expiry_date < ? AND quantity > 0",
                             (today,)).fetchone()[0]
        conn.execute("UPDATE batches SET quantity = 0 WHERE expiry_date < ?", (today,))
    return units


def low_stock(conn) -> pd.DataFrame:
    df = list_products(conn)
    return df[df["stock"] <= df["min_stock"]].sort_values("stock").reset_index(drop=True)


def drug_info(conn, active_ingredient: str) -> dict | None:
    row = conn.execute("SELECT * FROM drug_info WHERE active_ingredient = ?", (active_ingredient,)).fetchone()
    return dict(row) if row else None


def equivalents(conn, product_id: int, limit: int = 8) -> pd.DataFrame:
    """Mismo principio activo (genéricos equivalentes) y, después, alternativas de la misma categoría."""
    p = get_product(conn, product_id)
    df = list_products(conn)
    df = df[df["id"] != product_id]
    same = df[df["active_ingredient"] == p["active_ingredient"]].sort_values("price").assign(relation="Mismo principio activo")
    alt = (df[(df["category"] == p["category"]) & (df["active_ingredient"] != p["active_ingredient"])]
           .drop_duplicates("active_ingredient").sort_values("price").assign(relation="Alternativa de la misma categoría"))
    return pd.concat([same.head(limit), alt.head(4)], ignore_index=True)[
        ["code", "name", "relation", "price", "stock", "location"]]


def default_expiry(months: int = 18) -> date:
    return date.today() + timedelta(days=30 * months)
