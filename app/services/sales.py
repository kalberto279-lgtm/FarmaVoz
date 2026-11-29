"""Registro de ventas: transacción atómica, despacho FEFO por lote y control de recetas."""
import logging
from collections import Counter
from datetime import date, datetime

import pandas as pd

from app.exceptions import InsufficientStockError, PrescriptionRequiredError, ValidationError
from app.services.customers import get_customer
from app.services.inventory import get_product
from app.validators import require_int

log = logging.getLogger(__name__)


def register_sale(conn, items, customer_id=None, user_id=None, prescription=None, sold_at: datetime | None = None) -> int:
    """Registra una venta. `items` es una lista de (product_id, cantidad).

    - Despacha primero el lote que vence antes (FEFO) y nunca un lote vencido.
    - Si algún medicamento exige receta, `prescription` (número de receta) es obligatorio.
    - Todo ocurre en una sola transacción: si algo falla, no se guarda nada.
    """
    if not items:
        raise ValidationError("La venta debe tener al menos un medicamento.")
    if customer_id is not None:
        get_customer(conn, customer_id)
    needed = Counter()
    for product_id, qty in items:
        needed[int(product_id)] += require_int(qty, "Cantidad", minimum=1)
    prescription = (prescription or "").strip() or None
    today = date.today().isoformat()
    stamp = (sold_at or datetime.now()).strftime("%Y-%m-%d %H:%M:%S")

    with conn:  # commit si todo sale bien, rollback ante cualquier excepción
        lines, total = [], 0.0
        for product_id, qty in needed.items():
            product = get_product(conn, product_id)
            if product["requires_prescription"] and not prescription:
                raise PrescriptionRequiredError(f"«{product['name']}» requiere receta médica: ingresa el número de receta.")
            if product["stock"] < qty:
                raise InsufficientStockError(
                    f"Stock insuficiente de «{product['name']}»: hay {product['stock']} vigentes, se pidieron {qty}.")
            remaining = qty
            for batch in conn.execute("SELECT id, quantity FROM batches WHERE product_id = ? AND quantity > 0 "
                                      "AND expiry_date >= ? ORDER BY expiry_date, id", (product_id, today)):
                take = min(remaining, batch["quantity"])
                lines.append((product_id, batch["id"], take, product["price"], product["cost"]))
                remaining -= take
                if remaining == 0:
                    break
            total += qty * product["price"]
        sale_id = conn.execute(
            "INSERT INTO sales (sold_at, total, customer_id, user_id, prescription) VALUES (?,?,?,?,?)",
            (stamp, round(total, 2), customer_id, user_id, prescription)).lastrowid
        conn.executemany("INSERT INTO sale_items (sale_id, product_id, batch_id, quantity, unit_price, unit_cost) "
                         "VALUES (?,?,?,?,?,?)", [(sale_id, *line) for line in lines])
        conn.executemany("UPDATE batches SET quantity = quantity - ? WHERE id = ?", [(q, b) for _, b, q, *_ in lines])
    log.info("Venta #%s registrada por $%.2f (%d líneas)", sale_id, total, len(lines))
    return sale_id


def recent_sales(conn, limit: int = 15) -> pd.DataFrame:
    return pd.read_sql_query(
        "SELECT s.id, s.sold_at, COALESCE(c.name, 'Consumidor final') AS customer, "
        "(SELECT SUM(quantity) FROM sale_items WHERE sale_id = s.id) AS units, s.total, s.prescription "
        "FROM sales s LEFT JOIN customers c ON c.id = s.customer_id ORDER BY s.sold_at DESC, s.id DESC LIMIT ?",
        conn, params=(int(limit),))
