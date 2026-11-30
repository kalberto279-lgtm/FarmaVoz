"""Capa de persistencia: SQLite (biblioteca estándar) con esquema relacional."""
import sqlite3
from pathlib import Path

from app import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY,
    username      TEXT NOT NULL UNIQUE,
    full_name     TEXT NOT NULL,
    role          TEXT NOT NULL CHECK (role IN ('admin', 'cajero')),
    password_hash TEXT NOT NULL,
    salt          TEXT NOT NULL,
    active        INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS suppliers (
    id     INTEGER PRIMARY KEY,
    name   TEXT NOT NULL UNIQUE,
    phone  TEXT,
    email  TEXT,
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS products (
    id                    INTEGER PRIMARY KEY,
    code                  TEXT    NOT NULL UNIQUE,
    name                  TEXT    NOT NULL,
    active_ingredient     TEXT    NOT NULL,
    presentation          TEXT    NOT NULL,
    category              TEXT    NOT NULL,
    indication            TEXT    NOT NULL DEFAULT '',
    price                 REAL    NOT NULL CHECK (price > 0),
    cost                  REAL    NOT NULL CHECK (cost >= 0),
    requires_prescription INTEGER NOT NULL DEFAULT 0 CHECK (requires_prescription IN (0, 1)),
    min_stock             INTEGER NOT NULL DEFAULT 10 CHECK (min_stock >= 0),
    supplier_id           INTEGER REFERENCES suppliers(id),
    location              TEXT    NOT NULL DEFAULT '',
    active                INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS drug_info (
    active_ingredient TEXT PRIMARY KEY,
    how_to_take       TEXT NOT NULL,
    side_effects      TEXT NOT NULL,
    recommendations   TEXT NOT NULL,
    medical_use       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS batches (
    id          INTEGER PRIMARY KEY,
    product_id  INTEGER NOT NULL REFERENCES products(id),
    lot         TEXT    NOT NULL,
    expiry_date TEXT    NOT NULL,
    quantity    INTEGER NOT NULL CHECK (quantity >= 0),
    received_at TEXT    NOT NULL DEFAULT (date('now', 'localtime')),
    UNIQUE (product_id, lot)
);
CREATE TABLE IF NOT EXISTS customers (
    id         INTEGER PRIMARY KEY,
    name       TEXT NOT NULL,
    phone      TEXT,
    email      TEXT UNIQUE,
    created_at TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    active     INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS sales (
    id           INTEGER PRIMARY KEY,
    sold_at      TEXT NOT NULL,
    total        REAL NOT NULL,
    customer_id  INTEGER REFERENCES customers(id),
    user_id      INTEGER REFERENCES users(id),
    prescription TEXT
);
CREATE TABLE IF NOT EXISTS sale_items (
    id         INTEGER PRIMARY KEY,
    sale_id    INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    batch_id   INTEGER REFERENCES batches(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0),
    unit_price REAL    NOT NULL,
    unit_cost  REAL    NOT NULL
);
CREATE TABLE IF NOT EXISTS voice_queries (
    id         INTEGER PRIMARY KEY,
    asked_at   TEXT NOT NULL DEFAULT (datetime('now', 'localtime')),
    query      TEXT NOT NULL,
    intent     TEXT NOT NULL,
    results    INTEGER NOT NULL,
    user_id    INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS orders (
    id            INTEGER PRIMARY KEY,
    code          TEXT    NOT NULL UNIQUE,
    customer_name TEXT    NOT NULL,
    phone         TEXT,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now', 'localtime')),
    status        TEXT    NOT NULL DEFAULT 'pendiente' CHECK (status IN ('pendiente', 'entregado', 'cancelado')),
    sale_id       INTEGER REFERENCES sales(id)
);
CREATE TABLE IF NOT EXISTS order_items (
    id         INTEGER PRIMARY KEY,
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id INTEGER NOT NULL REFERENCES products(id),
    quantity   INTEGER NOT NULL CHECK (quantity > 0)
);
CREATE INDEX IF NOT EXISTS idx_batches_product ON batches(product_id);
CREATE INDEX IF NOT EXISTS idx_batches_expiry ON batches(expiry_date);
CREATE INDEX IF NOT EXISTS idx_sales_date ON sales(sold_at);
CREATE INDEX IF NOT EXISTS idx_items_sale ON sale_items(sale_id);
CREATE INDEX IF NOT EXISTS idx_items_product ON sale_items(product_id);
CREATE VIEW IF NOT EXISTS product_stock AS
    SELECT p.id, COALESCE(SUM(CASE WHEN b.expiry_date >= date('now', 'localtime') THEN b.quantity END), 0) AS stock,
           MIN(CASE WHEN b.quantity > 0 AND b.expiry_date >= date('now', 'localtime') THEN b.expiry_date END) AS next_expiry
    FROM products p LEFT JOIN batches b ON b.product_id = p.id GROUP BY p.id;
"""


def _migrate(conn: sqlite3.Connection) -> None:
    """Actualiza bases de versiones anteriores sin perder datos."""
    cols = {r[1] for r in conn.execute("PRAGMA table_info(products)")}
    if cols and "location" not in cols:
        conn.execute("ALTER TABLE products ADD COLUMN location TEXT NOT NULL DEFAULT ''")
        conn.commit()


def get_connection(path=None) -> sqlite3.Connection:
    """Abre la base (o ':memory:') y garantiza que el esquema exista."""
    path = str(path or config.DB_PATH)
    if path != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    _migrate(conn)
    conn.executescript(SCHEMA)
    return conn
