"""Datos de demostración de una farmacia (reproducibles con semilla fija). Nombres genéricos y proveedores ficticios."""
from datetime import date, timedelta

import numpy as np

from app.services import auth
from app.services.catalog_data import AISLES, DRUG_INFO, EXTRA_SPECS, LABS

SUPPLIERS = [
    ("Distribuidora MedicSal", "2250-1100", "pedidos@medicsal.example"),
    ("Laboratorios Vida Plena", "2260-3344", "ventas@vidaplena.example"),
    ("FarmaCentro Mayoreo", "2270-5566", "contacto@farmacentro.example"),
    ("BioSalud Distribución", "2280-7788", "info@biosalud.example"),
]
# (código, nombre, principio activo, presentación, categoría, indicación, precio, costo, receta, popularidad, proveedor)
CATALOG = [
    ("ANA-001", "Acetaminofén 500 mg", "Paracetamol", "Caja 100 tabletas", "Analgésicos", "Dolor leve a moderado y fiebre", 3.50, 2.10, 0, 14, 0),
    ("ANA-002", "Ibuprofeno 400 mg", "Ibuprofeno", "Caja 50 tabletas", "Analgésicos", "Dolor, inflamación y fiebre", 4.25, 2.60, 0, 11, 0),
    ("ANA-003", "Naproxeno 550 mg", "Naproxeno sódico", "Caja 20 tabletas", "Analgésicos", "Dolor muscular e inflamación", 5.80, 3.70, 0, 5, 1),
    ("ANA-004", "Diclofenaco 50 mg", "Diclofenaco sódico", "Caja 30 tabletas", "Analgésicos", "Dolor e inflamación articular", 4.90, 2.95, 0, 5, 2),
    ("ANA-005", "Ácido acetilsalicílico 100 mg", "Aspirina", "Caja 30 tabletas", "Analgésicos", "Dolor de cabeza y prevención cardiovascular", 2.75, 1.60, 0, 6, 3),
    ("ATB-001", "Amoxicilina 500 mg", "Amoxicilina", "Caja 21 cápsulas", "Antibióticos", "Infección bacteriana respiratoria y de oído", 7.50, 4.40, 1, 7, 1),
    ("ATB-002", "Azitromicina 500 mg", "Azitromicina", "Caja 3 tabletas", "Antibióticos", "Infección bacteriana respiratoria", 9.90, 5.80, 1, 5, 1),
    ("ATB-003", "Ciprofloxacina 500 mg", "Ciprofloxacina", "Caja 10 tabletas", "Antibióticos", "Infección urinaria", 8.40, 4.90, 1, 3, 2),
    ("ATB-004", "Cefalexina 500 mg", "Cefalexina", "Caja 20 cápsulas", "Antibióticos", "Infección de piel y garganta", 8.90, 5.20, 1, 3, 0),
    ("ALG-001", "Loratadina 10 mg", "Loratadina", "Caja 10 tabletas", "Antialérgicos", "Alergia, estornudos y picazón", 3.20, 1.80, 0, 8, 2),
    ("ALG-002", "Cetirizina 10 mg", "Cetirizina", "Caja 10 tabletas", "Antialérgicos", "Alergia y ronchas en la piel", 3.60, 2.00, 0, 6, 3),
    ("ALG-003", "Clorfenamina 4 mg", "Clorfenamina", "Caja 20 tabletas", "Antialérgicos", "Alergia y síntomas de gripe", 2.40, 1.30, 0, 5, 0),
    ("RES-001", "Antigripal día y noche", "Paracetamol + fenilefrina", "Caja 12 tabletas", "Respiratorio", "Gripe, congestión nasal y fiebre", 4.80, 2.90, 0, 10, 0),
    ("RES-002", "Jarabe para la tos 120 ml", "Dextrometorfano", "Frasco 120 ml", "Respiratorio", "Tos seca e irritación de garganta", 5.50, 3.30, 0, 7, 3),
    ("RES-003", "Ambroxol jarabe 120 ml", "Ambroxol", "Frasco 120 ml", "Respiratorio", "Tos con flema", 5.20, 3.10, 0, 5, 1),
    ("RES-004", "Salbutamol inhalador", "Salbutamol", "Inhalador 200 dosis", "Respiratorio", "Asma y dificultad para respirar", 9.50, 6.10, 1, 3, 2),
    ("RES-005", "Pastillas para la garganta", "Benzocaína + mentol", "Sobre 16 pastillas", "Respiratorio", "Dolor e irritación de garganta", 2.10, 1.10, 0, 8, 3),
    ("GAS-001", "Omeprazol 20 mg", "Omeprazol", "Caja 14 cápsulas", "Gastrointestinal", "Acidez, gastritis y reflujo", 4.40, 2.40, 0, 9, 0),
    ("GAS-002", "Antiácido masticable", "Hidróxido de aluminio y magnesio", "Frasco 50 tabletas", "Gastrointestinal", "Acidez y malestar estomacal", 3.90, 2.20, 0, 7, 3),
    ("GAS-003", "Loperamida 2 mg", "Loperamida", "Caja 12 tabletas", "Gastrointestinal", "Diarrea aguda", 3.30, 1.90, 0, 5, 2),
    ("GAS-004", "Suero oral 500 ml", "Sales de rehidratación", "Botella 500 ml", "Gastrointestinal", "Deshidratación por diarrea o vómito", 1.25, 0.70, 0, 11, 1),
    ("GAS-005", "Metoclopramida 10 mg", "Metoclopramida", "Caja 20 tabletas", "Gastrointestinal", "Náusea y vómito", 3.80, 2.10, 1, 3, 0),
    ("CRD-001", "Losartán 50 mg", "Losartán potásico", "Caja 30 tabletas", "Cardiovascular", "Presión arterial alta", 6.90, 3.80, 1, 7, 1),
    ("CRD-002", "Enalapril 10 mg", "Enalapril", "Caja 30 tabletas", "Cardiovascular", "Presión arterial alta", 5.40, 2.90, 1, 5, 2),
    ("CRD-003", "Atorvastatina 20 mg", "Atorvastatina", "Caja 30 tabletas", "Cardiovascular", "Colesterol alto", 8.80, 4.90, 1, 5, 1),
    ("DIA-001", "Metformina 850 mg", "Metformina", "Caja 30 tabletas", "Diabetes", "Diabetes tipo 2 (control de azúcar)", 4.60, 2.50, 1, 8, 0),
    ("DIA-002", "Glibenclamida 5 mg", "Glibenclamida", "Caja 30 tabletas", "Diabetes", "Diabetes tipo 2", 3.70, 2.00, 1, 4, 2),
    ("DIA-003", "Tiras reactivas de glucosa", "Tiras de medición", "Caja 50 tiras", "Diabetes", "Medición de glucosa en sangre", 18.50, 12.40, 0, 3, 3),
    ("VIT-001", "Vitamina C 1 g efervescente", "Ácido ascórbico", "Tubo 10 tabletas", "Vitaminas", "Vitamina para las defensas", 3.40, 1.90, 0, 9, 3),
    ("VIT-002", "Complejo B", "Vitaminas B1, B6, B12", "Caja 30 tabletas", "Vitaminas", "Vitamina para cansancio y nervios", 5.90, 3.30, 0, 5, 1),
    ("VIT-003", "Multivitamínico adulto", "Multivitamínico", "Frasco 60 tabletas", "Vitaminas", "Vitamina y minerales diarios", 9.80, 5.90, 0, 4, 3),
    ("VIT-004", "Hierro + ácido fólico", "Sulfato ferroso", "Caja 30 tabletas", "Vitaminas", "Vitamina para anemia y embarazo", 4.70, 2.60, 0, 4, 0),
    ("DER-001", "Clotrimazol crema 1 %", "Clotrimazol", "Tubo 20 g", "Dermatología", "Hongos en la piel y pie de atleta", 3.90, 2.10, 0, 4, 2),
    ("DER-002", "Hidrocortisona crema 1 %", "Hidrocortisona", "Tubo 15 g", "Dermatología", "Picazón, alergia e inflamación de la piel", 4.20, 2.40, 0, 3, 3),
    ("PAU-001", "Alcohol 70 % 250 ml", "Alcohol etílico", "Frasco 250 ml", "Primeros auxilios", "Limpieza de herida y desinfección", 1.80, 0.95, 0, 9, 1),
    ("PAU-002", "Curitas surtidas", "Vendas adhesivas", "Caja 30 unidades", "Primeros auxilios", "Protección de herida y cortada pequeña", 2.30, 1.20, 0, 7, 0),
]
BASE_CATALOG = CATALOG


def _expanded_catalog() -> list:
    """Genera variantes reales de farmacia: concentración × presentación × laboratorio (precios coherentes)."""
    items, n = [], 0
    for ingr, generic, prefix, cat, ind, rx, base, strengths, forms in EXTRA_SPECS:
        for si, strength in enumerate(strengths):
            for fi, form in enumerate(forms):
                for li, lab in enumerate(LABS):
                    n += 1
                    price = round(base * (1 + 0.18 * si) * (1 + 0.12 * fi) * (0.85 + 0.06 * li), 2)
                    items.append((f"{prefix}-{1000 + n}", f"{generic} {strength} {form} · {lab}", ingr,
                                  form.capitalize(), cat, ind, price, round(price * 0.62, 2), rx, 0.35, li % 4))
    return items


CATALOG = BASE_CATALOG + _expanded_catalog()


def location_for(index: int, category: str, ingredient: str) -> str:
    aisle = AISLES.get(category, 9)
    shelf = "ABCDEF"[sum(map(ord, ingredient)) % 6]
    return f"Pasillo {aisle} · Estante {shelf} · Nivel {1 + index % 4}"


CUSTOMERS = [
    ("María José Hernández", "7012-3344", "majo.hernandez@correo.example"), ("Carlos Alberto Rivas", "7765-1020", None),
    ("Ana Lucía Martínez", "6123-9087", "analu.mtz@correo.example"), ("José Roberto Flores", "7450-2211", None),
    ("Gabriela Portillo", "7898-6655", "gaby.portillo@correo.example"), ("Luis Fernando Chávez", None, "lfchavez@correo.example"),
    ("Sofía Alvarenga", "6011-4433", None), ("Ricardo Mejía", "7234-8890", "rmejia@correo.example"),
    ("Daniela Guevara", "7321-0099", "dani.guevara@correo.example"), ("Óscar Ventura", "6555-7788", None),
]
USERS = [("lappland", "Kevin Alberto Portillo Chávez", "texas", "admin"),
         ("admin", "Administrador de demostración", "admin123", "admin"),
         ("cajero", "Cajero de demostración", "cajero123", "cajero")]
MIN_STOCK = 15


def load_demo_data(conn, days: int = 120, seed: int = 42) -> dict:
    """Reemplaza todos los datos por un catálogo, lotes, clientes, usuarios y un historial de ventas simulado."""
    rng = np.random.default_rng(seed)
    conn.executescript("DELETE FROM voice_queries; DELETE FROM sale_items; DELETE FROM sales; DELETE FROM batches; "
                       "DELETE FROM products; DELETE FROM customers; DELETE FROM suppliers; DELETE FROM users; DELETE FROM drug_info;")
    today = date.today()
    n = len(CATALOG)
    with conn:
        conn.executemany("INSERT INTO suppliers (id, name, phone, email) VALUES (?,?,?,?)",
                         [(i + 1, *s) for i, s in enumerate(SUPPLIERS)])
        conn.executemany(
            "INSERT INTO products (id, code, name, active_ingredient, presentation, category, indication, price, cost, "
            "requires_prescription, min_stock, supplier_id, location) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
            [(i + 1, *c[:9], MIN_STOCK, c[10] + 1, location_for(i, c[4], c[2])) for i, c in enumerate(CATALOG)])
        conn.executemany("INSERT INTO drug_info VALUES (?,?,?,?,?)", [(k, *v) for k, v in DRUG_INFO.items()])
        conn.executemany("INSERT INTO customers (id, name, phone, email) VALUES (?,?,?,?)",
                         [(i + 1, *c) for i, c in enumerate(CUSTOMERS)])

        # Lotes: la mayoría vigentes; algunos por vencer, otros ya vencidos y unos pocos productos con stock bajo.
        batches, lot_no = [], 1000
        low = set(rng.choice(n, 5, replace=False).tolist())
        soon = set(rng.choice(n, 6, replace=False).tolist())
        gone = set(rng.choice(n, 3, replace=False).tolist())
        for i in range(n):
            for k in range(int(rng.integers(1, 3)) if i not in low else 1):
                lot_no += 1
                qty = int(rng.integers(3, MIN_STOCK)) if i in low else int(rng.integers(30, 120))
                days_left = int(rng.integers(150, 720))
                if k == 0 and i in soon:
                    days_left = int(rng.integers(5, 55))
                batches.append((i + 1, f"L{lot_no}", (today + timedelta(days=days_left)).isoformat(), qty))
            if i in gone:
                lot_no += 1
                batches.append((i + 1, f"L{lot_no}", (today - timedelta(days=int(rng.integers(2, 40)))).isoformat(),
                                int(rng.integers(4, 20))))
        conn.executemany("INSERT INTO batches (product_id, lot, expiry_date, quantity) VALUES (?,?,?,?)", batches)

        # Historial de ventas: tendencia creciente, más movimiento lunes y sábado, horario 7:00–20:00.
        weights = np.array([c[9] for c in CATALOG], dtype=float)
        weights /= weights.sum()
        loyalty = np.linspace(2, 0.5, len(CUSTOMERS))
        loyalty /= loyalty.sum()
        sale_id, sales, items = 0, [], []
        for t in range(days):
            d = today - timedelta(days=days - 1 - t)
            factor = (1 + 0.003 * t) * (1.25 if d.weekday() in (0, 5) else 1.0) * (0.75 if d.weekday() == 6 else 1.0)
            for _ in range(rng.poisson(30 * factor)):
                sale_id += 1
                ts = f"{d.isoformat()} {int(rng.integers(7, 21)):02d}:{int(rng.integers(0, 60)):02d}:00"
                total, rx = 0.0, None
                for idx in rng.choice(n, size=int(rng.integers(1, 4)), replace=False, p=weights):
                    qty = int(rng.integers(1, 3))
                    c = CATALOG[idx]
                    items.append((sale_id, int(idx) + 1, qty, c[6], c[7]))
                    total += qty * c[6]
                    if c[8]:
                        rx = f"RX-{int(rng.integers(10000, 99999))}"
                customer = int(rng.choice(len(CUSTOMERS), p=loyalty)) + 1 if rng.random() < 0.35 else None
                sales.append((sale_id, ts, round(total, 2), customer, rx))
        conn.executemany("INSERT INTO sales (id, sold_at, total, customer_id, prescription) VALUES (?,?,?,?,?)", sales)
        conn.executemany("INSERT INTO sale_items (sale_id, product_id, quantity, unit_price, unit_cost) VALUES (?,?,?,?,?)", items)
    for username, full_name, password, role in USERS:
        auth.create_user(conn, username, full_name, password, role)
    return {"products": n, "batches": len(batches), "customers": len(CUSTOMERS), "suppliers": len(SUPPLIERS),
            "sales": len(sales), "items": len(items)}
