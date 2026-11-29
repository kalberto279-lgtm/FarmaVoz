"""Carga los datos de demostración desde la terminal: python scripts/seed_demo.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.db import get_connection
from app.services import seed

if __name__ == "__main__":
    info = seed.load_demo_data(get_connection())
    print("Datos cargados:", info)
    print("Usuarios -> lappland / texas (administrador) · admin / admin123 · cajero / cajero123")
