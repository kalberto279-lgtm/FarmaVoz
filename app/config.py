"""Configuración central de FarmaVoz (rutas y constantes)."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = Path(os.getenv("FARMAVOZ_DB", BASE_DIR / "data" / "farmavoz.db"))
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
MUSIC_DIR = BASE_DIR / "music"
ASSETS_DIR = BASE_DIR / "ui" / "assets"

APP_NAME = "FarmaVoz"
TAGLINE = "Tu farmacia responde a tu voz"
BUSINESS_NAME = os.getenv("FARMAVOZ_BUSINESS", "Farmacia San Miguel")
CURRENCY = "$"
REPO_URL = "https://github.com/kalberto279-lgtm/FarmaVoz"

EXPIRY_WARNING_DAYS = 60      # un lote que vence dentro de este plazo se marca «por vencer»
SPEECH_LANGUAGE = "es-SV"     # idioma para reconocer la voz (español de El Salvador)
