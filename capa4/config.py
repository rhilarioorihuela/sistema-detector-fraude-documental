# CAPA: 4 · Análisis (parámetros fijos, calibrados y por petición)
"""Parámetros de la Capa 4 en sus tres clases (especificación operativa v1, §5).

* Fijos (código): ventana, solape, lado máximo de inferencia, área mínima de región, vecinas de
  contexto, regiones reportadas y límites de entrada. Nadie los cambia sin re-validar.
* Calibrados (calibracion_*.json, junto al checkpoint): temperature, pixel_threshold,
  doc_threshold_fpr5/fpr3 y umbrales del módulo 1. Nunca se editan a mano: salen del cuaderno de
  calibración y cambian model_version.
* Configurables por petición (Capa 6): modo_contexto, alpha, fpr_objetivo y umbral_documental.
  Cualquier otro parámetro de la petición se ignora.

Umbral operativo. El contrato separa el umbral calibrado (doc_threshold_fpr5, del cuaderno) del umbral
que decide cada documento (doc_threshold_aplicado). La Capa 6 puede fijar un umbral operativo distinto
(opción umbral_documental, entre 0,50 y 0,99) sin tocar calibracion.json: el calibrado sigue en la
salida y `umbral_origen` dice cuál decidió.
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path

log = logging.getLogger("forensedoc.capa4")

PERFIL_AFINADO = "capa4_afinado"   # FFDN oficial + checkpoint afinado en RTM (capa4_rtm_B_ffdn.pth)
PERFIL_BASE = "tdoc_base"          # solo pesos públicos TDOC: sin calibrar, orientativo
_CALIBRACION = {PERFIL_AFINADO: "calibracion_capa4.json", PERFIL_BASE: "calibracion_base.json"}
_FICHA = {PERFIL_AFINADO: "ficha_capa4.json", PERFIL_BASE: "ficha_base.json"}

MODOS_CONTEXTO = ("rescore", "filter", "none")
ALPHA_MIN, ALPHA_MAX = 0.3, 0.7
# FPR objetivo -> clave del umbral documental calibrado
UMBRALES_FPR = {0.05: "doc_threshold_fpr5", 0.03: "doc_threshold_fpr3"}
UMBRAL_OPERATIVO_MIN, UMBRAL_OPERATIVO_MAX = 0.50, 0.99


@dataclass
class Config:
    modelos_dir: Path
    dispositivo: str = "auto"              # auto | cuda | cpu
    # ---- fijos: no cambian sin re-validar (regresión + aceptación) ----
    tile: int = 512
    overlap: int = 64
    max_side: int = 768                    # por encima, inferencia por ventanas
    min_area: int = 16
    k_context: int = 12
    max_regiones: int = 20
    # ---- límites de entrada (paso 1) ----
    max_bytes: int = 25 * 1024 * 1024
    max_lado: int = 4000
    lado_min: int = 321                    # medido en la RTX 5060: con 320 px o menos la FPN de la FFDN falla
    exigir_sha256: bool = True             # 11-dic: sin sha256_original no entra; False solo para pruebas
    # ---- configurables por petición: valores por defecto ----
    modo_contexto: str = "rescore"
    alpha: float = 0.5
    zcut: float = 0.1                      # corte del modo filter
    fpr_objetivo: float = 0.05
    # ---- archivos de pesos ----
    pesos_base: str = "ffdn_tdoc_pretrained.pth"
    checkpoint_afinado: str = "capa4_rtm_B_ffdn.pth"
    extra: dict = field(default_factory=dict)


@dataclass(frozen=True)
class Opciones:
    """Opciones efectivas de una petición, ya acotadas."""
    modo_contexto: str
    alpha: float
    zcut: float
    fpr_objetivo: float
    umbral_operativo: float | None = None


def opciones_validas(op: dict | None, cfg: Config) -> Opciones:
    op = dict(op or {})
    modo = op.get("modo_contexto", cfg.modo_contexto)
    modo = modo if modo in MODOS_CONTEXTO else "rescore"
    alpha = min(ALPHA_MAX, max(ALPHA_MIN, float(op.get("alpha", cfg.alpha))))
    umbral = op.get("umbral_documental")
    if umbral is not None:
        umbral = round(min(UMBRAL_OPERATIVO_MAX, max(UMBRAL_OPERATIVO_MIN, float(umbral))), 4)
    return Opciones(modo_contexto=modo, alpha=alpha, zcut=float(op.get("zcut", cfg.zcut)),
                    fpr_objetivo=float(op.get("fpr_objetivo", cfg.fpr_objetivo)), umbral_operativo=umbral)


def umbral_documental(cal: dict, fpr_objetivo: float) -> tuple[float, float]:
    """(umbral, fpr aplicado). Solo se elige entre umbrales calibrados; si el pedido no lo está, se usa FPR 5 %."""
    clave = UMBRALES_FPR.get(round(float(fpr_objetivo), 4))
    if clave and cal.get(clave) is not None:
        return float(cal[clave]), float(fpr_objetivo)
    if round(float(fpr_objetivo), 4) != 0.05:
        log.warning("fpr_objetivo %s sin umbral calibrado: se aplica 0.05", fpr_objetivo)
    return float(cal["doc_threshold_fpr5"]), 0.05


def umbral_aplicado(cal: dict, op: Opciones) -> tuple[float, float | None, str]:
    """(umbral que decide, fpr del calibrado o None, origen). El operativo de la Capa 6 manda si viene."""
    if op.umbral_operativo is not None:
        return op.umbral_operativo, None, "operativo"
    thr, fpr = umbral_documental(cal, op.fpr_objetivo)
    return thr, fpr, "calibrado"


def _leer_json(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def leer_calibracion(modelos_dir: Path, perfil: str) -> dict:
    return _leer_json(Path(modelos_dir) / _CALIBRACION[perfil])


def leer_ficha(modelos_dir: Path, perfil: str) -> dict:
    p = Path(modelos_dir) / _FICHA[perfil]
    return _leer_json(p) if p.is_file() else {}


def model_version(cal: dict, perfil: str, cfg: Config) -> str:
    """Identifica red, afinado, modo de contexto y fecha de calibración: cambia si cambia cualquiera."""
    return (f"ffdn_oficial-{cal.get('etiqueta', perfil)}-fusion_late-{cfg.modo_contexto}"
            f"{cfg.alpha}-cal{cal.get('fecha', 'sin_fecha')}")
