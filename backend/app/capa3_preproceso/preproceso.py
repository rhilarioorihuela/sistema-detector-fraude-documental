# CAPA: 3 · Preprocesamiento (formato, tamaño, hash enviado)
"""Capa 3 · preprocesamiento: archivo subido -> JPEG que analiza la Capa 4 + registro de lo que se hizo.

* Un JPEG de hasta 4 000 px se pasa a la Capa 4 BYTE A BYTE: no se decodifica ni se vuelve a guardar
  (una recompresión a 95 baja el IoU de 0,90 a 0,62; ajuste 1 del 11-dic). `jpeg_intacto` lo declara.
* PNG, BMP, WebP y TIFF se convierten a JPEG calidad 95 sin submuestreo de croma; las
  transparencias se ponen sobre fondo blanco. Una foto MPO de móvil se toma por su primera vista.
* Si el lado mayor supera 4 000 px se reduce con INTER_AREA y se informa: el re-escalado debilita
  las huellas de compresión y el veredicto pasa a ser menos fiable.
* No recorta ni endereza. Todo cambio queda en `preproceso`, que viaja con el veredicto.
* `sha256_enviado` es el hash de los bytes que se entregan a la Capa 4 (obligatorio allí: exigir_sha256).
  Con un JPEG intacto coincide con `sha256_original`, el que registró la Capa 2; si difiere, hubo regrabado
  y queda declarado (convertido_a_jpeg95 / reescalado).
* `origen` es la revisión de origen del archivo (metadatos, calidad JPEG, canal de mensajería): indicios
  para el revisor que no cambian el veredicto. Ver origen.py.
"""
from __future__ import annotations

import hashlib
import io

import cv2
import numpy as np
from PIL import Image

from .origen import revisar_origen

FORMATOS = {"JPEG", "PNG", "BMP", "WEBP", "TIFF", "MPO"}
MAX_LADO = 4000


class ErrorPreproceso(ValueError):
    """El archivo no puede prepararse para el análisis (mismo efecto que ERROR_ENTRADA: «no analizable»)."""
    codigo = "ERROR_ENTRADA"


def _sha256(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def preparar(data: bytes, max_bytes: int, max_lado: int = MAX_LADO) -> tuple[bytes, dict]:
    """Devuelve (bytes JPEG a analizar, registro de preproceso con sha256_enviado y origen)."""
    jpeg, pre = _preparar(data, max_bytes, max_lado)
    pre["sha256_enviado"] = _sha256(jpeg)
    pre["jpeg_intacto"] = pre["sha256_enviado"] == pre["sha256_original"]
    pre["origen"] = revisar_origen(data)
    return jpeg, pre


def _preparar(data: bytes, max_bytes: int, max_lado: int) -> tuple[bytes, dict]:
    if not data:
        raise ErrorPreproceso("El archivo está vacío.")
    if len(data) > max_bytes:
        raise ErrorPreproceso(f"El archivo supera el máximo de {max_bytes // (1024 * 1024)} MB.")
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception as exc:
        raise ErrorPreproceso("No es una imagen válida o el formato no está soportado.") from exc
    fmt = (im.format or "").upper()
    if fmt not in FORMATOS:
        raise ErrorPreproceso(f"Formato {fmt or 'desconocido'} no soportado. Use JPG, PNG, BMP, WebP o TIFF.")
    if getattr(im, "n_frames", 1) != 1 and fmt != "MPO":
        raise ErrorPreproceso("Use una sola página: TIFF multipágina o animaciones no están soportados.")
    w, h = im.size
    pre = {
        "formato_original": fmt, "ancho_original": w, "alto_original": h,
        "bytes_original": len(data), "sha256_original": _sha256(data),
        "convertido_a_jpeg95": False, "reescalado": None,
        "orientacion_exif": int(im.getexif().get(274, 1) or 1), "orientacion_aplicada": False,
        "recorte": False, "enderezado": False,
    }
    necesita_reducir = max(w, h) > max_lado
    if fmt in ("JPEG", "MPO") and not necesita_reducir:
        if fmt == "MPO":  # foto de móvil con varias vistas: se toma la primera como JPEG
            buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=95, subsampling=0)
            pre["convertido_a_jpeg95"] = True
            return buf.getvalue(), pre
        return data, pre
    # fondo blanco para transparencias (evita leer la transparencia como tinta negra)
    if im.mode in ("RGBA", "LA") or "transparency" in im.info:
        base = Image.new("RGBA", im.size, "white")
        base.alpha_composite(im.convert("RGBA"))
        rgb = base.convert("RGB")
    else:
        rgb = im.convert("RGB")
    if necesita_reducir:
        f = max_lado / float(max(w, h))
        nw, nh = max(8, int(round(w * f))), max(8, int(round(h * f)))
        arr = cv2.resize(np.asarray(rgb), (nw, nh), interpolation=cv2.INTER_AREA)
        rgb = Image.fromarray(arr)
        pre["reescalado"] = round(f, 4)
    buf = io.BytesIO()
    rgb.save(buf, "JPEG", quality=95, subsampling=0)
    pre["convertido_a_jpeg95"] = True
    return buf.getvalue(), pre
