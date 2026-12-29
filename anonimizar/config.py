"""Ajustes privados: variables de entorno o el archivo .env de la raíz (no se sube)."""
import os
from pathlib import Path

ENV = Path(__file__).resolve().parents[1] / ".env"


def setting(name, default=""):
    if os.environ.get(name):
        return os.environ[name]
    lines = ENV.read_text().splitlines() if ENV.exists() else []
    pairs = dict(line.split("=", 1) for line in lines
                 if "=" in line and not line.startswith("#"))
    return pairs.get(name, "").strip().strip("\"'") or default


def require(name):
    value = setting(name)
    if not value:
        raise SystemExit(f"Falta {name}: cópielo en el archivo .env (vea .env.example)")
    return value
