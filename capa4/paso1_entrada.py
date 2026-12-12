# CAPA: 4 · Análisis · paso 1 (entrada)
"""Paso 1 · entrada: bytes -> bytes verificados y SHA-256 recalculado.

La Capa 4 recibe JPEG tal como debe analizarse: no recorta, no endereza, no re-escala ni convierte
formatos (eso lo hace la Capa 3 y lo declara en `preproceso`). Si algo no cumple el contrato se
rechaza con ERROR_ENTRADA y el documento no se procesa.

Desde el 11-dic el SHA-256 es obligatorio (exigir_sha256): la Capa 3 lo calcula sobre los mismos bytes que
envía; si falta o no coincide, hubo un cambio (o un regrabado oculto) entre capas.
"""
from __future__ import annotations

import hashlib
import io

from PIL import Image

from .config import Config
from .errores import ErrorEntrada


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def validar_entrada(jpeg: bytes, cfg: Config, sha256_esperado: str | None = None) -> dict:
    """Devuelve {sha256, ancho, alto} o lanza ErrorEntrada."""
    if not jpeg:
        raise ErrorEntrada("El archivo está vacío.")
    if len(jpeg) > cfg.max_bytes:
        raise ErrorEntrada(f"El archivo supera el máximo de {cfg.max_bytes // (1024 * 1024)} MB.")
    if not jpeg.startswith(b"\xff\xd8"):
        raise ErrorEntrada("La Capa 4 solo recibe JPEG (cabecera FF D8). Otros formatos se convierten antes, "
                           "en el preprocesamiento.")
    sha = sha256_bytes(jpeg)
    if cfg.exigir_sha256 and not (sha256_esperado or "").strip():
        raise ErrorEntrada("Falta sha256_original: la Capa 3 debe declarar el SHA-256 de los bytes que envía "
                           "(exigir_sha256).")
    if sha256_esperado and sha256_esperado.strip().lower() != sha:
        raise ErrorEntrada("El SHA-256 recibido no coincide con el de la imagen: la imagen cambió en el camino.")
    try:
        ancho, alto = Image.open(io.BytesIO(jpeg)).size   # solo lee la cabecera
    except Exception as exc:
        raise ErrorEntrada("No es una imagen JPEG válida.") from exc
    if max(ancho, alto) > cfg.max_lado:
        raise ErrorEntrada(f"La imagen mide {ancho}×{alto} px: el máximo es {cfg.max_lado} px de lado. "
                           "Debe reducirse en el preprocesamiento.")
    if min(ancho, alto) < cfg.lado_min:
        raise ErrorEntrada(
            f"La imagen es demasiado pequeña ({ancho}×{alto} px): el detector necesita al menos {cfg.lado_min} px de "
            "ancho y de alto. Pida una foto más grande o el archivo original del comprobante.")
    return {"sha256": sha, "ancho": ancho, "alto": alto}
