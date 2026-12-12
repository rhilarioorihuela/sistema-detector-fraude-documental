# CAPA: 4 · Análisis · paso 3 · módulo 1 (captura)
"""Paso 3 · módulo 1 (caracterización de la captura).

Mide nitidez (varianza del Laplaciano), ruido, iluminación y calidad JPEG estimada. `captura_degradada`
se activa por nitidez < 150 o por `canal_mensajeria` (calidad JPEG estimada < 90 o lado < 600 px: archivo
regrabado o reenviado por mensajería). El ruido queda informativo (en papel térmico mide 10-12 en fotos
nítidas) y la marca se informa sin cambiar el umbral documental. Nunca falla.
Copiado de core_modules.py del paquete capa4 v1 sin cambios de lógica.
"""
from __future__ import annotations

import cv2
import numpy as np


def estimate_jpeg_quality(qt) -> float:
    base = np.array([[16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55],
                     [14, 13, 16, 24, 40, 57, 69, 56], [14, 17, 22, 29, 51, 87, 80, 62],
                     [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92],
                     [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99]], np.float64)
    s = np.median(100.0 * np.asarray(qt, np.float64) / base)
    return float(np.clip((200 - s) / 2 if s <= 100 else 5000 / s, 1, 100))


def bag_residual(gray) -> float:
    g = gray.astype(np.float32)
    dx = np.abs(np.diff(g, axis=1)); dy = np.abs(np.diff(g, axis=0))
    if dx.shape[1] < 9 or dy.shape[0] < 9:
        return 1.0
    bx = np.zeros(dx.shape[1], bool); bx[7::8] = True
    by = np.zeros(dy.shape[0], bool); by[7::8] = True
    on = (dx[:, bx].mean() + dy[by, :].mean()) / 2
    off = (dx[:, ~bx].mean() + dy[~by, :].mean()) / 2
    return float(on / (off + 1e-6))


def characterize_capture(rgb, qt=None) -> dict:
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    lap = cv2.Laplacian(gray, cv2.CV_64F)
    noise = cv2.GaussianBlur(gray, (0, 0), 1.0).astype(np.float32) - gray.astype(np.float32)
    bg = cv2.medianBlur(gray, 31)
    return {
        "jpeg_quality_est": estimate_jpeg_quality(qt) if qt is not None else None,
        "bag_residual": bag_residual(gray),
        "sharpness_lapvar": float(lap.var()),
        "noise_std": float(noise.std()),
        "illum_mean": float(bg.mean()),
        "illum_range": float(np.percentile(bg, 95) - np.percentile(bg, 5)),
        "height": int(gray.shape[0]), "width": int(gray.shape[1]),
    }


# 11-dic (capa4 v1): una recompresión con otra tabla cuesta -31 % de IoU y el reenvío por mensajería
# (re-escalado + calidad 75) -41 %. Si la calibración no trae estos umbrales se usan los del paquete.
JPEG_QUALITY_MIN, LADO_MIN = 90, 600


def caracterizar(rgb, qt, umbrales: dict | None) -> dict:
    """Medidas de captura + `canal_mensajeria` y `captura_degradada` con los umbrales del módulo 1."""
    m1 = umbrales or {"sharpness_min": 150.0, "noise_max": None}
    cap = characterize_capture(rgb, qt)
    sharp, noise = cap.get("sharpness_lapvar"), cap.get("noise_std")
    q, lado = cap.get("jpeg_quality_est"), max(cap.get("height", 0), cap.get("width", 0))
    qmin, lmin = m1.get("jpeg_quality_min", JPEG_QUALITY_MIN), m1.get("lado_min", LADO_MIN)
    cap["canal_mensajeria"] = bool((q is not None and qmin is not None and q < qmin) or
                                   (lmin is not None and 0 < lado < lmin))
    cap["captura_degradada"] = bool((sharp is not None and sharp < m1.get("sharpness_min", 150.0)) or
                                    (m1.get("noise_max") is not None and noise is not None and noise > m1["noise_max"]) or
                                    cap["canal_mensajeria"])
    return cap
