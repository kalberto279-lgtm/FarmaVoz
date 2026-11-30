"""Tienda para clientes: catálogo público (sin costos ni existencias exactas) y pedidos para recoger en caja.

El cliente busca por nombre, principio activo o síntoma, arma su pedido y recibe un número de turno.
El cajero ve los pedidos pendientes y los cobra con la venta normal (FEFO y control de recetas).
"""
import logging

import pandas as pd

from app.exceptions import InsufficientStockError, NotFoundError, ValidationError
from app.services import assistant, inventory, sales
from app.validators import optional_phone, require_int, require_text

log = logging.getLogger(__name__)

PUBLIC_COLUMNS = ["id", "name", "active_ingredient", "presentation", "category", "indication", "price",
                  "requires_prescription", "available", "location"]

# Accesos rápidos de «¿Cuál es tu necesidad?»: (título, ícono Material, búsqueda).
NEEDS = [
    ("Dolor y fiebre", "sick", "dolor fiebre"),
    ("Gripe y tos", "coronavirus", "gripe tos"),
    ("Alergias", "allergy", "alergia"),
    ("Estómago", "gastroenterology", "acidez diarrea nausea"),
    ("Vitaminas", "nutrition", "vitamina"),
    ("Presión", "cardiology", "presion"),
    ("Diabetes", "glucose", "diabetes"),
    ("Primeros auxilios", "medical_services", "herida"),
]


# Palabras de relleno al hablar que no deben filtrar la búsqueda.
FILLER = {"algo", "quiero", "necesito", "busco", "buscar", "cuesta", "cuestan", "precio", "tienen", "tiene", "tienes",
          "venden", "vende", "medicamento", "medicamentos", "medicina", "medicinas", "dame", "favor", "porfa",
          "muestrame", "ver", "sirva", "sirve", "bueno", "buena", "tomar"}


def public_catalog(conn) -> pd.DataFrame:
    """Catálogo que puede ver un cliente: precio y disponibilidad, nunca costo ni unidades exactas."""
    df = inventory.list_products(conn)
    return df.assign(available=df["stock"] > 0)[PUBLIC_COLUMNS]


def search(conn, text: str = "", category: str | None = None) -> pd.DataFrame:
    """Busca por nombre, principio activo, código o síntoma («algo para la tos»). Los disponibles van primero."""
    df = public_catalog(conn)
    if category:
        df = df[df["category"] == category]
    q = assistant.normalize(text or "")
    if q:
        terms = {assistant.SYMPTOMS[w] for w in q.split() if w in assistant.SYMPTOMS}
        # Palabras que sí filtran («jarabe», «loratadina»): sin síntomas, sin relleno y sin plural.
        rest = [w[:-1] if w.endswith("s") and len(w) > 4 else w for w in q.split()
                if len(w) >= 3 and w not in assistant.STOPWORDS and w not in assistant.SYMPTOMS and w not in FILLER]
        hay = (df["name"] + " " + df["active_ingredient"] + " " + df["presentation"] + " " + df["indication"] + " "
               + df["category"]).map(assistant.normalize)
        has_terms = hay.apply(lambda t: not terms or any(term in t for term in terms))
        has_words = hay.apply(lambda t: all(w in t for w in rest))
        found = df[has_terms & has_words] if (terms or rest) else df
        if found.empty and terms:  # «jarabe para la tos» sin jarabes: al menos lo que sirve para la tos
            found = df[has_terms]
        if found.empty:  # tolera nombres mal pronunciados o mal escritos
            fuzzy = assistant.match_products(conn, q, inventory.list_products(conn))
            found = df[df["id"].isin(fuzzy["id"])] if not fuzzy.empty else found
        df = found
    return df.sort_values(["available", "name"], ascending=[False, True])


def best_match(conn, text: str) -> int | None:
    """El medicamento concreto que el cliente nombró (para abrir su ficha), o None si pidió algo general."""
    q = assistant.normalize(text)
    found = assistant.match_products(conn, q)
    return int(found.iloc[0]["id"]) if not found.empty and found.iloc[0]["score"] >= 0.8 else None


# ── Pedidos para recoger en caja ──────────────────────────────────────────
def create_order(conn, items, customer_name, phone=None) -> str:
    """Aparta un pedido y devuelve su número de turno (ej. PL-0007). `items` es {product_id: cantidad}."""
    name = require_text(customer_name, "Nombre", 80)
    phone = optional_phone(phone)
    lines = {int(pid): require_int(qty, "Cantidad", minimum=1) for pid, qty in dict(items).items()}
    if not lines:
        raise ValidationError("Tu pedido está vacío: agrega al menos un medicamento.")
    for pid, qty in lines.items():
        p = inventory.get_product(conn, pid)
        if p["stock"] < qty:
            raise InsufficientStockError(f"Solo quedan {int(p['stock'])} unidades de «{p['name']}».")
    with conn:
        oid = conn.execute("INSERT INTO orders (code, customer_name, phone) VALUES ('', ?, ?)", (name, phone)).lastrowid
        code = f"PL-{oid:04d}"
        conn.execute("UPDATE orders SET code = ? WHERE id = ?", (code, oid))
        conn.executemany("INSERT INTO order_items (order_id, product_id, quantity) VALUES (?,?,?)",
                         [(oid, pid, qty) for pid, qty in lines.items()])
    log.info("Pedido %s apartado por %s (%d productos)", code, name, len(lines))
    return code


def list_orders(conn, status: str | None = "pendiente", limit: int = 50) -> pd.DataFrame:
    sql = ("SELECT o.id, o.code, o.customer_name, o.phone, o.created_at, o.status, o.sale_id, "
           "GROUP_CONCAT(oi.quantity || ' × ' || p.name, ' · ') AS items, "
           "ROUND(SUM(oi.quantity * p.price), 2) AS total, MAX(p.requires_prescription) AS needs_rx "
           "FROM orders o JOIN order_items oi ON oi.order_id = o.id JOIN products p ON p.id = oi.product_id ")
    params: tuple = ()
    if status:
        sql += "WHERE o.status = ? "
        params = (status,)
    sql += "GROUP BY o.id ORDER BY o.id DESC LIMIT ?"
    return pd.read_sql_query(sql, conn, params=(*params, int(limit)))


def _pending(conn, order_id: int):
    row = conn.execute("SELECT * FROM orders WHERE id = ?", (int(order_id),)).fetchone()
    if row is None:
        raise NotFoundError(f"El pedido #{order_id} no existe.")
    if row["status"] != "pendiente":
        raise ValidationError(f"El pedido {row['code']} ya está {row['status']}.")
    return row


def complete_order(conn, order_id: int, user_id: int | None = None, prescription: str | None = None) -> int:
    """Cobra el pedido: registra la venta (FEFO + receta) y lo marca como entregado. Devuelve el id de la venta."""
    order = _pending(conn, order_id)
    items = [(r["product_id"], r["quantity"]) for r in
             conn.execute("SELECT product_id, quantity FROM order_items WHERE order_id = ?", (order["id"],))]
    sale_id = sales.register_sale(conn, items, user_id=user_id, prescription=prescription)
    with conn:
        conn.execute("UPDATE orders SET status = 'entregado', sale_id = ? WHERE id = ?", (sale_id, order["id"]))
    return sale_id


def cancel_order(conn, order_id: int) -> None:
    order = _pending(conn, order_id)
    with conn:
        conn.execute("UPDATE orders SET status = 'cancelado' WHERE id = ?", (order["id"],))
