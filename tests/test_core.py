"""Pruebas automáticas (unittest: compatibles con `python -m unittest` y con pytest)."""
import pathlib
import tempfile
import unittest
from datetime import date, timedelta

from app.db import get_connection
from app.exceptions import AuthError, InsufficientStockError, NotFoundError, PrescriptionRequiredError, ValidationError
from app.services import analytics, assistant, auth, customers, explorer, forecast, inventory, reports, sales, seed, store


class BaseCase(unittest.TestCase):
    def setUp(self):
        self.db = get_connection(":memory:")
        self.sup = inventory.add_supplier(self.db, "Proveedor Test")
        self.pid = inventory.add_product(self.db, "tst-1", "Acetaminofén 500 mg", "Paracetamol", "Caja 10", "Analgésicos",
                                         2.50, 1.50, False, 5, self.sup, "Dolor y fiebre")
        self.rx = inventory.add_product(self.db, "TST-2", "Amoxicilina 500 mg", "Amoxicilina", "Caja 21", "Antibióticos",
                                        7.0, 4.0, True, 5, self.sup, "Infección bacteriana")
        soon, later = date.today() + timedelta(days=20), date.today() + timedelta(days=400)
        self.lot_soon = inventory.receive_batch(self.db, self.pid, "A1", soon, 4)
        inventory.receive_batch(self.db, self.pid, "A2", later, 10)
        inventory.receive_batch(self.db, self.rx, "B1", later, 3)

    def tearDown(self):
        self.db.close()

    def stock(self, pid):
        return inventory.get_product(self.db, pid)["stock"]


class InventoryTests(BaseCase):
    def test_stock_is_sum_of_batches(self):
        self.assertEqual(self.stock(self.pid), 14)

    def test_code_normalized_and_unique(self):
        self.assertEqual(inventory.get_product(self.db, self.pid)["code"], "TST-1")
        with self.assertRaises(ValidationError):
            inventory.add_product(self.db, "TST-1", "X", "Y", "Z", "C", 1, 0.5)

    def test_invalid_product_inputs(self):
        bad = [("", "n", "a", "p", "c", 1, 1), ("C9", "n", "a", "p", "c", 0, 0), ("C9", "n", "a", "p", "c", "abc", 1),
               ("C9", "n", "a", "p", "c", 1, 2), ("C9", "n", "a", "p", "c", float("nan"), 1)]
        for args in bad:
            with self.subTest(args=args), self.assertRaises(ValidationError):
                inventory.add_product(self.db, *args)

    def test_expired_batch_rejected_and_not_counted(self):
        with self.assertRaises(ValidationError):
            inventory.receive_batch(self.db, self.pid, "OLD", date.today() - timedelta(days=1), 5)
        self.db.execute("INSERT INTO batches (product_id, lot, expiry_date, quantity) VALUES (?,?,?,?)",
                        (self.pid, "VENC", (date.today() - timedelta(days=3)).isoformat(), 7))
        self.assertEqual(self.stock(self.pid), 14)
        self.assertEqual(list(inventory.expired(self.db)["lot"]), ["VENC"])
        self.assertEqual(inventory.discard_expired(self.db), 7)

    def test_expiring_and_low_stock(self):
        self.assertEqual(list(inventory.expiring(self.db, 30)["lot"]), ["A1"])
        self.assertIn("TST-2", set(inventory.low_stock(self.db)["code"]))

    def test_missing_product(self):
        with self.assertRaises(NotFoundError):
            inventory.get_product(self.db, 999)


class SalesTests(BaseCase):
    def test_fefo_takes_soonest_expiring_lot_first(self):
        sales.register_sale(self.db, [(self.pid, 6)])
        lots = inventory.batches(self.db, self.pid).set_index("lot")["quantity"]
        self.assertNotIn("A1", lots.index)          # lote A1 (vence antes) agotado primero
        self.assertEqual(lots["A2"], 8)

    def test_prescription_required(self):
        with self.assertRaises(PrescriptionRequiredError):
            sales.register_sale(self.db, [(self.rx, 1)])
        sale_id = sales.register_sale(self.db, [(self.rx, 1)], prescription="RX-1")
        self.assertEqual(self.db.execute("SELECT prescription FROM sales WHERE id=?", (sale_id,)).fetchone()[0], "RX-1")

    def test_insufficient_stock_is_atomic(self):
        with self.assertRaises(InsufficientStockError):
            sales.register_sale(self.db, [(self.pid, 2), (self.rx, 50)], prescription="RX-2")
        self.assertEqual(self.stock(self.pid), 14)
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM sales").fetchone()[0], 0)

    def test_bad_quantities(self):
        for items in ([], [(self.pid, 0)], [(self.pid, -1)], [(self.pid, "x")]):
            with self.subTest(items=items), self.assertRaises(ValidationError):
                sales.register_sale(self.db, items)

    def test_customer_history(self):
        cid = customers.add_customer(self.db, "Ana López", "7777-8888", "ANA@correo.sv")
        sales.register_sale(self.db, [(self.pid, 2)], customer_id=cid)
        self.assertEqual(customers.list_customers(self.db).iloc[0]["spent"], 5.0)
        with self.assertRaises(NotFoundError):
            sales.register_sale(self.db, [(self.pid, 1)], customer_id=999)


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.db = get_connection(":memory:")
        auth.create_user(self.db, "Kevin", "Kevin Portillo", "secreto1", "admin")

    def tearDown(self):
        self.db.close()

    def test_login_ok_and_case_insensitive_user(self):
        self.assertEqual(auth.authenticate(self.db, "KEVIN", "secreto1")["role"], "admin")

    def test_login_fails(self):
        for user, pwd in (("kevin", "mala"), ("nadie", "secreto1"), ("", "")):
            with self.subTest(user=user), self.assertRaises(AuthError):
                auth.authenticate(self.db, user, pwd)

    def test_password_not_stored_in_plain_text(self):
        row = self.db.execute("SELECT password_hash FROM users").fetchone()
        self.assertNotIn("secreto1", row[0])

    def test_weak_password_and_duplicate(self):
        with self.assertRaises(ValidationError):
            auth.create_user(self.db, "otro", "Otro", "123")
        with self.assertRaises(ValidationError):
            auth.create_user(self.db, "kevin", "Kevin", "secreto2")


class DemoDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.db = get_connection(":memory:")
        cls.info = seed.load_demo_data(cls.db, days=90, seed=1)
        cls.end, cls.start = date.today(), date.today() - timedelta(days=89)

    @classmethod
    def tearDownClass(cls):
        cls.db.close()

    def ask(self, text):
        return assistant.ask(self.db, text)

    def test_seed(self):
        self.assertEqual(self.info["products"], len(seed.CATALOG))
        self.assertGreater(self.info["sales"], 2000)
        self.assertGreater(len(inventory.expired(self.db)), 0)
        self.assertGreater(len(inventory.expiring(self.db)), 0)

    def test_assistant_product_stock_even_misspelled(self):
        for text in ("¿Cuánto acetaminofén queda?", "cuanto acetaminofen hay", "stock de acetaminofem"):
            with self.subTest(text=text):
                a = self.ask(text)
                self.assertEqual(a.intent, "product_info")
                self.assertEqual(a.table.iloc[0]["name"], "Acetaminofén 500 mg")

    def test_assistant_intents(self):
        cases = {
            "precio de la amoxicilina": "product_price",
            "¿cuándo vence el omeprazol?": "product_batches",
            "qué medicamentos vencen este mes": "expiring",
            "¿hay productos vencidos?": "expired",
            "cuánto vendimos hoy": "sales",
            "ventas de la semana": "sales",
            "los más vendidos": "top_products",
            "qué productos están por agotarse": "low_stock",
            "algo para la fiebre": "symptom",
            "tengo dolor de cabeza": "symptom",
            "medicamentos que requieren receta": "prescription",
            "mostrar proveedores": "suppliers",
            "clientes": "customers",
            "ayuda": "help",
            "xyzzy plugh": "not_found",
            "": "empty",
        }
        for text, intent in cases.items():
            with self.subTest(text=text):
                self.assertEqual(self.ask(text).intent, intent)

    def test_assistant_creates_customer_by_voice(self):
        cases = {
            "crear cliente Ana López teléfono 7777 8888": ("Ana López", "7777-8888", None),
            "registra un nuevo cliente llamado josé pérez correo jose arroba gmail punto com": ("José Pérez", None, "jose@gmail.com"),
            "agregar cliente María Ruiz con número 70123456 y correo maria@correo.sv": ("María Ruiz", "7012-3456", "maria@correo.sv"),
        }
        for text, (name, phone, email) in cases.items():
            with self.subTest(text=text):
                self.assertEqual(assistant.parse_customer(text), {"name": name, "phone": phone, "email": email})
                a = self.ask(text)
                self.assertEqual((a.intent, a.title), ("create_customer", "Cliente registrado"))
        names = set(customers.list_customers(self.db)["name"])
        self.assertTrue({"Ana López", "José Pérez", "María Ruiz"} <= names)

    def test_assistant_customer_errors(self):
        self.assertEqual(self.ask("crear cliente").title, "Falta el nombre")
        self.assertEqual(self.ask("crear cliente Luis teléfono 12").title, "No se pudo registrar")

    def test_assistant_drug_information(self):
        cases = {"qué medicamentos tenemos": "catalog", "para qué sirve el omeprazol": "product_recommendation",
                 "cómo se toma el ibuprofeno": "product_dosage", "efectos de la amoxicilina": "product_effects",
                 "qué otro medicamento es igual al acetaminofén": "product_equivalents",
                 "dónde está la loratadina": "product_location"}
        for text, intent in cases.items():
            with self.subTest(text=text):
                a = self.ask(text)
                self.assertEqual(a.intent, intent)
                if intent != "catalog":
                    self.assertIsNotNone(a.product_id)
        self.assertIn("Pasillo 3", self.ask("dónde está la loratadina").text)

    def test_catalog_has_more_than_1000_products_with_info_and_location(self):
        df = inventory.list_products(self.db)
        self.assertGreater(len(df), 1000)
        self.assertTrue(df["location"].str.startswith("Pasillo").all())
        self.assertTrue(all(inventory.drug_info(self.db, a) for a in df["active_ingredient"].unique()))
        eq = inventory.equivalents(self.db, int(df.iloc[0]["id"]))
        self.assertIn("Mismo principio activo", set(eq["relation"]))

    def test_assistant_symptom_results_are_relevant(self):
        names = set(self.ask("algo para la fiebre").table["name"])
        self.assertIn("Acetaminofén 500 mg", names)
        self.assertNotIn("Losartán 50 mg", names)

    def test_assistant_logs_queries(self):
        before = self.db.execute("SELECT COUNT(*) FROM voice_queries").fetchone()[0]
        self.ask("ventas de hoy")
        self.assertEqual(self.db.execute("SELECT COUNT(*) FROM voice_queries").fetchone()[0], before + 1)

    def test_kpis_and_analytics(self):
        k = analytics.kpis(self.db, self.start, self.end)
        self.assertAlmostEqual(k["revenue"], analytics.daily_sales(self.db, self.start, self.end)["revenue"].sum(), places=1)
        self.assertTrue(0 < k["margin_pct"] < 60)
        self.assertEqual(analytics.weekday_hour(self.db, self.start, self.end).shape[0], 7)
        with self.assertRaises(ValidationError):
            analytics.kpis(self.db, self.end, self.start)

    def test_forecast(self):
        res = forecast.forecast_revenue(analytics.daily_sales(self.db, self.start, self.end), horizon=14)
        self.assertEqual(len(res.forecast), 14)
        self.assertLess(res.mape, 25)
        self.assertTrue((forecast.reorder_suggestions(self.db)["suggested"] >= 0).all())

    def test_explorer_read_only(self):
        self.assertIn("batches", set(explorer.tables(self.db)["table"]))
        for sql in ("DELETE FROM products", "SELECT 1; DROP TABLE products", "UPDATE batches SET quantity=0"):
            with self.subTest(sql=sql), self.assertRaises(ValidationError):
                explorer.run_query(self.db, sql)
        self.assertEqual(explorer.run_query(self.db, "SELECT COUNT(*) AS n FROM products").iloc[0]["n"], len(seed.CATALOG))
        self.assertEqual(len(explorer.run_query(self.db, "SELECT * FROM products")), explorer.MAX_ROWS)  # tope de filas

    def test_pdf_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = reports.generate_pdf_report(self.db, pathlib.Path(tmp) / "r.pdf", self.start, self.end)
            self.assertEqual(out.read_bytes()[:4], b"%PDF")


class StoreTests(BaseCase):
    def test_public_catalog_hides_cost_and_stock(self):
        df = store.public_catalog(self.db)
        self.assertNotIn("cost", df.columns)
        self.assertNotIn("stock", df.columns)
        self.assertTrue(df["available"].all())

    def test_search_by_symptom_and_name(self):
        self.assertEqual(list(store.search(self.db, "algo para la fiebre")["id"]), [self.pid])
        self.assertEqual(list(store.search(self.db, "amoxicilina")["id"]), [self.rx])
        self.assertEqual(store.best_match(self.db, "cuánto cuesta el acetaminofén"), self.pid)

    def test_voice_search_filters_but_never_picks(self):
        syrup = inventory.add_product(self.db, "TOS-1", "Tosil Jarabe", "Dextrometorfano", "Jarabe 120 ml",
                                      "Respiratorio", 4.0, 2.0, False, 5, self.sup, "Tos seca")
        inventory.add_product(self.db, "TOS-2", "Tosil Tabletas", "Dextrometorfano", "Caja 10 tabletas",
                              "Respiratorio", 3.0, 1.5, False, 5, self.sup, "Tos seca")
        self.assertEqual(list(store.search(self.db, "jarabe para la tos")["id"]), [syrup])
        self.assertEqual(len(store.search(self.db, "quiero algo para la tos")), 2)

    def test_describe_informs_without_choosing(self):
        many = store.search(self.db, "dolor fiebre amoxicilina infeccion")
        one = store.search(self.db, "amoxicilina")
        self.assertIn("Amoxicilina 500 mg a $7.00", store.describe(one, "amoxicilina"))
        self.assertIn("Requiere receta", store.describe(one, "amoxicilina"))
        self.assertIn("No encontré", store.describe(store.search(self.db, "zzzz"), "zzzz"))
        all_ = store.public_catalog(self.db)
        text = store.describe(all_, "medicinas")
        self.assertIn("opciones desde $2.50", text)
        self.assertNotIn("Toca", text)
        self.assertLess(len(text), 90)   # una línea corta, no un párrafo

    def test_customer_questions(self):
        r = store.customer_answer(self.db, "¿Para qué sirve la amoxicilina?")
        self.assertEqual(r["go"], "product")
        self.assertIn("Requiere receta", r["say"])
        self.assertIn("Abrimos", store.customer_answer(self.db, "¿A qué hora abren?")["say"])
        self.assertEqual(store.customer_answer(self.db, "Muéstrame mi pedido")["go"], "cart")
        self.assertEqual(store.customer_answer(self.db, "Volver al inicio")["go"], "home")
        self.assertIsNone(store.customer_answer(self.db, "algo para la tos"))   # eso sigue siendo una búsqueda
        self.assertNotIn("unidades", store.customer_answer(self.db, "¿Tienen amoxicilina?")["say"])  # sin existencias

    def test_voice_add_to_cart(self):
        self.assertIsNone(store.parse_add("algo para la tos"))
        self.assertEqual(store.parse_add("agrega dos amoxicilina al carrito"), (2, "amoxicilina"))
        self.assertEqual(store.parse_add("añádeme una loratadina por favor"), (1, "loratadina"))
        kind, pid = store.resolve_add(self.db, "amoxicilina 500 mg")
        self.assertEqual(kind, "added")
        qty, q = store.parse_add("Agrégame dos amoxicilinas de quinientos miligramos.")
        self.assertEqual((qty, q), (2, "amoxicilinas 500 mg"))
        self.assertEqual(store.resolve_add(self.db, q)[0], "added")
        # Respuesta a «¿Cuál quieres agregar?»: solo dice la concentración.
        self.assertEqual(store.parse_add("agrega la de 500"), (1, "500"))
        self.assertEqual(store.resolve_add(self.db, "500", context="amoxicilina")[0], "added")
        self.assertEqual(store.resolve_add(self.db, ""), ("pick", None))

    def test_order_flow_creates_sale(self):
        code = store.create_order(self.db, {self.pid: 3}, "Ana López", "7777-8888")
        self.assertTrue(code.startswith("PL-"))
        order = store.list_orders(self.db).iloc[0]
        self.assertEqual(self.stock(self.pid), 14)          # apartar no descuenta existencias
        store.complete_order(self.db, int(order["id"]))
        self.assertEqual(self.stock(self.pid), 11)
        self.assertTrue(store.list_orders(self.db).empty)
        with self.assertRaises(ValidationError):
            store.cancel_order(self.db, int(order["id"]))  # ya entregado

    def test_order_validation(self):
        with self.assertRaises(ValidationError):
            store.create_order(self.db, {}, "Ana")
        with self.assertRaises(ValidationError):
            store.create_order(self.db, {self.pid: 1}, "  ")
        with self.assertRaises(InsufficientStockError):
            store.create_order(self.db, {self.rx: 50}, "Ana")

    def test_rx_order_needs_prescription_at_checkout(self):
        store.create_order(self.db, {self.rx: 1}, "Luis")
        oid = int(store.list_orders(self.db).iloc[0]["id"])
        with self.assertRaises(PrescriptionRequiredError):
            store.complete_order(self.db, oid)
        store.complete_order(self.db, oid, prescription="RX-123")
        self.assertEqual(self.stock(self.rx), 2)


if __name__ == "__main__":
    unittest.main()
