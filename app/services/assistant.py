"""Asistente de Penguin Logistics: entiende una petición en español (dicha o escrita) y la responde con datos reales.

Funciona sin internet ni servicios de pago: normaliza el texto, detecta la intención con reglas
y vocabulario de farmacia, reconoce medicamentos aunque estén mal escritos (coincidencia difusa)
y consulta la base SQLite. Cada consulta queda registrada en la tabla `voice_queries`.
"""
import difflib
import re
import unicodedata
from dataclasses import dataclass, field
from datetime import date, timedelta

import pandas as pd

from app import config
from app.services import analytics, customers, inventory

DISCLAIMER = "Recuerda: consulta al farmacéutico o a tu médico antes de tomar cualquier medicamento."

# Síntoma o palabra coloquial → término que aparece en la indicación del medicamento.
SYMPTOMS = {
    "dolor": "dolor", "duele": "dolor", "cabeza": "dolor", "muela": "dolor", "migrana": "dolor",
    "fiebre": "fiebre", "calentura": "fiebre", "temperatura": "fiebre",
    "gripe": "gripe", "resfriado": "gripe", "catarro": "gripe", "congestion": "gripe", "mocos": "gripe",
    "tos": "tos", "garganta": "garganta",
    "alergia": "alergia", "alergico": "alergia", "estornudo": "alergia", "picazon": "alergia", "ronchas": "alergia",
    "infeccion": "infeccion", "bacteria": "infeccion",
    "presion": "presion", "hipertension": "presion",
    "diabetes": "diabetes", "azucar": "diabetes", "glucosa": "diabetes",
    "acidez": "acidez", "gastritis": "acidez", "estomago": "acidez", "agruras": "acidez", "reflujo": "acidez",
    "diarrea": "diarrea", "deshidratacion": "deshidratacion", "vomito": "nausea", "nausea": "nausea", "mareo": "nausea",
    "colesterol": "colesterol", "asma": "asma", "hongos": "hongos", "herida": "herida", "cortada": "herida",
    "vitamina": "vitamina", "defensas": "vitamina", "cansancio": "vitamina", "inflamacion": "inflamacion",
}
PERIODS = {"hoy": 1, "ayer": 1, "semana": 7, "mes": 30, "trimestre": 90, "ano": 365}
NUMBERS = {"un": 1, "una": 1, "dos": 2, "tres": 3, "cuatro": 4, "seis": 6, "doce": 12}
STOPWORDS = set("el la los las de del un una unos unas para por que cual cuales cuanto cuanta cuantos cuantas hay "
                "me mi tienes tiene tenemos dame dime muestrame busca buscar quiero necesito queda quedan es son "
                "en y o a al con sin sobre favor porfa porfavor ver cuando como esta estan precio stock este estos estas "
                "algo todo todos mostrar muestra lista listado medicamento medicamentos medicina medicinas producto "
                "productos farmacia vencen vence vencer cuesta cuestan unidades tengo hola buenas dias tardes".split())


@dataclass
class Answer:
    intent: str
    title: str
    text: str                       # respuesta corta, apta para leerse en voz alta
    table: pd.DataFrame | None = None
    tips: list[str] = field(default_factory=list)
    product_id: int | None = None   # si la respuesta es sobre un medicamento, la interfaz muestra su ficha y ubicación

    @property
    def count(self) -> int:
        return 0 if self.table is None else len(self.table)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").lower())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9ñ ]+", " ", text).strip()


def _has(q: str, *stems: str) -> bool:
    return any(re.search(rf"\b{s}", q) for s in stems)


def _days(q: str, default: int) -> int:
    m = re.search(r"(\d+)\s*(dia|semana|mes)", q)
    if m:
        n, unit = int(m.group(1)), m.group(2)
        return n * {"dia": 1, "semana": 7, "mes": 30}[unit]
    m = re.search(r"\b(" + "|".join(NUMBERS) + r")\s+(semana|mes)", q)
    if m:
        return NUMBERS[m.group(1)] * {"semana": 7, "mes": 30}[m.group(2)]
    for word, d in (("semana", 7), ("mes", 30), ("trimestre", 90), ("ano", 365)):
        if _has(q, word):
            return d
    return default


def match_products(conn, q: str, products: pd.DataFrame | None = None) -> pd.DataFrame:
    """Medicamentos mencionados en la frase (por nombre, principio activo o código), tolerando errores."""
    df = inventory.list_products(conn) if products is None else products
    if df.empty:
        return df
    words = [w for w in q.split() if len(w) >= 4 and w not in STOPWORDS]
    scores = []
    for row in df.itertuples():
        name, ingr = normalize(row.name), normalize(row.active_ingredient)
        first = name.split()[0]
        score = 0.0
        if normalize(row.code) in q.split():
            score = 1.0
        elif first in q or ingr in q:
            score = 0.95
        else:
            vocab = set(name.split() + ingr.split())
            for w in words:
                best = max((difflib.SequenceMatcher(None, w, v).ratio() for v in vocab if len(v) >= 4), default=0)
                score = max(score, best if best >= 0.8 else 0)
        scores.append(score)
    out = df.assign(score=scores)
    out = out[out["score"] > 0]
    if out.empty:
        return out
    # A igual puntaje, primero la presentación más común del catálogo (menor id).
    return out[out["score"] >= out["score"].max() - 0.05].sort_values(["score", "id"], ascending=[False, True])


def _product_table(df: pd.DataFrame) -> pd.DataFrame:
    return df[["code", "name", "presentation", "price", "stock", "next_expiry", "requires_prescription"]].assign(
        requires_prescription=df["requires_prescription"].map({1: "Sí", 0: "No"})).reset_index(drop=True)


def _money(v: float) -> str:
    return f"{config.CURRENCY}{v:,.2f}"


def _product_answer(conn, q: str, found: pd.DataFrame) -> Answer:
    answer = _product_answer_body(conn, q, found)
    answer.product_id = int(found.iloc[0]["id"])
    return answer


def _product_answer_body(conn, q: str, found: pd.DataFrame) -> Answer:
    p = found.iloc[0]
    names = ", ".join(found["name"].head(3))
    info = inventory.drug_info(conn, p["active_ingredient"]) or {}
    where = f"Está en {p['location']}." if p["location"] else ""
    if _has(q, "donde", "ubicacion", "ubicado", "pasillo", "estante", "encuentro", "encuentra", "lleva"):
        return Answer("product_location", f"Dónde está {p['name']}",
                      f"{p['name']} está en {p['location']}. Cuesta {_money(p['price'])} y hay {int(p['stock'])} unidades.",
                      _product_table(found))
    if _has(q, "como tom", "como se tom", "como lo tom", "dosis", "cada cuanto", "cuantas veces", "como usar", "como se usa"):
        return Answer("product_dosage", f"Cómo tomar {p['active_ingredient']}",
                      f"{info.get('how_to_take', 'Según indicación médica.')} {where}", tips=[DISCLAIMER])
    if _has(q, "efecto", "reaccion", "contraindic", "hace dano", "peligro", "riesgo"):
        return Answer("product_effects", f"Efectos de {p['active_ingredient']}",
                      f"Efectos posibles: {info.get('side_effects', 'sin datos')} Recomendación: "
                      f"{info.get('recommendations', '')}", tips=[DISCLAIMER])
    if _has(q, "recomiend", "doctor", "medico", "es bueno", "sirve", "para que"):
        rx = "Requiere receta médica." if p["requires_prescription"] else "Es de venta libre."
        return Answer("product_recommendation", f"{p['active_ingredient']}: uso y recomendación",
                      f"Sirve para: {p['indication']}. {info.get('medical_use', '')} {rx} {where}",
                      tips=[f"Recomendaciones: {info.get('recommendations', '—')}", DISCLAIMER])
    if _has(q, "equivalent", "alternativ", "parecid", "igual", "similar", "generico", "otro", "reemplaz", "sustitu"):
        eq = inventory.equivalents(conn, int(p["id"]))
        same = eq[eq["relation"] == "Mismo principio activo"]
        cheapest = f" El más económico con el mismo principio activo es {same.iloc[0]['name']} a {_money(same.iloc[0]['price'])}." if len(same) else ""
        return Answer("product_equivalents", f"Equivalentes de {p['name']}",
                      f"Encontré {len(eq)} opciones equivalentes o alternativas.{cheapest}", eq, [DISCLAIMER])
    if _has(q, "vence", "vencimiento", "caduc", "lote", "expira"):
        lots = pd.concat([inventory.batches(conn, int(r.id)) for r in found.itertuples()], ignore_index=True)
        if lots.empty:
            return Answer("product_batches", f"Lotes de {names}", f"No hay lotes con existencias de {names}.")
        first = lots.iloc[0]
        return Answer("product_batches", f"Lotes de {names}",
                      f"El lote {first['lot']} de {first['name']} vence el {first['expiry_date']} "
                      f"({first['days_left']} días). Tiene {len(lots)} lote(s) con existencias.", lots)
    if _has(q, "precio", "cuesta", "vale", "cobra", "sale") and not _has(q, "cuantos", "cuantas", "unidades"):
        text = "; ".join(f"{r.name} cuesta {_money(r.price)}" for r in found.head(3).itertuples())
        return Answer("product_price", f"Precio de {names}", text + ".", _product_table(found))
    stock_txt = "; ".join(f"{r.name}: {int(r.stock)} unidades" + (" (bajo el mínimo)" if r.stock <= r.min_stock else "")
                          for r in found.head(3).itertuples())
    rx = " Requiere receta médica." if p["requires_prescription"] else ""
    return Answer("product_info", f"{p['name']}",
                  f"{stock_txt}. Precio {_money(p['price'])}. Sirve para: {p['indication'] or 'sin indicación registrada'}.{rx} {where}",
                  _product_table(found), [f"Principio activo: {p['active_ingredient']}", f"Proveedor: {p['supplier'] or '—'}"])


def ask(conn, text: str, user_id: int | None = None) -> Answer:
    """Punto de entrada: interpreta `text` y devuelve una respuesta con datos."""
    answer = _answer(conn, text)
    if text and text.strip():
        with conn:
            conn.execute("INSERT INTO voice_queries (query, intent, results, user_id) VALUES (?,?,?,?)",
                         (text.strip()[:300], answer.intent, answer.count, user_id))
    return answer


def _answer(conn, text: str) -> Answer:
    q = normalize(text)
    if not q:
        return Answer("empty", "No te escuché", "No entendí la petición. Pulsa el micrófono y habla claro, o escríbela.")
    if _has(q, "ayuda", "que puedes", "que sabes", "como funciona", "comandos"):
        return help_answer()
    if NEW_CUSTOMER.search(q):
        return _create_customer(conn, text)
    if _has(q, "que medicamentos tenemos", "que medicamentos hay", "que tenemos", "cuantos medicamentos",
            "catalogo", "todos los medicamentos", "lista de medicamentos"):
        df = inventory.list_products(conn)
        summary = (df.assign(aisle=df["location"].str.extract(r"(Pasillo \d+)")[0])
                   .groupby(["category", "aisle"], dropna=False)
                   .agg(medicamentos=("id", "count"), principios=("active_ingredient", "nunique"),
                        unidades=("stock", "sum"), desde=("price", "min"))
                   .reset_index().sort_values("aisle"))
        return Answer("catalog", "Medicamentos disponibles",
                      f"Tenemos {len(df):,} medicamentos de {df['active_ingredient'].nunique()} principios activos en "
                      f"{df['category'].nunique()} categorías. Pregúntame por cualquiera para ver su ficha y ubicación.", summary)

    today = date.today()
    products = inventory.list_products(conn)

    if _has(q, "vencid", "caducad", "expirad"):
        df = inventory.expired(conn)
        return Answer("expired", "Lotes vencidos",
                      f"Hay {len(df)} lote(s) vencidos con {int(df['quantity'].sum()) if len(df) else 0} unidades que no se pueden vender."
                      if len(df) else "No hay lotes vencidos en inventario.", df)

    if _has(q, "mas vendid", "top", "popular", "estrella", "lo que mas", "mejor vend"):
        days = _days(q, 30)
        df = analytics.top_products(conn, today - timedelta(days=days - 1), today, 10)
        lead = f"El más vendido de los últimos {days} días es {df.iloc[0]['product']}." if len(df) else "Aún no hay ventas."
        return Answer("top_products", f"Más vendidos · {days} días", lead, df)

    if _has(q, "venta", "vendi", "vendimos", "ingreso", "gane", "ganancia", "factur", "caja"):
        days = 1
        for word, d in PERIODS.items():
            if _has(q, word):
                days = d
        days = _days(q, days)
        end = today - timedelta(days=1) if _has(q, "ayer") else today
        start = end - timedelta(days=days - 1)
        k = analytics.kpis(conn, start, end)
        label = "ayer" if _has(q, "ayer") else ("hoy" if days == 1 else f"los últimos {days} días")
        table = pd.DataFrame([{"Ingresos": _money(k["revenue"]), "Utilidad": _money(k["profit"]), "Tickets": k["tickets"],
                               "Ticket promedio": _money(k["avg_ticket"]), "Con receta": k["prescriptions"]}])
        return Answer("sales", f"Ventas de {label}",
                      f"Las ventas de {label} suman {_money(k['revenue'])} en {k['tickets']} tickets, "
                      f"con utilidad de {_money(k['profit'])}.", table)

    if _has(q, "proveedor", "laboratorio", "distribuidor"):
        df = inventory.list_suppliers(conn).drop(columns="id")
        return Answer("suppliers", "Proveedores", f"Trabajas con {len(df)} proveedores.", df)

    if _has(q, "cliente", "paciente"):
        df = customers.list_customers(conn)
        words = [w for w in q.split() if len(w) >= 3 and w not in STOPWORDS | {"cliente", "clientes", "paciente", "pacientes"}]
        if words:
            mask = df["name"].map(normalize).apply(lambda n: any(w in n for w in words))
            if mask.any():
                df = df[mask]
        top = df.iloc[0]["name"] if len(df) else "—"
        return Answer("customers", "Clientes", f"Encontré {len(df)} cliente(s). El de mayor compra es {top}.",
                      df.drop(columns="id").head(15))

    found = match_products(conn, q, products)
    if not found.empty:
        return _product_answer(conn, q, found)

    if _has(q, "vence", "vencer", "vencimiento", "caduc", "expira"):
        days = _days(q, config.EXPIRY_WARNING_DAYS)
        df = inventory.expiring(conn, days)
        return Answer("expiring", f"Por vencer · {days} días",
                      f"{len(df)} lote(s) vencen en los próximos {days} días." + (
                          f" El primero es {df.iloc[0]['name']}, el {df.iloc[0]['expiry_date']}." if len(df) else ""), df)

    if _has(q, "stock bajo", "bajo", "agot", "reabastec", "pedir", "pedido", "falta", "poco", "minimo", "comprar"):
        df = inventory.low_stock(conn)
        return Answer("low_stock", "Stock bajo",
                      f"{len(df)} medicamento(s) están en o por debajo del mínimo." + (
                          f" El más urgente es {df.iloc[0]['name']} con {int(df.iloc[0]['stock'])} unidades." if len(df) else ""),
                      _product_table(df) if len(df) else df)

    if _has(q, "receta", "controlad", "prescripcion"):
        df = products[products["requires_prescription"] == 1]
        return Answer("prescription", "Medicamentos con receta", f"{len(df)} medicamentos requieren receta médica.",
                      _product_table(df))

    terms = {SYMPTOMS[w] for w in q.split() if w in SYMPTOMS}
    if terms:
        norm = products.assign(_t=(products["indication"] + " " + products["category"]).map(normalize))
        df = norm[norm["_t"].apply(lambda t: any(term in t for term in terms))]
        label = ", ".join(sorted(terms))
        if df.empty:
            return Answer("symptom", f"Para {label}", f"No tengo medicamentos registrados para {label}.", tips=[DISCLAIMER])
        df = df.sort_values("stock", ascending=False)
        return Answer("symptom", f"Para {label}",
                      f"Para {label} tienes {len(df)} opción(es); la de más existencias es {df.iloc[0]['name']}.",
                      _product_table(df), [DISCLAIMER])

    cats = {normalize(c): c for c in products["category"].unique()}
    for key, cat in cats.items():
        if key.rstrip("s") in q:
            df = products[products["category"] == cat]
            return Answer("category", cat, f"En {cat} tienes {len(df)} medicamentos.", _product_table(df))

    return Answer("not_found", "Sin resultados",
                  "No encontré nada con esa petición. Prueba con el nombre del medicamento, un síntoma, "
                  "«ventas de hoy» o «qué vence este mes».", tips=EXAMPLES[:4])


# ── Registro de clientes por voz ─────────────────────────────────────────
NEW_CUSTOMER = re.compile(r"\b(crea|crear|registra|registrar|agrega|agregar|anade|anadir|nuevo|nueva|guarda|guardar)"
                          r"\s+(un\s+|una\s+|el\s+|al\s+|a\s+la\s+)?(nuevo\s+|nueva\s+)?(cliente|paciente)\b")
_FIELD = re.compile(r"\b(telefono|numero|celular|cel|correo|email|mail|con)\b")


def parse_customer(text: str) -> dict:
    """Extrae nombre, teléfono y correo de una frase dicha («crear cliente Ana López teléfono 7777 8888 correo
    ana arroba gmail punto com»). El nombre conserva tildes y mayúsculas."""
    raw = re.sub(r"\s+", " ", (text or "").strip())
    norm = normalize(raw)
    m = NEW_CUSTOMER.search(norm)
    rest_norm = norm[m.end():] if m else norm
    # Mismo recorte sobre el texto original (con tildes): se cuentan las palabras consumidas por el disparador.
    consumed = len(norm[:m.end()].split()) if m else 0
    rest_raw = " ".join(raw.split()[consumed:])
    # Correo: acepta «ana@gmail.com» o dictado «ana arroba gmail punto com».
    email = None
    mail = re.search(r"([\w.+-]+@[\w-]+(?:\.[\w-]+)+)", rest_raw)
    if mail:
        email = mail.group(1).lower()
    else:
        spoken = re.search(r"([a-z0-9._-]+(?: [a-z0-9._-]+)*?) arroba ([a-z0-9-]+(?: punto [a-z0-9-]+)+)", rest_norm)
        if spoken:
            email = (spoken.group(1).split()[-1] + "@" + spoken.group(2).replace(" punto ", ".")).lower()
    # Teléfono: todos los dígitos dichos (de 8 a 15), formateado 7777-8888 si tiene 8.
    digits = "".join(re.findall(r"\d", re.sub(r"[\w.+-]+@[\w.-]+", "", rest_raw)))
    phone = (f"{digits[:4]}-{digits[4:]}" if len(digits) == 8 else digits) if digits else None
    # Nombre: palabras hasta la primera palabra clave de campo o el primer número.
    name_words = []
    for raw_w in rest_raw.split():
        w = normalize(raw_w)
        if _FIELD.fullmatch(w) or any(ch.isdigit() for ch in w) or "@" in raw_w or w == "y":
            break
        if w not in ("llamado", "llamada", "de", "nombre", "que", "se", "llama", "es") or name_words:
            name_words.append(raw_w.strip(",.;:"))
    name = " ".join(w if w[:1].isupper() else w.capitalize() for w in name_words).strip()
    return {"name": name, "phone": phone, "email": email}


def _create_customer(conn, text: str) -> Answer:
    from app.exceptions import FarmaVozError

    data = parse_customer(text)
    if not data["name"]:
        return Answer("create_customer", "Falta el nombre",
                      "Para registrar un cliente di, por ejemplo: «crear cliente Ana López teléfono 7777 8888».")
    try:
        cid = customers.add_customer(conn, data["name"], data["phone"], data["email"])
    except FarmaVozError as exc:
        return Answer("create_customer", "No se pudo registrar", f"No registré al cliente: {exc}")
    extra = ", ".join(x for x in (f"teléfono {data['phone']}" if data["phone"] else "",
                                   f"correo {data['email']}" if data["email"] else "") if x)
    table = pd.DataFrame([{"Cliente #": cid, "Nombre": data["name"], "Teléfono": data["phone"] or "—",
                           "Correo": data["email"] or "—"}])
    return Answer("create_customer", "Cliente registrado",
                  f"Listo, registré a {data['name']}" + (f" con {extra}" if extra else "") + ".", table)


EXAMPLES = [
    "¿Cuánto acetaminofén queda?",
    "¿Qué medicamentos vencen este mes?",
    "¿Cuánto vendimos hoy?",
    "Algo para la fiebre",
    "Precio de la amoxicilina",
    "¿Qué productos están por agotarse?",
    "Los más vendidos de la semana",
    "¿Cuándo vence el omeprazol?",
    "Medicamentos que requieren receta",
    "Mostrar proveedores",
    "Crear cliente Ana López teléfono 7777 8888",
]


def help_answer() -> Answer:
    return Answer("help", "Qué puedo hacer",
                  "Puedo consultar existencias, precios, lotes y vencimientos, ventas, los más vendidos, stock bajo, "
                  "clientes, proveedores y medicamentos por síntoma. Prueba alguno de estos ejemplos.", tips=EXAMPLES)
