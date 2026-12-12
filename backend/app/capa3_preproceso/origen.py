# CAPA: 3 · Preprocesamiento (revisión de origen: metadatos)
"""Capa 3 · revisión de origen del archivo: lo que dicen sus metadatos y su compresión, sin la red.

Se calcula al recibir el archivo (antes de la Capa 4) y responde a «¿este archivo es el original de la
cámara o ya pasó por otras manos?». Señales:

* Calidad JPEG estimada con la tabla de cuantización (el mismo estimador del módulo 1 de la Capa 4) y
  tamaño: calidad < 90 o lado < 600 px es el patrón de un regrabado o un reenvío por mensajería
  (`canal_mensajeria`, ajuste del 11-dic). Medido: una recompresión a 95 baja el IoU de 0,90 a 0,62 y la
  mensajería a 0,53; el detector pierde la evidencia, por eso se avisa y se pide el original.
* Metadatos EXIF: cámara, programa con que se guardó, fechas de captura y de modificación. Un programa de
  edición declarado o una fecha de modificación posterior a la captura son indicios para el revisor.
* Formato sin historial de compresión (PNG, BMP…): típico de capturas de pantalla o exportaciones.

Son INDICIOS INFORMATIVOS: no deciden el veredicto de la Capa 4 (los metadatos se borran o se falsifican con
facilidad y su ausencia es normal en archivos reenviados). Nunca falla: ante un error devuelve lo que pudo leer.
"""
from __future__ import annotations

import io
import re

from PIL import ExifTags, Image

JPEG_CALIDAD_MIN, LADO_MIN = 90, 600    # mismos umbrales que capture.canal_mensajeria (capa4 v1, 11-dic)

_EDITORES = re.compile(r"photoshop|gimp|lightroom|snapseed|picsart|canva|pixlr|paint\.net|\bpaint\b|affinity|"
                       r"illustrator|photopea|fotor|inshot|meitu|polarr|vsco|photo ?editor|editor de fotos|"
                       r"acdsee|corel|paintshop|krita|pixelmator|luminar|facetune", re.I)
_MENSAJERIA = re.compile(r"whatsapp|telegram|messenger|wechat|signal|instagram|facebook", re.I)

_TAG = {v: k for k, v in ExifTags.TAGS.items()}


def _texto(v) -> str:
    if isinstance(v, bytes):
        v = v.decode("utf-8", "ignore")
    return str(v or "").replace("\x00", "").strip()[:120]


def _exif(im: Image.Image) -> dict:
    try:
        ex = im.getexif()
    except Exception:  # noqa: BLE001
        return {}
    sub = {}
    try:
        sub = ex.get_ifd(0x8769) or {}   # Exif IFD: fecha original, etc.
    except Exception:  # noqa: BLE001
        pass
    datos = {
        "fabricante": _texto(ex.get(_TAG["Make"])),
        "modelo": _texto(ex.get(_TAG["Model"])),
        "software": _texto(ex.get(_TAG["Software"])),
        "fecha_modificacion": _texto(ex.get(_TAG["DateTime"])),
        "fecha_captura": _texto(sub.get(_TAG["DateTimeOriginal"])),
    }
    datos["presente"] = bool(len(ex) or sub)
    return datos


def _calidad_jpeg(data: bytes) -> float | None:
    try:
        from capa4.modulo1_captura import estimate_jpeg_quality
        from capa4.paso2_decodificacion import leer_qtable_luma
        return round(float(estimate_jpeg_quality(leer_qtable_luma(data))), 1)
    except Exception:  # noqa: BLE001
        return None


def revisar_origen(data: bytes) -> dict:
    """Ficha de origen del archivo tal como se recibió: medidas, metadatos e indicios con su explicación."""
    out = {"formato": None, "ancho": None, "alto": None, "calidad_jpeg_est": None, "exif": {},
           "canal_mensajeria": False, "indicios": [], "estado": "ok"}
    try:
        im = Image.open(io.BytesIO(data))
        fmt = (im.format or "").upper()
        w, h = im.size
    except Exception:  # noqa: BLE001
        out["estado"] = "no_legible"
        return out
    out.update(formato=fmt, ancho=w, alto=h)
    ind = out["indicios"]
    es_jpeg = fmt in ("JPEG", "MPO")
    q = _calidad_jpeg(data) if es_jpeg else None
    out["calidad_jpeg_est"] = q
    ex = _exif(im)
    out["exif"] = ex

    lado = max(w, h)
    motivos = []
    if q is not None and q < JPEG_CALIDAD_MIN:
        motivos.append(f"calidad JPEG estimada {q:.0f} (< {JPEG_CALIDAD_MIN})")
    if 0 < lado < LADO_MIN:
        motivos.append(f"lado mayor de {lado} px (< {LADO_MIN})")
    if motivos:
        out["canal_mensajeria"] = True
        ind.append({"codigo": "REGRABADO_O_MENSAJERIA", "nivel": "aviso",
                    "texto": "El archivo parece regrabado o reenviado por mensajería (" + "; ".join(motivos) + "). "
                             "Esa recompresión borra buena parte de las huellas de edición: pida al remitente el "
                             "archivo original de la cámara."})
    sw = ex.get("software", "")
    if sw and _EDITORES.search(sw):
        ind.append({"codigo": "EDITOR_DECLARADO", "nivel": "aviso",
                    "texto": f"Los metadatos declaran que el archivo se guardó con un programa de edición ({sw}). "
                             "Revise con especial atención montos, fechas y datos del emisor."})
    elif sw and _MENSAJERIA.search(sw):
        ind.append({"codigo": "APP_MENSAJERIA", "nivel": "aviso",
                    "texto": f"Los metadatos indican una aplicación de mensajería o red social ({sw}): no es el "
                             "archivo original de la cámara."})
    fc, fm = ex.get("fecha_captura", ""), ex.get("fecha_modificacion", "")
    if fc and fm and fm > fc:
        ind.append({"codigo": "FECHA_MODIFICACION", "nivel": "info",
                    "texto": f"La fecha de modificación ({fm}) es posterior a la de captura ({fc}): el archivo se "
                             "volvió a guardar después de tomar la foto."})
    if es_jpeg and not (ex.get("fabricante") or ex.get("modelo")):
        ind.append({"codigo": "SIN_DATOS_DE_CAMARA", "nivel": "info",
                    "texto": "El archivo no conserva los datos de la cámara (EXIF). Es normal en capturas de "
                             "pantalla, descargas o archivos reenviados; un original de cámara suele traerlos."})
    if not es_jpeg:
        ind.append({"codigo": "SIN_HISTORIAL_JPEG", "nivel": "info",
                    "texto": f"Formato {fmt}: no conserva historial de compresión JPEG (típico de capturas de "
                             "pantalla o exportaciones). Se convierte a JPEG 95 para analizarlo."})
    if any(i["nivel"] == "aviso" for i in ind):
        out["estado"] = "aviso"
    return out
