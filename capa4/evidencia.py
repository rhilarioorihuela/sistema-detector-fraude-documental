# CAPA: 4 · Análisis (extra: figuras de evidencia; no cambia el veredicto)
"""Extras del producto sobre la salida de la Capa 4 (no cambian el veredicto).

* Figuras de evidencia para el revisor: original, superposición numerada, mapa de calor, máscara y
  recortes de las 8 primeras regiones.
* Métricas por imagen (IoU/F1) si se adjunta la máscara de la alteración real.
"""
from __future__ import annotations

import cv2
import numpy as np

from .errores import ErrorEntrada


def _png(arr: np.ndarray) -> bytes:
    ok, buf = cv2.imencode(".png", arr)
    if not ok:
        raise RuntimeError("No se pudo codificar la figura.")
    return buf.tobytes()


def _jpg(arr: np.ndarray, q=90) -> bytes:
    ok, buf = cv2.imencode(".jpg", arr, [cv2.IMWRITE_JPEG_QUALITY, q])
    return buf.tobytes()


def _reducir(arr: np.ndarray, lado=1600) -> np.ndarray:
    h, w = arr.shape[:2]
    f = lado / max(h, w)
    if f >= 1:
        return arr
    return cv2.resize(arr, (int(w * f), int(h * f)), interpolation=cv2.INTER_AREA)


def mascara_png(final: np.ndarray) -> bytes:
    return _png((final * 255).astype(np.uint8))


def leer_mascara(data: bytes, shape: tuple[int, int], reescalado: float | None) -> np.ndarray:
    m = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_GRAYSCALE)
    if m is None:
        raise ErrorEntrada("La máscara de referencia no es una imagen válida.")
    if m.shape != shape:
        if reescalado:  # la imagen se redujo en la entrada: la máscara se reduce igual
            m = cv2.resize(m, (shape[1], shape[0]), interpolation=cv2.INTER_NEAREST)
        else:
            raise ErrorEntrada(f"La máscara ({m.shape[1]}x{m.shape[0]}) no coincide con la imagen "
                               f"({shape[1]}x{shape[0]}). No se redimensiona automáticamente.")
    return m > 127 if m.max() > 1 else m > 0


def metricas_con_referencia(pred: np.ndarray, gt: np.ndarray, regions: list) -> dict:
    """IoU/F1 de la clase «alterado» para UNA imagen (misma regla que IoUMeter de capa4)."""
    p = pred.astype(bool); g = gt.astype(bool)
    tp = int((p & g).sum()); fp = int((p & ~g).sum()); fn = int((~p & g).sum()); tn = int((~p & ~g).sum())
    res = {"TP": tp, "FP": fp, "FN": fn, "TN": tn, "pixeles_referencia": int(g.sum()),
           "IoU": None, "F1": None, "precision": None, "recall": None, "region_principal_acierta": None,
           "referencia_vacia": not g.any()}
    if tp + fp + fn:
        res["IoU"] = tp / (tp + fp + fn)
        res["F1"] = 2 * tp / (2 * tp + fp + fn)
    elif not g.any():  # auténtico y sin marcas: acierto total
        res["IoU"] = 1.0; res["F1"] = 1.0
    res["precision"] = tp / (tp + fp) if tp + fp else None
    res["recall"] = tp / (tp + fn) if tp + fn else None
    if regions and g.any():
        x, y, w, h = regions[0]["bbox"]
        res["region_principal_acierta"] = bool(g[y:y + h, x:x + w].any())
    return res


def figuras(img_bgr, prob, final, regions, gt) -> dict:
    heat = cv2.applyColorMap(np.clip(prob * 255, 0, 255).astype(np.uint8), cv2.COLORMAP_INFERNO)
    overlay = img_bgr.copy()
    m = final.astype(bool)
    if m.any():
        tinta = np.zeros_like(overlay); tinta[:] = (40, 40, 214)  # rojo sello (BGR)
        overlay[m] = cv2.addWeighted(overlay, 0.45, tinta, 0.55, 0)[m]
    grosor = max(2, round(max(img_bgr.shape[:2]) / 700))
    for r in regions:
        x, y, w, h = r["bbox"]
        pad = grosor * 2
        cv2.rectangle(overlay, (max(0, x - pad), max(0, y - pad)), (x + w + pad, y + h + pad), (40, 40, 214), grosor)
        etiqueta = str(r["n"])
        fs = 0.5 * grosor
        (tw, th), _ = cv2.getTextSize(etiqueta, cv2.FONT_HERSHEY_SIMPLEX, fs, grosor)
        y0 = max(th + 6, y - pad)
        cv2.rectangle(overlay, (max(0, x - pad), y0 - th - 6), (max(0, x - pad) + tw + 8, y0), (40, 40, 214), -1)
        cv2.putText(overlay, etiqueta, (max(0, x - pad) + 4, y0 - 4), cv2.FONT_HERSHEY_SIMPLEX, fs, (255, 255, 255), grosor)
    out = {
        "original.jpg": _jpg(_reducir(img_bgr)),
        "superposicion.jpg": _jpg(_reducir(overlay)),
        "mapa_calor.jpg": _jpg(_reducir(heat)),
        "mascara.png": mascara_png(final),
    }
    for r in regions[:8]:
        x, y, w, h = r["bbox"]; mg = 32
        crop = img_bgr[max(0, y - mg): y + h + mg, max(0, x - mg): x + w + mg]
        out[f"region_{r['n']:02d}.jpg"] = _jpg(_reducir(crop, 700))
    if gt is not None:
        comp = np.full((*gt.shape, 3), 245, np.uint8)
        comp[final.astype(bool) & gt] = (90, 170, 0)
        comp[final.astype(bool) & ~gt] = (50, 50, 220)
        comp[~final.astype(bool) & gt] = (230, 90, 40)
        out["comparacion_referencia.png"] = _png(_reducir(comp))
    return out
