"""Usuarios e inicio de sesión. Las contraseñas se guardan con PBKDF2-SHA256 y sal aleatoria."""
import hashlib
import hmac
import secrets
import sqlite3

from app.exceptions import AuthError, ValidationError
from app.validators import require_text

ITERATIONS = 200_000
ROLES = ("admin", "cajero")
MIN_PASSWORD = 5


def _hash(password: str, salt: str) -> str:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), ITERATIONS).hex()


def create_user(conn, username, full_name, password, role="cajero") -> int:
    username = require_text(username, "Usuario", 30).lower()
    full_name = require_text(full_name, "Nombre completo")
    if not isinstance(password, str) or len(password) < MIN_PASSWORD:
        raise ValidationError(f"La contraseña debe tener al menos {MIN_PASSWORD} caracteres.")
    if role not in ROLES:
        raise ValidationError(f"Rol inválido: {role}.")
    salt = secrets.token_hex(16)
    try:
        with conn:
            cur = conn.execute(
                "INSERT INTO users (username, full_name, role, password_hash, salt) VALUES (?,?,?,?,?)",
                (username, full_name, role, _hash(password, salt), salt),
            )
    except sqlite3.IntegrityError:
        raise ValidationError(f"El usuario «{username}» ya existe.") from None
    return cur.lastrowid


def authenticate(conn, username, password) -> dict:
    """Devuelve el usuario si las credenciales son válidas; si no, lanza AuthError (mismo mensaje en ambos casos)."""
    row = conn.execute("SELECT * FROM users WHERE username = ? AND active = 1",
                       ((username or "").strip().lower(),)).fetchone()
    if row is None or not hmac.compare_digest(row["password_hash"], _hash(password or "", row["salt"])):
        raise AuthError("Usuario o contraseña incorrectos.")
    return {"id": row["id"], "username": row["username"], "full_name": row["full_name"], "role": row["role"]}


def has_users(conn) -> bool:
    return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] > 0
