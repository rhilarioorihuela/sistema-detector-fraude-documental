# CAPA: 6 · Presentación (OCR y cuentas de apoyo al revisor)
"""Lectura del comprobante y verificaciones de apoyo al revisor (no cambian el veredicto del modelo).

Adaptado del sistema del equipo (sistema-computacion-artificial: lectura_texto.py, emisor.py, verificacion.py):

1. OCR (RapidOCR, CPU, ~2-3 s): cada línea con su caja en píxeles de la imagen analizada, para cruzarla con las
   regiones sospechosas.
2. Campos de una boleta/factura peruana: RUC, serie y número, fecha, productos, op. gravada, IGV y total.
3. Cuentas: que los productos sumen el total, que op. gravada + IGV = total y que el IGV sea el 18 %. Una boleta con
   el total, un precio o una línea cambiados deja de cuadrar aunque el detector no vea nada.
4. Qué dato hay bajo cada región («el TOTAL (600.13)», «el importe de BROCHA 3PULG»…).
5. Consulta al emisor SIMULADA: compara RUC, serie, fecha y total con un registro local de ventas
   (datos/registro_emisor.json). En producción sería la consulta de validez de comprobantes de SUNAT.
6. Vistas forenses clásicas: nivel de error (ELA) y ruido local.

El OCR también se equivoca (un 0 por una O, un punto perdido): el revisor debe confirmar los números en la imagen.
"""
from __future__ import annotations

import io
import json
import logging
import os
import re
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from ..config import DATOS, RAIZ

log = logging.getLogger("forensedoc.lectura")

MOTOR_OCR = "RapidOCR (onnxruntime, CPU)"
TOLERANCIA = 0.05          # soles: redondeos de la caja registradora
IGV = 0.18


def _registro_por_defecto() -> Path:
    """datos/registro_emisor.json si existe; si no, el de las boletas de demostración (demo/)."""
    propio = DATOS / "registro_emisor.json"
    return propio if propio.is_file() else RAIZ / "demo" / "registro_emisor.json"


REGISTRO_EMISOR = Path(os.environ.get("FORENSEDOC_EMISOR_REGISTRO") or _registro_por_defecto())
OCR_HILOS = int(os.environ.get("FORENSEDOC_OCR_HILOS", "4"))
OCR_ACTIVO = os.environ.get("FORENSEDOC_OCR", "1") != "0"

_ocr = None
_cerrojo = threading.Lock()


def ocr_disponible() -> bool:
    if not OCR_ACTIVO:
        return False
    try:
        import rapidocr_onnxruntime  # noqa: F401
        return True
    except Exception:
        return False


def _motor_ocr():
    global _ocr
    with _cerrojo:
        if _ocr is None:
            from rapidocr_onnxruntime import RapidOCR
            _ocr = RapidOCR(intra_op_num_threads=OCR_HILOS, inter_op_num_threads=1)
    return _ocr


def leer_lineas(jpeg: bytes) -> list[dict]:
    """Líneas de texto: [{texto, caja [x, y, w, h], conf}]."""
    resultado, _ = _motor_ocr()(jpeg, use_cls=False)
    lineas = []
    for caja, texto, conf in resultado or []:
        xs, ys = [p[0] for p in caja], [p[1] for p in caja]
        x0, y0 = int(min(xs)), int(min(ys))
        lineas.append({"texto": str(texto).strip(), "caja": [x0, y0, int(max(xs)) - x0, int(max(ys)) - y0],
                       "conf": round(float(conf), 3)})
    return lineas


# ---------------------------------------------------------------- campos
def _monto(texto: str) -> float | None:
    m = re.fullmatch(r"(?:S/\.?)?(\d{1,6})[.,](\d{2})", texto.replace(" ", ""))
    return float(f"{m[1]}.{m[2]}") if m else None


def _union(cajas):
    x0 = min(c[0] for c in cajas); y0 = min(c[1] for c in cajas)
    x1 = max(c[0] + c[2] for c in cajas); y1 = max(c[1] + c[3] for c in cajas)
    return [x0, y0, x1 - x0, y1 - y0]


def filas(lineas: list[dict]) -> list[list[dict]]:
    """Agrupa las líneas del OCR en renglones de la boleta, de izquierda a derecha."""
    grupos = []
    for ln in sorted(lineas, key=lambda l: l["caja"][1] + l["caja"][3] / 2):
        cy, h = ln["caja"][1] + ln["caja"][3] / 2, ln["caja"][3]
        for g in grupos:
            if abs(g["cy"] - cy) < 0.6 * min(g["h"], h):
                g["lineas"].append(ln)
                break
        else:
            grupos.append({"cy": cy, "h": h, "lineas": [ln]})
    return [sorted(g["lineas"], key=lambda l: l["caja"][0]) for g in grupos]


def campos(lineas: list[dict]) -> dict:
    """Campos del comprobante. Cada uno: {valor, caja}. Faltan los que no se pudieron leer."""
    c: dict = {}
    for ln in lineas:
        t = ln["texto"].replace(" ", "").upper()
        if "ruc" not in c and (m := re.search(r"RUC:?(\d{11})", t)):
            c["ruc"] = {"valor": m[1], "caja": ln["caja"]}
        if "serie" not in c and (m := re.search(r"\b([BFE][A-Z0-9]{3})-(\d{1,8})\b", t)):
            c["serie"] = {"valor": f"{m[1]}-{m[2].zfill(8)}", "caja": ln["caja"]}
        if "fecha" not in c and (m := re.search(r"(\d{2})/(\d{2})/(\d{4})", t)):
            c["fecha"] = {"valor": f"{m[1]}/{m[2]}/{m[3]}", "caja": ln["caja"]}
    fs = filas(lineas)
    textos = [" ".join(l["texto"] for l in f).upper() for f in fs]
    cabecera = next((i for i, t in enumerate(textos) if "DESCRIPCION" in t.replace("Ó", "O") or "IMPORTE" in t), None)
    fin = None
    for i, (f, t) in enumerate(zip(fs, textos, strict=True)):
        monto = _monto(f[-1]["texto"])
        clave = "gravada" if "GRAVADA" in t else "igv" if "IGV" in t else \
                "total" if re.search(r"(?<!SUB)TOTAL", t.replace(" ", "")) else None
        if clave and monto is not None and clave not in c:
            c[clave] = {"valor": monto, "caja": f[-1]["caja"]}
            fin = i if fin is None else min(fin, i)
    if cabecera is not None:
        items = []
        for f in fs[cabecera + 1:fin if fin is not None else len(fs)]:
            importe = _monto(f[-1]["texto"])
            if importe is None or len(f) < 2:
                continue
            item = {"importe": importe, "caja_importe": f[-1]["caja"], "caja": _union([l["caja"] for l in f])}
            resto = f[:-1]
            if re.fullmatch(r"\d{1,3}", resto[0]["texto"]):
                item["cantidad"] = int(resto[0]["texto"]); item["caja_cantidad"] = resto[0]["caja"]
                resto = resto[1:]
            item["descripcion"] = " ".join(l["texto"] for l in resto) or "(sin descripción)"
            items.append(item)
        if items:
            c["items"] = items
    return c


def cuentas(c: dict) -> list[dict]:
    """Reglas aritméticas del comprobante: [{regla, ok, texto}]. Solo las que se pudieron leer."""
    reglas = []
    total = (c.get("total") or {}).get("valor"); grav = (c.get("gravada") or {}).get("valor")
    igv = (c.get("igv") or {}).get("valor"); items = c.get("items")
    if items and total is not None:
        suma = round(sum(i["importe"] for i in items), 2)
        reglas.append({"regla": "suma_items", "ok": abs(suma - total) <= TOLERANCIA,
                       "texto": f"Los {len(items)} productos suman S/ {suma:.2f} y el total dice S/ {total:.2f}."})
    if grav is not None and igv is not None and total is not None:
        s = round(grav + igv, 2)
        reglas.append({"regla": "gravada_mas_igv", "ok": abs(s - total) <= TOLERANCIA,
                       "texto": f"Op. gravada S/ {grav:.2f} + IGV S/ {igv:.2f} = S/ {s:.2f}, y el total dice S/ {total:.2f}."})
    if grav is not None and igv is not None:
        esperado = round(grav * IGV, 2)
        reglas.append({"regla": "igv_18", "ok": abs(esperado - igv) <= max(TOLERANCIA, 0.01 * igv),
                       "texto": f"El IGV debería ser el 18 % de la op. gravada (S/ {esperado:.2f}) y dice S/ {igv:.2f}."})
    return reglas


def _solape(a, b) -> float:
    """Intersección sobre el área menor: 1 si una caja contiene a la otra."""
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    menor = min(a[2] * a[3], b[2] * b[3])
    return ix * iy / menor if menor else 0.0


def campos_en(bbox, c: dict) -> list[str]:
    """Datos del comprobante que caen bajo la región, del más importante al menos."""
    nombres = []
    for clave, nombre in (("total", "el TOTAL"), ("igv", "el IGV"), ("gravada", "la op. gravada"),
                          ("fecha", "la FECHA"), ("serie", "la serie y número"), ("ruc", "el RUC")):
        if clave in c and _solape(bbox, c[clave]["caja"]) >= 0.3:
            v = c[clave]["valor"]
            nombres.append(f"{nombre} ({v:.2f})" if isinstance(v, float) else f"{nombre} ({v})")
    for it in c.get("items", []):
        partes = [n for n, k in (("cantidad", "caja_cantidad"), ("importe", "caja_importe"))
                  if k in it and _solape(bbox, it[k]) >= 0.3]
        desc = it["descripcion"]
        if _solape(bbox, it["caja"]) >= 0.6 and len(partes) == 2:
            nombres.append(f"la línea «{desc}» completa")
        elif "importe" in partes:
            nombres.append(f"el importe de {desc} ({it['importe']:.2f})")
        elif "cantidad" in partes:
            nombres.append(f"la cantidad de {desc} ({it['cantidad']})")
        elif _solape(bbox, it["caja"]) >= 0.3:
            nombres.append(f"la descripción «{desc}»")
    return nombres


# ---------------------------------------------------------------- emisor (simulado)
def consultar_emisor(c: dict) -> dict | None:
    """Compara RUC, serie, fecha y total leídos con el registro de ventas del emisor (SIMULADO)."""
    if not REGISTRO_EMISOR.is_file():
        return None
    try:
        registro = json.loads(REGISTRO_EMISOR.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    ruc = (c.get("ruc") or {}).get("valor"); serie = (c.get("serie") or {}).get("valor")
    base = {"modo": "SIMULADO"}
    if not ruc or not serie:
        return {**base, "consultado": False, "texto": "No se leyó el RUC o la serie y número: no se pudo consultar al emisor."}
    emisor = registro.get(ruc)
    if emisor is None:
        return {**base, "consultado": False, "ruc": ruc, "serie": serie,
                "texto": f"El RUC {ruc} no está en el registro simulado: no se pudo consultar."}
    nombre = emisor.get("nombre", ruc)
    emitido = emisor.get("comprobantes", {}).get(serie)
    if emitido is None:
        return {**base, "consultado": True, "encontrado": False, "ruc": ruc, "serie": serie, "emisor": nombre,
                "coincide": False, "texto": f"{nombre} no tiene registrado el comprobante {serie}."}
    dif = []
    fecha = (c.get("fecha") or {}).get("valor"); total = (c.get("total") or {}).get("valor")
    if fecha and fecha != emitido["fecha"]:
        dif.append({"campo": "fecha", "comprobante": fecha, "emisor": emitido["fecha"]})
    if total is not None and abs(total - emitido["total"]) > 0.009:
        dif.append({"campo": "total", "comprobante": f"{total:.2f}", "emisor": f"{emitido['total']:.2f}"})
    if dif:
        sol = lambda d, k: ("S/ " if d["campo"] == "total" else "") + d[k]  # noqa: E731
        texto = (f"{nombre} registró el comprobante {serie} con " + " y ".join(f"{d['campo']} {sol(d, 'emisor')}" for d in dif)
                 + ", pero la imagen dice " + " y ".join(sol(d, "comprobante") for d in dif) + ".")
    else:
        texto = f"{nombre} registró el comprobante {serie} con la misma fecha y el mismo total."
    return {**base, "consultado": True, "encontrado": True, "ruc": ruc, "serie": serie, "emisor": nombre,
            "registrado": emitido, "coincide": not dif, "diferencias": dif, "texto": texto}


# ---------------------------------------------------------------- vistas forenses
def _png(a: np.ndarray) -> bytes:
    b = io.BytesIO()
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(b, "PNG", optimize=True)
    return b.getvalue()


def mapa_ela(img: Image.Image, calidad: int = 90) -> bytes:
    """Nivel de error: se recomprime en JPEG 90 y se muestra cuánto cambia cada píxel."""
    img = img.convert("RGB")
    b = io.BytesIO(); img.save(b, "JPEG", quality=calidad)
    dif = np.abs(np.asarray(img, np.int16) - np.asarray(Image.open(b).convert("RGB"), np.int16)).max(axis=2)
    escala = max(float(np.percentile(dif, 99.5)), 3.0)
    return _png(dif / escala * 255)


def mapa_ruido(img: Image.Image, lado: int = 8) -> bytes:
    """Ruido de cámara por bloque de 8x8: un parche tapado con un editor queda más liso (oscuro)."""
    g = img.convert("L")
    r = np.clip(np.asarray(g, np.float32) - np.asarray(g.filter(ImageFilter.MedianFilter(3)), np.float32), -12, 12)
    H, W = r.shape
    h, w = -(-H // lado) * lado, -(-W // lado) * lado
    r = np.pad(r, ((0, h - H), (0, w - W)), mode="reflect")
    bloques = r.reshape(h // lado, lado, w // lado, lado).std(axis=(1, 3))
    tipico = float(np.median(bloques)) or 1.0
    m = np.clip(bloques / (2 * tipico), 0, 1) * 255
    return _png(np.kron(m, np.ones((lado, lado)))[:H, :W])


def _reducir(img: Image.Image, lado: int = 1600) -> Image.Image:
    f = lado / max(img.size)
    return img.resize((round(img.width * f), round(img.height * f)), Image.Resampling.BILINEAR) if f < 1 else img


# ---------------------------------------------------------------- proceso completo
def analizar_comprobante(entrada: bytes, res: dict) -> tuple[dict, dict[str, bytes]]:
    """(lectura, imágenes extra). Nunca lanza: una boleta ilegible devuelve el error en la lectura."""
    t = time.perf_counter()
    imagenes: dict[str, bytes] = {}
    salida: dict = {"ocr_disponible": ocr_disponible(), "motor": MOTOR_OCR}
    try:
        img = ImageOps.exif_transpose(Image.open(io.BytesIO(entrada))).convert("RGB")
    except Exception as exc:  # noqa: BLE001
        salida["error"] = f"No se pudo abrir la imagen: {exc}"
        return salida, imagenes
    ancho, alto = int(res.get("ancho") or img.width), int(res.get("alto") or img.height)
    es_jpeg = entrada[:2] == b"\xff\xd8"
    if img.size != (ancho, alto):  # coordenadas iguales a las del análisis
        img = img.resize((ancho, alto), Image.Resampling.LANCZOS)
    try:
        if es_jpeg and not (res.get("preproceso") or {}).get("reescalado"):
            imagenes["ela.png"] = mapa_ela(_reducir(img))
        imagenes["ruido.png"] = mapa_ruido(_reducir(img))
    except Exception:  # noqa: BLE001
        log.exception("no se pudieron calcular las vistas ELA/ruido")
    if not salida["ocr_disponible"]:
        salida["error"] = "El lector de texto (RapidOCR) no está instalado en este servidor."
        return salida, imagenes
    try:
        b = io.BytesIO(); img.save(b, "JPEG", quality=95)
        lineas = leer_lineas(b.getvalue())
        c = campos(lineas)
        salida.update(lineas=lineas, campos=c, cuentas=cuentas(c), emisor=consultar_emisor(c),
                      regiones=[{"n": g["n"], "datos": campos_en(g["bbox"], c)} for g in res.get("regions", [])])
    except Exception as exc:  # noqa: BLE001
        log.exception("fallo del OCR")
        salida["error"] = f"No se pudo leer el texto: {exc}"
    salida["segundos"] = round(time.perf_counter() - t, 2)
    return salida, imagenes


def alertas(lectura: dict | None) -> list[str]:
    """Hallazgos de la lectura que el revisor debe mirar (cuentas que no cuadran, emisor que no coincide)."""
    if not lectura:
        return []
    out = [f"Las cuentas no cuadran: {x['texto']}" for x in lectura.get("cuentas") or [] if not x["ok"]]
    e = lectura.get("emisor") or {}
    if e.get("consultado") and not e.get("coincide", True):
        out.append(f"Consulta al emisor (simulada): {e['texto']}")
    return out
