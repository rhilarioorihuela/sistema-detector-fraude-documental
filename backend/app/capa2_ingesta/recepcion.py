# CAPA: 2 · Ingesta (recepción del archivo)
"""Capa 2 · ingesta: recibe el archivo (pantalla «Nuevo análisis», portal de reclamos o registro en tienda),
comprueba extensión y tamaño, registra el análisis con el SHA-256 del original y lo deja listo para la cola.

La captura (Capa 1) es la foto o el escaneo que hace el cliente o el personal; no pasa por este sistema.
"""
from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from fastapi import HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..capa4_enlace import capa4
from ..capa5_persistencia import almacen
from ..capa5_persistencia.models import Analisis, Usuario
from ..config import MAX_SUBIDA_MB

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff"}
TIPOS_DOCUMENTO = ["Factura", "Boleta de venta", "Recibo / ticket", "Comprobante de pago", "Voucher bancario",
                   "Constancia / certificado", "Otro"]


def modelo_listo() -> None:
    if capa4().perfil_disponible() is None:
        raise HTTPException(409, "El modelo no tiene pesos instalados. Un administrador debe descargarlos en Sistema.")


async def leer_subida(f: UploadFile, etiqueta: str) -> tuple[bytes, str]:
    nombre = (f.filename or "archivo").replace("\\", "/").split("/")[-1][:200]
    ext = ("." + nombre.rsplit(".", 1)[-1].lower()) if "." in nombre else ""
    if ext not in EXT:
        raise HTTPException(400, f"{etiqueta}: formato no permitido ({ext or 'sin extensión'}). Use JPG, PNG, BMP, WebP o TIFF.")
    data = await f.read(MAX_SUBIDA_MB * 1024 * 1024 + 1)
    if len(data) > MAX_SUBIDA_MB * 1024 * 1024:
        raise HTTPException(413, f"{etiqueta}: supera {MAX_SUBIDA_MB} MB.")
    if not data:
        raise HTTPException(400, f"{etiqueta}: el archivo está vacío.")
    return data, ext


def _nuevo_codigo(db: Session) -> str:
    anio = datetime.now(timezone.utc).year
    n = db.scalar(select(func.count(Analisis.id)).where(Analisis.codigo.like(f"FD-{anio}-%"))) or 0
    while True:
        n += 1
        codigo = f"FD-{anio}-{n:05d}"
        if not db.scalar(select(Analisis.id).where(Analisis.codigo == codigo)):
            return codigo


def registrar_analisis(db: Session, u: Usuario, data: bytes, ext: str, nombre: str, tipo_documento: str,
                       referencia_caso: str = "", observaciones: str = "",
                       ref: tuple[bytes, str] | None = None) -> Analisis:
    """Crea el análisis y guarda el archivo original; se encola tras el commit (cola.encolar)."""
    a = Analisis(codigo=_nuevo_codigo(db), usuario_id=u.id, nombre_archivo=(nombre or "documento")[:255],
                 tipo_documento=(tipo_documento or "Otro")[:60], referencia_caso=referencia_caso.strip()[:120],
                 observaciones=observaciones.strip()[:4000], sha256_original=hashlib.sha256(data).hexdigest(),
                 tiene_referencia=ref is not None)
    db.add(a); db.flush()
    almacen.guardar_entrada(a.codigo, data, ext, ref)
    return a
