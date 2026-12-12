# CAPA: Transversal · configuración común a todas las capas
"""Configuración por variables de entorno (Docker) con valores por defecto para Windows."""
from __future__ import annotations

import os
import secrets
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]


def _ruta(var: str, defecto: Path) -> Path:
    p = Path(os.environ.get(var, str(defecto))).expanduser()
    if not p.is_absolute():
        p = RAIZ / p
    p.mkdir(parents=True, exist_ok=True)
    return p


DATOS = _ruta("FORENSEDOC_DATOS", RAIZ / "datos")
MODELOS = _ruta("FORENSEDOC_MODELOS", RAIZ / "modelos")
FRONTEND = RAIZ / "frontend"
ANALISIS_DIR = DATOS / "analisis"
ANALISIS_DIR.mkdir(parents=True, exist_ok=True)

DB_URL = os.environ.get("FORENSEDOC_DB_URL", f"sqlite:///{(DATOS / 'forensedoc.db').as_posix()}")
DISPOSITIVO = os.environ.get("FORENSEDOC_DISPOSITIVO", "auto")
TOKEN_HORAS = float(os.environ.get("FORENSEDOC_TOKEN_HORAS", "8"))
MAX_INTENTOS = int(os.environ.get("FORENSEDOC_MAX_INTENTOS", "5"))
BLOQUEO_MINUTOS = int(os.environ.get("FORENSEDOC_BLOQUEO_MINUTOS", "15"))
MAX_SUBIDA_MB = int(os.environ.get("FORENSEDOC_MAX_SUBIDA_MB", "25"))
# Umbral documental OPERATIVO de la Capa 6 (decisión del equipo, 10-dic-2026): 0,849 en vez del calibrado 0,895,
# que se consideró muy elevado. No modifica calibracion_capa4.json; cada resultado guarda ambos valores.
# Vacío = usar el umbral calibrado.
_umbral = os.environ.get("FORENSEDOC_UMBRAL_DOCUMENTAL", "0.849").strip()
UMBRAL_DOCUMENTAL = float(_umbral) if _umbral else None
INSTITUCION = os.environ.get("FORENSEDOC_INSTITUCION", "Universidad Nacional Mayor de San Marcos")
ZONA_HORARIA = os.environ.get("FORENSEDOC_ZONA_HORARIA", "America/Lima")


def _secreto() -> str:
    """Clave de firma de tokens: de la variable de entorno o persistida en datos/.secreto."""
    env = os.environ.get("FORENSEDOC_SECRETO")
    if env:
        return env
    f = DATOS / ".secreto"
    if f.is_file():
        return f.read_text(encoding="utf-8").strip()
    s = secrets.token_urlsafe(48)
    f.write_text(s, encoding="utf-8")
    return s


SECRETO = _secreto()
