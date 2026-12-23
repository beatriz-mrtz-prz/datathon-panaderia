"""Rutas y parámetros comunes. Las credenciales se leen de .env, nunca del código."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

RAIZ = Path(__file__).resolve().parents[2]
DATOS = RAIZ / "data"
SQL = RAIZ / "sql"

if load_dotenv:
    load_dotenv(RAIZ / ".env")

INICIO_ESTUDIO = "2021-05-01"
INICIO_TEST = "2023-04-19"          # últimos 30 días, igual que en clase
TIENDA = (36.721477644071705, -4.363132134392174)
SEMILLA = 42


def credenciales() -> dict:
    clave = os.getenv("DB_PASSWORD")
    if not clave:
        raise RuntimeError("Falta DB_PASSWORD: copia .env.example como .env y rellénalo.")
    return {
        "host": os.getenv("DB_HOST", "127.0.0.1"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "user": os.getenv("DB_USER", "root"),
        "password": clave,
        "database": os.getenv("DB_NAME", "panaderia"),
    }
