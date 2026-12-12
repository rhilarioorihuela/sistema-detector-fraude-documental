# CAPA: Transversal · contraseñas y tokens
"""Autenticación: contraseñas PBKDF2-SHA256 (600 000 iteraciones) y tokens JWT HS256."""
from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
from datetime import datetime, timedelta, timezone

import jwt

from ..config import SECRETO, TOKEN_HORAS

ITER = 600_000


def hash_clave(clave: str) -> str:
    sal = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), sal, ITER)
    return f"pbkdf2_sha256${ITER}${base64.b64encode(sal).decode()}${base64.b64encode(dk).decode()}"


def verificar_clave(clave: str, guardado: str) -> bool:
    try:
        alg, it, sal, dk = guardado.split("$")
        if alg != "pbkdf2_sha256":
            return False
        calc = hashlib.pbkdf2_hmac("sha256", clave.encode("utf-8"), base64.b64decode(sal), int(it))
        return hmac.compare_digest(calc, base64.b64decode(dk))
    except Exception:
        return False


def politica_clave(clave: str) -> str | None:
    """Devuelve el motivo de rechazo o None si la contraseña es aceptable."""
    if len(clave) < 10:
        return "La contraseña debe tener al menos 10 caracteres."
    if not re.search(r"[A-Za-zÁÉÍÓÚáéíóúÑñ]", clave) or not re.search(r"\d", clave):
        return "La contraseña debe combinar letras y números."
    if clave.lower() in {"contraseña1", "password123", "forensedoc1", "admin12345"}:
        return "La contraseña es demasiado común."
    return None


def clave_temporal() -> str:
    alfabeto = "ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789"
    base = "".join(secrets.choice(alfabeto) for _ in range(10))
    return base + str(secrets.randbelow(90) + 10)


def crear_token(usuario_id: int, version: int) -> str:
    ahora = datetime.now(timezone.utc)
    payload = {"sub": str(usuario_id), "ver": version, "iat": ahora, "exp": ahora + timedelta(hours=TOKEN_HORAS)}
    return jwt.encode(payload, SECRETO, algorithm="HS256")


def leer_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, SECRETO, algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


def utc(dt: datetime | None) -> datetime | None:
    """SQLite devuelve fechas sin zona: se interpretan como UTC."""
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
