# CAPA: 4 · Análisis · paso 5 (regiones)
"""Paso 5 · regiones: probabilidad -> máscara (umbral de píxel calibrado) y componentes conexas >= 16 px.

Cada región lleva `score` = probabilidad media de la red dentro de ella (en la salida, `ffdn`).
Sin regiones, doc_score = 0 y la decisión es SIN_EVIDENCIA.
"""
from __future__ import annotations

import cv2
import numpy as np


def region_verdict(prob, thr, min_area=16):
    pred = (prob > thr).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(pred, connectivity=8)
    regions = []
    for r in range(1, n):
        x, y, w, h, a = stats[r]
        if a < min_area:
            pred[lab == r] = 0
            continue
        regions.append({"bbox": [int(x), int(y), int(w), int(h)], "area": int(a), "score": float(prob[lab == r].mean())})
    regions.sort(key=lambda d: -d["score"])
    return pred, regions, (max(r["score"] for r in regions) if regions else 0.0)
