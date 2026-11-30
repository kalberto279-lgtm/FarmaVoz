"""Tienda para clientes: catálogo público (sin costos ni existencias exactas) y pedidos para recoger en caja.

El cliente busca por nombre, principio activo o síntoma, arma su pedido y recibe un número de turno.
El cajero ve los pedidos pendientes y los cobra con la venta normal (FEFO y control de recetas).
"""
import logging
import re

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


def _aisles(locations) -> str:
    nums = sorted({loc.split()[1] for loc in locations if loc.startswith("Pasillo")}, key=int)
    if not nums:
        return ""
    if len(nums) == 1:
        return f"en el pasillo {nums[0]}"
    return f"en los pasillos {', '.join(nums[:-1])} y {nums[-1]}"


def _short(name: str) -> str:
    return name.split(" · ")[0]   # sin el laboratorio, para que se entienda al oírlo


def describe(df: pd.DataFrame, text: str) -> str:
    """Respuesta hablada del asistente para una búsqueda: informa sin elegir por el cliente."""
    q = (text or "").strip()
    if df.empty:
        return f"No encontré «{q}». Prueba con otro nombre o dime qué sientes, por ejemplo «algo para la tos»."
    avail = df[df["available"]]
    rx = int(df["requires_prescription"].sum())
    rx_txt = (" Requiere receta." if rx else "") if len(df) == 1 else \
        (" Todas requieren receta." if rx == len(df) else f" {rx} de ellas requieren receta." if rx > 1 else " Una requiere receta." if rx == 1 else "")
    if len(df) == 1:
        r = df.iloc[0]
        where = r["location"] or "en caja"
        state = f"disponible en {where}" if r["available"] else "agotado por ahora"
        return f"Tengo {_short(r['name'])} a ${r['price']:.2f}, {state}.{rx_txt}"
    if avail.empty:
        return f"Encontré {len(df)} opciones para «{q}», pero ahora están agotadas. Pregunta en caja por alternativas."
    cheap = avail.loc[avail["price"].idxmin()]
    aisles = _aisles(avail["location"])
    count = "todas disponibles" if len(avail) == len(df) else f"{len(avail)} disponibles"
    lo, hi = avail["price"].min(), avail["price"].max()
    prices = f" Los precios van de ${lo:.2f} a ${hi:.2f}." if hi > lo else ""
    return (f"Encontré {len(df)} opciones para «{q}», {count}{' ' + aisles if aisles else ''}.{prices} "
            f"La más económica es {_short(cheap['name'])} a ${cheap['price']:.2f}.{rx_txt}")


# ── Agregar al pedido por voz («agrega dos loratadina») ──────────────────
ADD_VERBS = re.compile(r"\b(agrega\w*|agregue\w*|anad\w*|anada\w*|pon|ponme|ponga\w*|mete\w*|echa\w*|me llevo|"
                       r"quiero comprar|voy a llevar|compra(me)?)\b")
ADD_NOISE = re.compile(r"\b(al|a|en|mi|el|la|los|las|de|del|un|por favor|porfa|carrito|pedido|canasta|carro|"
                       r"unidades|unidad|cajas|caja|frascos|frasco|tambien|y)\b")
NUMBERS = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
           "ocho": 8, "nueve": 9, "diez": 10, "veinte": 20, "cien": 100, "doscientos": 200, "trescientos": 300,
           "cuatrocientos": 400, "quinientos": 500, "seiscientos": 600, "ochocientos": 800}


def parse_add(text: str) -> tuple[int, str] | None:
    """(cantidad, medicamento) si la frase pide agregar algo al pedido; None si es una búsqueda normal."""
    q = assistant.normalize(text)
    if not ADD_VERBS.search(q):
        return None
    words = ADD_NOISE.sub(" ", ADD_VERBS.sub(" ", q)).split()
    qty = 1
    unit_next = len(words) > 1 and words[1] in UNITS   # «10 miligramos» es concentración, no cantidad
    if words and not unit_next and 0 < (NUMBERS.get(words[0]) or (int(words[0]) if words[0].isdigit() else 0)) <= 20:
        if len(words) > 1:                # «la de 5» sola es la concentración que eligió, no 5 unidades
            qty = NUMBERS.get(words[0]) or int(words[0])
            words = words[1:]
    return qty, " ".join(_spoken(words))


UNITS = {"mg": "mg", "ml": "ml", "miligramos": "mg", "miligramo": "mg", "mililitros": "ml", "mililitro": "ml", "gramos": "g", "gramo": "g",
         "tabletas": "tabletas", "pastillas": "tabletas", "pastilla": "tabletas", "capsula": "capsulas"}
PICK_NOISE = {"que", "quiero", "dame", "esa", "ese", "esta", "este", "mejor", "opcion", "si", "favor", "con", "para",
              "algo", "es", "lo", "le", "me", "una", "uno", "un"}


def _spoken(words) -> list[str]:
    """Palabras dichas a como aparecen en el catálogo: «diez miligramos» → «10 mg», sin relleno."""
    out = []
    for w in words:
        w = UNITS.get(w, w)
        w = str(NUMBERS[w]) if w in NUMBERS and w not in ("un", "una", "uno") else w
        if w not in PICK_NOISE and w not in FILLER:
            out.append(w)
    return out


def _fits(name: str, tokens) -> bool:
    words = name.split()
    strength = next((w for w in words if w.isdigit()), None)
    for t in tokens:
        if t.isdigit():                   # un número dicho es la concentración (10 mg), no el «x 10» de la caja
            if t != strength:
                return False
            continue
        stem = t[:-1] if t.endswith("s") and len(t) > 4 else t
        if not any(w == t or w == stem or (len(stem) >= 4 and w.startswith(stem)) for w in words):
            return False
    return True


def resolve_add(conn, query: str, context: str = "") -> tuple[str, int | None]:
    """Decide qué agregar: ('added', id) si quedó claro cuál medicamento es, ('pick', None) si hay varias
    opciones (o ninguna) y conviene mostrarle imágenes para que elija. `context` es lo que pidió antes
    («loratadina»), para entender respuestas como «la de 10 miligramos»."""
    tokens = assistant.normalize(query).split()
    if not tokens:
        return "pick", None
    avail = public_catalog(conn)
    avail = avail[avail["available"]]
    names = avail["name"].map(lambda n: assistant.normalize(_short(n)))
    for extra in ([assistant.normalize(context)] if context else []) + [""]:
        want = tokens + extra.split()
        hits = avail[names.map(lambda n: _fits(n, want))]
        if hits.empty:
            continue
        hit_names = names[hits.index]
        strengths = {next((w for w in n.split() if w.isdigit()), "") for n in hit_names}
        if len(strengths) > 1:            # no dijo la concentración y hay varias (5 mg, 10 mg…): que elija
            return "pick", None
        size = hit_names.str.split().str.len()
        best = hit_names[size == size.min()]
        if best.nunique() == 1:           # el más simple que coincide (aunque lo vendan varios laboratorios)
            pool = hits.loc[best.index]
            return "added", int(pool.loc[pool["price"].idxmin(), "id"])
        return "pick", None
    return "pick", None


def options(df: pd.DataFrame) -> pd.DataFrame:
    """Una tarjeta por medicamento (la más económica de cada uno), para elegir qué agregar."""
    df = df.assign(_s=df["name"].map(_short)).sort_values(["available", "price"], ascending=[False, True])
    return df.drop_duplicates("_s").drop(columns="_s").sort_values(["available", "name"], ascending=[False, True])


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
