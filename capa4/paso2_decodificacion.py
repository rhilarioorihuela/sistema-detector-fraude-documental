# CAPA: 4 · Análisis · paso 2 (decodificación)
"""Paso 2 · decodificación: bytes JPEG -> RGB, coeficientes DCT del canal Y (|coef| recortado a 20) y tabla QT 8x8.

Basado en core_data.py del paquete capa4 v1. Los coeficientes se leen del flujo JPEG (jpegio o
jpeglib); sin ninguno, la DCT se recalcula por bloques (vectorizada) y el resultado se marca como
aproximado. La rejilla 8x8 parte siempre del píxel (0, 0): el relleno va solo abajo y a la derecha.
"""
from __future__ import annotations

import math
import os
import tempfile
from dataclasses import dataclass

import cv2
import numpy as np

from .errores import ErrorEntrada

try:  # coeficientes reales del flujo JPEG (como el repositorio oficial)
    import jpegio  # type: ignore
    HAS_JPEGIO = True
except Exception:  # pragma: no cover - depende de la plataforma
    HAS_JPEGIO = False

try:  # jpegio no tiene rueda para Windows: jpeglib lee los mismos coeficientes (adaptador del equipo, capa4_compat)
    import jpeglib  # type: ignore
    HAS_JPEGLIB = True
except Exception:  # pragma: no cover
    HAS_JPEGLIB = False

LECTOR_DCT = "jpegio" if HAS_JPEGIO else "jpeglib" if HAS_JPEGLIB else None
DCT_MAX = 20     # |coef| se recorta a 20, como en el entrenamiento
MULTIPLO = 32    # relleno de la imagen para la red (la FFDN rellena después a 64 por dentro)


@dataclass
class Decodificado:
    img_bgr: np.ndarray      # imagen tal como se analiza (para figuras)
    rgb: np.ndarray          # H x W x 3
    rgb_pad: np.ndarray      # Hp x Wp x 3, relleno con ceros abajo/derecha
    dq: np.ndarray           # Hp x Wp, |coef DCT| recortado
    qt: np.ndarray           # 8 x 8
    dct_real: bool           # False si la DCT se recalculó (aproximada)
    alto: int
    ancho: int

    @property
    def relleno(self) -> list[int]:
        return [self.rgb_pad.shape[0] - self.alto, self.rgb_pad.shape[1] - self.ancho]


def decodificar(jpeg: bytes) -> Decodificado:
    img = decode_jpeg(jpeg)
    H, W = img.shape[:2]
    coef, qt, dct_real = dct_coefs_from_jpeg_bytes(jpeg)
    Hp, Wp = math.ceil(H / MULTIPLO) * MULTIPLO, math.ceil(W / MULTIPLO) * MULTIPLO
    rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
    rgb_pad = np.pad(rgb, ((0, Hp - H), (0, Wp - W), (0, 0)))
    dq = np.zeros((Hp, Wp), np.int64)
    hh, ww = min(Hp, coef.shape[0]), min(Wp, coef.shape[1])
    dq[:hh, :ww] = np.clip(np.abs(coef[:hh, :ww]), 0, DCT_MAX)
    return Decodificado(img, rgb, rgb_pad, dq, qt, dct_real, H, W)


def decode_jpeg(b: bytes, gray: bool = False) -> np.ndarray:
    arr = np.frombuffer(b, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_GRAYSCALE if gray else cv2.IMREAD_COLOR)
    if img is None:
        raise ErrorEntrada("No se pudo decodificar el JPEG.")
    return img


def _leer_coef_real(name: str) -> tuple[np.ndarray, np.ndarray]:
    """Coeficientes cuantizados del canal Y con el formato de jpegio: (bh*8, bw*8), bloque (i, j) en [8i:8i+8, 8j:8j+8]."""
    if HAS_JPEGIO:
        jpg = jpegio.read(name)
        return jpg.coef_arrays[0].copy().astype(np.int64), np.array(jpg.quant_tables[0]).astype(np.int64)
    im = jpeglib.read_dct(name)
    y = np.asarray(im.Y)  # (bh, bw, 8, 8)
    coef = y.transpose(0, 2, 1, 3).reshape(y.shape[0] * 8, y.shape[1] * 8).astype(np.int64)
    qt = np.asarray(im.qt[int(im.quant_tbl_no[0])]).astype(np.int64)
    return coef, qt


def std_luma_qtable(quality: int) -> np.ndarray:
    base = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61], [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56], [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77], [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101], [72, 92, 95, 98, 112, 100, 103, 99]], np.float64)
    q = int(quality)
    s = 5000 / q if q < 50 else 200 - 2 * q
    return np.clip(np.floor((base * s + 50) / 100), 1, 255).astype(np.int64)


_ZZ = np.array([0, 1, 8, 16, 9, 2, 3, 10, 17, 24, 32, 25, 18, 11, 4, 5, 12, 19, 26, 33, 40, 48,
                41, 34, 27, 20, 13, 6, 7, 14, 21, 28, 35, 42, 49, 56, 57, 50, 43, 36, 29, 22, 15, 23,
                30, 37, 44, 51, 58, 59, 52, 45, 38, 31, 39, 46, 53, 60, 61, 54, 47, 55, 62, 63])


def _unzigzag(v: np.ndarray) -> np.ndarray:
    t = np.zeros(64, np.int64); t[_ZZ] = v
    return t.reshape(8, 8)


def leer_qtable_luma(b: bytes) -> np.ndarray:
    """Tabla DQT de luminancia leída de los marcadores JPEG (sin dependencias)."""
    i, n = 2, len(b)
    while i < n - 4:
        if b[i] != 0xFF:
            i += 1; continue
        marker = b[i + 1]
        if marker == 0xDB:
            L = (b[i + 2] << 8) | b[i + 3]
            p, end = i + 4, i + 2 + L
            while p < end:
                pq, tq = b[p] >> 4, b[p] & 0x0F; p += 1
                vals = []
                for _ in range(64):
                    if pq == 0:
                        vals.append(b[p]); p += 1
                    else:
                        vals.append((b[p] << 8) | b[p + 1]); p += 2
                if tq == 0:
                    return _unzigzag(np.array(vals, np.int64))
            i = end
        elif marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            i += 2
        elif marker == 0xDA:  # inicio de datos: no hay más tablas antes de la imagen
            break
        else:
            L = (b[i + 2] << 8) | b[i + 3]
            i += 2 + L
    return std_luma_qtable(90)


def _matriz_dct8() -> np.ndarray:
    k = np.arange(8)[:, None]; n = np.arange(8)[None, :]
    c = np.cos(np.pi * (2 * n + 1) * k / 16.0)
    c[0] *= np.sqrt(1 / 8); c[1:] *= np.sqrt(2 / 8)
    return c.astype(np.float32)  # misma normalización que cv2.dct


_C8 = _matriz_dct8()


def dct_bloques(gray_u8: np.ndarray) -> np.ndarray:
    """DCT 8x8 ortonormal por bloques, vectorizada, alineada al origen de la imagen."""
    g = gray_u8.astype(np.float32) - 128.0
    H8, W8 = (g.shape[0] // 8) * 8, (g.shape[1] // 8) * 8
    b = g[:H8, :W8].reshape(H8 // 8, 8, W8 // 8, 8).transpose(0, 2, 1, 3)
    out = np.einsum("ij,abjk,lk->abil", _C8, b, _C8, optimize=True)
    return out.transpose(0, 2, 1, 3).reshape(H8, W8)


def dct_coefs_from_jpeg_bytes(b: bytes) -> tuple[np.ndarray, np.ndarray, bool]:
    """(coeficientes cuantizados del canal Y, tabla QT Y, son_reales)."""
    if LECTOR_DCT:
        fd, name = tempfile.mkstemp(suffix=".jpg")
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(b)
            coef, qt = _leer_coef_real(name)
            return coef, qt, True
        except Exception:
            pass  # se usa el respaldo
        finally:
            try:
                os.remove(name)
            except OSError:
                pass
    qt = leer_qtable_luma(b)
    coef = dct_bloques(decode_jpeg(b, gray=True))
    q = np.tile(qt.astype(np.float32), (coef.shape[0] // 8, coef.shape[1] // 8))
    return np.round(coef / q).astype(np.int64), qt, False
