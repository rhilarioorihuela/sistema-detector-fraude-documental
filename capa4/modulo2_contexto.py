# CAPA: 4 · Análisis · paso 6 · módulo 2 (contexto)
"""Paso 6 · módulo 2 (comparación contextual, fusión tardía).

Compara cada región que marcó la red con las regiones de texto vecinas parecidas (altura, fondo) y
obtiene `ctx` en [0, 1]. Va DESPUÉS de la red y sobre sus regiones, nunca como canal de entrada
(la fusión temprana restó IoU en DocTamper). Modos:
  * rescore (defecto): score = (1 - α)·ffdn + α·ctx; reordena regiones, la máscara queda intacta;
  * filter: elimina regiones con ctx < zcut (baja la FPR documental a costa de IoU);
  * none: sin contexto.
El orden importa: el contexto excluye de su norma las regiones que marcó la red (pasos 4-5).
Copiado de core_modules.py del paquete capa4 v1 sin cambios de lógica.
"""
from __future__ import annotations

import cv2
import numpy as np

from .modulo1_captura import bag_residual


def text_regions(rgb, min_area=40, dilate=(9, 3)):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 25, 15)
    k = cv2.getStructuringElement(cv2.MORPH_RECT, dilate)
    bw = cv2.dilate(bw, k, iterations=1)
    n, labels, stats, _ = cv2.connectedComponentsWithStats(bw, connectivity=8)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= min_area]
    lut = np.zeros(n, labels.dtype); lut[keep] = np.arange(1, len(keep) + 1)
    relabel = lut[labels]
    bboxes = [(int(x), int(y), int(w), int(h), int(a)) for x, y, w, h, a in stats[keep]] if keep else []
    return relabel, len(keep), bboxes


def region_indicators(rgb, dct, labels, n, bboxes):
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32)
    resid = gray - cv2.GaussianBlur(gray, (0, 0), 1.0)
    ink = (cv2.adaptiveThreshold(gray.astype(np.uint8), 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY_INV, 25, 15) > 0)
    H, W = gray.shape
    uv = (np.arange(H)[:, None] % 8) + (np.arange(W)[None, :] % 8)
    hf_mask = uv >= 6
    ac_mask = uv > 0
    feats = np.zeros((n, 7), np.float32)
    for r in range(1, n + 1):
        x, y, w, h, a = bboxes[r - 1]
        pad = 8
        y0, y1 = max(0, y - pad), min(H, y + h + pad); x0, x1 = max(0, x - pad), min(W, x + w + pad)
        sl = (slice(y0, y1), slice(x0, x1))
        reg = labels[sl] == r
        d = dct[sl].astype(np.float32)
        hf = d[hf_mask[sl]]; ac = d[ac_mask[sl]]
        g = gray[sl]
        ink_r = ink[sl] & reg
        bg_r = (~ink[sl]) & reg
        per = cv2.countNonZero(cv2.Canny((ink_r * 255).astype(np.uint8), 50, 150))
        feats[r - 1] = [
            hf.mean() if hf.size else 0,
            (ac == 0).mean() if ac.size else 0,
            resid[sl][reg].std() if reg.any() else 0,
            bag_residual(g) if min(g.shape) >= 16 else 1.0,
            g[ink_r].mean() if ink_r.any() else g.mean(),
            g[bg_r].mean() if bg_r.any() else g.mean(),
            ink_r.sum() / (per + 1e-6),
        ]
    return feats


def contextual_anomaly(feats, bboxes, k_context=12, min_context=5, exclude=None):
    n = feats.shape[0]
    if n == 0:
        return np.zeros(0, np.float32)
    hgt = np.array([b[3] for b in bboxes], np.float32)
    bg = feats[:, 5]
    ctx_key = np.stack([hgt / (hgt.std() + 1e-6), bg / (bg.std() + 1e-6)], 1)
    scores = np.zeros(n, np.float32)
    excl = np.zeros(n, bool)
    if exclude is not None and len(exclude):
        excl[np.asarray(exclude, int)] = True
    for i in range(n):
        d = np.linalg.norm(ctx_key - ctx_key[i], axis=1); d[i] = np.inf; d[excl] = np.inf
        idx = np.argsort(d)[:k_context]
        idx = idx[np.isfinite(d[idx])]
        if idx.size < min_context:
            idx = np.array([j for j in range(n) if j != i and not excl[j]])
        if idx.size == 0:
            continue
        ref = feats[idx]
        med = np.median(ref, 0)
        mad = np.median(np.abs(ref - med), 0) * 1.4826 + 1e-6
        z = np.abs(feats[i] - med) / mad
        scores[i] = float(np.median(z[:4]) * 0.7 + np.median(z[4:]) * 0.3)
    return scores


def context_for_predictions(rgb, dct, pred, min_area=16, k_context=12):
    labels_txt, n_txt, bboxes = text_regions(rgb)
    n_pred, lab_pred, stats, _ = cv2.connectedComponentsWithStats(pred.astype(np.uint8), connectivity=8)
    regs = []
    if n_txt == 0:
        for r in range(1, n_pred):
            x, y, w, h, a = stats[r]
            if a >= min_area:
                regs.append({"id": r, "bbox": [int(x), int(y), int(w), int(h)], "area": int(a), "ctx": 0.0})
        return lab_pred, regs, False
    feats = region_indicators(rgb, dct, labels_txt, n_txt, bboxes)
    touched = set(np.unique(labels_txt[pred > 0]).tolist()) - {0}
    exclude = np.array(sorted(i - 1 for i in touched), dtype=int)
    scores = contextual_anomaly(feats, bboxes, k_context=k_context, exclude=exclude)
    s01 = np.clip(scores / 6.0, 0, 1)
    for r in range(1, n_pred):
        x, y, w, h, a = stats[r]
        if a < min_area:
            continue
        comp = lab_pred == r
        ids = [i for i in np.unique(labels_txt[comp]).tolist() if i > 0]
        ctx = float(np.mean([s01[i - 1] for i in ids])) if ids else 0.0
        regs.append({"id": r, "bbox": [int(x), int(y), int(w), int(h)], "area": int(a), "ctx": ctx})
    return lab_pred, regs, True


def apply_late_fusion(prob, pred, lab_pred, regs, mode="rescore", alpha=0.5, zcut=0.1):
    out = pred.copy()
    regions = []
    for r in regs:
        comp = lab_pred == r["id"]
        p = float(prob[comp].mean()) if comp.any() else 0.0
        s = (1 - alpha) * p + alpha * r["ctx"] if mode == "rescore" else p
        if mode == "filter" and r["ctx"] < zcut:
            out[comp] = 0
            continue
        regions.append({"bbox": r["bbox"], "area": int(comp.sum()), "score": float(s), "ffdn": p, "ctx": float(r["ctx"])})
    regions.sort(key=lambda d: -d["score"])
    return out, regions


def aplicar_contexto(rgb, dq, prob, pred, regiones_red: list, op, *, min_area: int, k_context: int):
    """(máscara final, regiones con ffdn/ctx/score, datos del módulo para el JSON)."""
    info = {"fusion": "late", "mode": op.modo_contexto,
            "alpha": op.alpha if op.modo_contexto == "rescore" else None,
            "zcut": op.zcut if op.modo_contexto == "filter" else None,
            "max_region_ctx": None, "regiones_de_texto": None}
    if op.modo_contexto == "none" or not regiones_red:
        return pred, [dict(r, ffdn=r["score"], ctx=None) for r in regiones_red], info
    lab, regs, hay_texto = context_for_predictions(rgb, dq, pred, min_area=min_area, k_context=k_context)
    final, regions = apply_late_fusion(prob, pred, lab, regs, mode=op.modo_contexto, alpha=op.alpha, zcut=op.zcut)
    info.update(max_region_ctx=max([r["ctx"] for r in regs], default=0.0), regiones_de_texto=hay_texto)
    return final, regions, info
