# CAPA: 4 · Análisis (extra: niveles internos para el informe)
"""Extra del producto · inspección de los niveles internos de la Capa 4, para el informe de auditoría.

Reúne, con lo que el análisis YA calculó (no repite la inferencia ni cambia el veredicto), lo que la
herramienta de inspección del equipo (capa4_compat/capa4_inspeccion.py) mostraba nivel por nivel:

  4.1 condiciones de captura (bordes, residuo al recomprimir, luminancia, nitidez, ruido, rejilla 8x8…)
  4.2 entradas de FFDN (mosaico RGB, luminancia, magnitud DCT, DCT cuantizada 0-20, tabla QT, histograma)
  4.3 recorrido en mosaicos y mapa de anomalía contextual (z)
  4.4 salida: mapa de probabilidad, máscara cruda, máscara final y tabla de regiones ampliada
  4.5 resumen de la inferencia

Las figuras se reducen a 900 px de lado mayor solo para mostrarlas y se guardan con el prefijo «n_».
"""
from __future__ import annotations

import cv2
import numpy as np

from . import modulo2_contexto
from .modulo3_detector import MEAN, STD
from .paso2_decodificacion import dct_coefs_from_jpeg_bytes, decode_jpeg

MAX_FIG = 900


def _reducir(img: np.ndarray, interp=cv2.INTER_AREA) -> np.ndarray:
    h, w = img.shape[:2]
    f = min(1.0, MAX_FIG / max(h, w))
    return img if f >= 1 else cv2.resize(img, (max(1, round(w * f)), max(1, round(h * f))), interpolation=interp)


def _png(arr: np.ndarray) -> bytes:
    return cv2.imencode(".png", arr)[1].tobytes()


def _jpg_rgb(rgb: np.ndarray) -> bytes:
    return cv2.imencode(".jpg", cv2.cvtColor(_reducir(rgb), cv2.COLOR_RGB2BGR), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes()


def _gris(img: np.ndarray, interp=cv2.INTER_AREA) -> bytes:
    return _png(_reducir(np.clip(img, 0, 255).astype(np.uint8), interp))


def _color(valores: np.ndarray, vmin: float, vmax: float, mapa=cv2.COLORMAP_MAGMA, nan_gris=False,
           interp=cv2.INTER_AREA) -> bytes:
    v = (np.nan_to_num(valores, nan=vmin) - vmin) / max(vmax - vmin, 1e-9)
    bgr = cv2.applyColorMap((np.clip(v, 0, 1) * 255).astype(np.uint8), mapa)
    if nan_gris:
        bgr[np.isnan(valores)] = (221, 221, 221)
    return _png(_reducir(bgr, interp))


def _histograma(norm: np.ndarray) -> bytes:
    """Histograma de los tres canales RGB normalizados (lo que recibe la red), dibujado sin matplotlib."""
    W, H, m = 460, 250, 34
    img = np.full((H, W, 3), 255, np.uint8)
    lo, hi, bins = -2.2, 2.7, 60
    cuentas = [np.histogram(norm[..., c].ravel(), bins=bins, range=(lo, hi))[0] for c in range(3)]
    top = max(1, max(int(x.max()) for x in cuentas))
    cv2.line(img, (m, H - m), (W - 10, H - m), (90, 90, 90), 1)
    cv2.line(img, (m, 10), (m, H - m), (90, 90, 90), 1)
    for c, color in enumerate(((46, 38, 194), (87, 122, 61), (138, 93, 47))):  # BGR de R, G, B
        pts = [(int(m + (W - 10 - m) * (i + 0.5) / bins), int(H - m - (H - m - 12) * cuentas[c][i] / top)) for i in range(bins)]
        cv2.polylines(img, [np.array(pts, np.int32)], False, color, 2, cv2.LINE_AA)
    for v in (-2, -1, 0, 1, 2):
        x = int(m + (W - 10 - m) * (v - lo) / (hi - lo))
        cv2.line(img, (x, H - m), (x, H - m + 4), (90, 90, 90), 1)
        cv2.putText(img, str(v), (x - 6, H - m + 18), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (60, 60, 60), 1, cv2.LINE_AA)
    for k, (n, color) in enumerate((("R", (46, 38, 194)), ("G", (87, 122, 61)), ("B", (138, 93, 47)))):
        cv2.putText(img, n, (m + 12 + 22 * k, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
    cv2.putText(img, "valor normalizado", (W // 2 - 60, H - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (60, 60, 60), 1, cv2.LINE_AA)
    return _png(img)


def _mosaicos(Hp: int, Wp: int, tile: int, overlap: int, max_side: int):
    """Las mismas ventanas que recorre modulo3_detector.ffdn_logits_tiled."""
    if max(Hp, Wp) <= max_side:
        return [(0, 0, Wp, Hp)], f"imagen completa en una sola pasada (lado mayor {max(Hp, Wp)} ≤ {max_side} px)"
    paso = tile - overlap
    ys = sorted(set(list(range(0, max(1, Hp - tile + 1), paso)) + [max(0, Hp - tile)]))
    xs = sorted(set(list(range(0, max(1, Wp - tile + 1), paso)) + [max(0, Wp - tile)]))
    return ([(x, y, min(Wp, x + tile) - x, min(Hp, y + tile) - y) for y in ys for x in xs],
            f"promedio de logits donde las ventanas se solapan ({overlap} px)")


def _metricas(pred: np.ndarray, ref: np.ndarray) -> dict:
    tp = int((pred & ref).sum()); fp = int((pred & ~ref).sum()); fn = int((~pred & ref).sum())
    p = tp / (tp + fp) if tp + fp else 0.0; r = tp / (tp + fn) if tp + fn else 0.0
    return {"TP": tp, "FP": fp, "FN": fn, "precision": p, "recall": r,
            "F1": 2 * p * r / (p + r) if p + r else 0.0, "IoU": tp / (tp + fp + fn) if tp + fp + fn else 0.0,
            "falsa_area_pct": 100.0 * fp / pred.size}


def inspeccionar(jpeg: bytes, dec, cap: dict, prob: np.ndarray, pred: np.ndarray, final: np.ndarray, regiones: list,
                 gt, *, thr_pix: float, op, cfg, tile_usado: int) -> tuple[dict, dict[str, bytes]]:
    """(datos para el JSON, figuras «n_*»). Nunca cambia el veredicto."""
    H, W = dec.alto, dec.ancho
    Hp, Wp = dec.rgb_pad.shape[:2]
    rgb, fig = dec.rgb, {}

    # 4.1 captura
    gris = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bordes = cv2.Canny(gris, 80, 160)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    re95 = decode_jpeg(cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])[1].tobytes())
    residuo95 = np.abs(bgr.astype(np.int16) - re95.astype(np.int16)).mean(2)
    captura = {
        "megapixeles": round(W * H / 1e6, 3), "bytes": len(jpeg),
        "qt_procedencia": "leída del archivo (coeficientes reales)" if dec.dct_real else "estimada desde los marcadores (DCT aproximada)",
        "qt_min": int(np.asarray(dec.qt).min()), "qt_max": int(np.asarray(dec.qt).max()),
        "qt": np.asarray(dec.qt).astype(int).tolist(),
        "luminancia_media": float(gris.mean()), "contraste_desviacion": float(gris.std()),
        "residuo_mediana_absoluto": float(np.median(np.abs(gris.astype(np.int16) - cv2.medianBlur(gris, 3).astype(np.int16)))),
        "residuo_JPEG95_medio": float(residuo95.mean()), "fraccion_bordes": float((bordes > 0).mean()),
    }
    fig["n_captura_bordes.png"] = _gris(bordes)
    fig["n_captura_residuo95.png"] = _gris(residuo95 * 15)

    # 4.2 entradas de FFDN (primer mosaico)
    mosaicos, union = _mosaicos(Hp, Wp, tile_usado, cfg.overlap, cfg.max_side)
    x0, y0, w0, h0 = mosaicos[0]
    m_rgb = dec.rgb_pad[y0:y0 + h0, x0:x0 + w0]
    coef, qt_arch, _ = dct_coefs_from_jpeg_bytes(jpeg)
    ch, cw = coef.shape[:2]
    deq = np.zeros((Hp, Wp), np.float64)
    hh, ww = min(Hp, ch), min(Wp, cw)
    deq[:hh, :ww] = (np.abs(coef.astype(np.float64)) * np.tile(np.asarray(qt_arch, np.float64).reshape(8, 8),
                                                                (ch // 8, cw // 8)))[:hh, :ww]
    dlog = np.log1p(deq)[y0:y0 + h0, x0:x0 + w0]
    norm = (m_rgb.astype(np.float32) / 255.0 - MEAN) / STD
    fig["n_entrada_mosaico.jpg"] = _jpg_rgb(m_rgb)
    fig["n_entrada_luminancia.png"] = _gris(cv2.cvtColor(m_rgb, cv2.COLOR_RGB2GRAY))
    fig["n_entrada_dct_log.png"] = _color(dlog, 0, max(float(dlog.max()), 1e-6), cv2.COLORMAP_MAGMA, interp=cv2.INTER_NEAREST)
    fig["n_entrada_dct_cuant.png"] = _color(dec.dq[y0:y0 + h0, x0:x0 + w0].astype(np.float32), 0, 20, cv2.COLORMAP_VIRIDIS,
                                            interp=cv2.INTER_NEAREST)
    fig["n_entrada_histograma.png"] = _histograma(norm)

    # 4.3 mosaicos y contexto z
    rejilla = dec.rgb_pad.copy()
    g = max(2, round(max(Hp, Wp) / 400))
    for i, (x, y, w, h) in enumerate(mosaicos, 1):
        cv2.rectangle(rejilla, (x, y), (x + w - 1, y + h - 1), (47, 93, 138), g)
        cv2.putText(rejilla, str(i), (x + 10, y + 16 * g), cv2.FONT_HERSHEY_SIMPLEX, 0.5 * g, (47, 93, 138), g, cv2.LINE_AA)
    fig["n_mosaicos.jpg"] = _jpg_rgb(rejilla)
    dq = dec.dq[:H, :W]
    labels_txt, n_txt, bboxes = modulo2_contexto.text_regions(rgb)
    mapa_ctx = np.full((H, W), np.nan, np.float32)
    if n_txt:
        feats = modulo2_contexto.region_indicators(rgb, dq, labels_txt, n_txt, bboxes)
        tocadas = set(np.unique(labels_txt[pred > 0]).tolist()) - {0}
        z = modulo2_contexto.contextual_anomaly(feats, bboxes, k_context=cfg.k_context,
                                                exclude=np.array(sorted(i - 1 for i in tocadas), dtype=int))
        mapa_ctx = np.concatenate([[np.nan], z]).astype(np.float32)[labels_txt]
    fig["n_contexto_z.png"] = _color(mapa_ctx, 0, 6, cv2.COLORMAP_MAGMA, nan_gris=True, interp=cv2.INTER_NEAREST)

    # 4.4 salida
    cruda = prob > thr_pix
    n_crudos = cv2.connectedComponentsWithStats(cruda.astype(np.uint8), connectivity=8)[0] - 1
    fig["n_mapa_probabilidad.png"] = _color(prob, 0, 1, cv2.COLORMAP_MAGMA)
    fig["n_mascara_cruda.png"] = _gris(cruda.astype(np.uint8) * 255, cv2.INTER_NEAREST)
    fig["n_mascara_final.png"] = _gris((final > 0).astype(np.uint8) * 255, cv2.INTER_NEAREST)
    tabla = []
    for r in regiones:
        x, y, w, h = r["bbox"]
        zona = pred[y:y + h, x:x + w] > 0
        p = prob[y:y + h, x:x + w][zona] if zona.any() else prob[y:y + h, x:x + w].ravel()
        zc = mapa_ctx[y:y + h, x:x + w][zona] if zona.any() else np.array([])
        zc = zc[~np.isnan(zc)]
        tabla.append({"n": r["n"], "p_media": float(p.mean()), "p_max": float(p.max()),
                      "z_mediana": float(np.median(zc)) if zc.size else None, "px_contexto": int(zc.size)})

    metricas = None
    if gt is not None:
        ref = gt.astype(bool)
        metricas = [{"mascara": "cruda (probabilidad > umbral de píxel)", **_metricas(cruda, ref)},
                    {"mascara": "final (regiones ≥ área mínima, tras el contexto)", **_metricas(final > 0, ref)}]
        fig["n_referencia.png"] = _gris(ref.astype(np.uint8) * 255, cv2.INTER_NEAREST)

    datos = {
        "captura": captura, "regiones": tabla, "metricas": metricas,
        "resumen": {
            "ancho_con_relleno": Wp, "alto_con_relleno": Hp, "mosaicos": len(mosaicos),
            "lado_mosaico": tile_usado if len(mosaicos) > 1 else max(Hp, Wp),
            "solape": cfg.overlap if len(mosaicos) > 1 else 0, "lado_max_sin_mosaicos": cfg.max_side, "union": union,
            "pixeles_marcados_crudos": int(cruda.sum()), "area_marcada_cruda_pct": 100.0 * float(cruda.mean()),
            "componentes_crudos": int(n_crudos), "pixeles_marcados_finales": int((final > 0).sum()),
            "area_final_pct": 100.0 * float((final > 0).mean()), "area_minima": cfg.min_area,
            "regiones_texto": int(n_txt), "contexto_cobertura_pct": 100.0 * float((~np.isnan(mapa_ctx)).mean()),
            "contexto_modifica_mascara": bool(((final > 0) != (pred > 0)).any()),
            "modo_contexto": op.modo_contexto,
        },
    }
    return datos, fig
