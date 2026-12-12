# CAPA: 4 · Análisis (contrato de entrada 3→4 y salida 4→5/6)
"""Contratos de entrada (Capa 3 -> Capa 4) y de salida (Capa 4 -> Capas 5 y 6).

Entrada (POST /analizar, JSON): doc_id, image_jpeg_b64 y sha256_original obligatorios (exigir_sha256); preproceso,
opciones (modo_contexto, alpha, fpr_objetivo, umbral_documental) y devolver_mascara opcionales. Cualquier otro
parámetro se ignora.

Salida: un JSON por petición con el MISMO esquema en éxito y en error. En error, decision es
"ERROR" y `error` = {"codigo": "ERROR_ENTRADA" | "ERROR_MODELO", "mensaje": "..."}.
`salida_contrato` proyecta el resultado interno del producto (que lleva más campos) al esquema
publicado en «Capa 4 — arquitectura e interfaces para integración».
"""
from __future__ import annotations

import base64
import binascii

from .errores import ErrorCapa4, ErrorEntrada
from .modulo4_veredicto import FINAL_DECISION

OPCIONES_ADMITIDAS = ("modo_contexto", "alpha", "fpr_objetivo", "umbral_documental")
CAMPOS_CAPTURA = ("jpeg_quality_est", "sharpness_lapvar", "noise_std", "illum_mean", "height", "width",
                  "canal_mensajeria", "captura_degradada")
CAMPOS_SALIDA = ("doc_id", "sha256_original", "model_version", "calibration", "capture", "doc_score", "decision",
                 "n_regions", "regions", "context_module", "final_decision", "dct_aproximada", "tiempo_ms")


def leer_peticion(cuerpo: dict) -> dict:
    """Valida el cuerpo de la petición y devuelve los argumentos de Capa4.analizar (más doc_id y devolver_mascara)."""
    if not isinstance(cuerpo, dict):
        raise ErrorEntrada("La petición debe ser un objeto JSON.")
    doc_id = str(cuerpo.get("doc_id") or "").strip()
    if not doc_id:
        raise ErrorEntrada("Falta doc_id.")
    b64 = cuerpo.get("image_jpeg_b64")
    if not isinstance(b64, str) or not b64:
        raise ErrorEntrada("Falta image_jpeg_b64.")
    try:
        jpeg = base64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ErrorEntrada("image_jpeg_b64 no es base64 válido.") from exc
    opciones = {k: v for k, v in (cuerpo.get("opciones") or {}).items() if k in OPCIONES_ADMITIDAS}
    pre = cuerpo.get("preproceso")
    return {"doc_id": doc_id, "jpeg": jpeg, "sha256_esperado": cuerpo.get("sha256_original") or None,
            "opciones": opciones, "preproceso": pre if isinstance(pre, dict) else None,
            "devolver_mascara": bool(cuerpo.get("devolver_mascara", False))}


def salida_contrato(res: dict, mascara_png: bytes | None = None) -> dict:
    cal, ctx = res["calibracion"], res["context_module"]
    out = {
        "doc_id": res.get("doc_id"),
        "sha256_original": res["sha256_analizado"],
        "model_version": res["model_version"],
        "calibration": {"temperature": cal["temperature"], "pixel_threshold": cal["pixel_threshold"],
                        "doc_threshold_fpr5": cal["doc_threshold_fpr5"],
                        "doc_threshold_aplicado": cal["doc_threshold_aplicado"],
                        "umbral_origen": cal.get("umbral_origen", "calibrado")},
        "capture": {k: res["capture"].get(k) for k in CAMPOS_CAPTURA},
        "doc_score": res["doc_score"],
        "decision": res["decision"],
        "n_regions": res["n_regions"],
        "regions": [{k: r.get(k) for k in ("bbox", "area", "score", "ffdn", "ctx")} for r in res["regions"]],
        "context_module": {"fusion": ctx.get("fusion", "late"), "mode": ctx.get("mode"), "alpha": ctx.get("alpha"),
                           "max_region_ctx": ctx.get("max_region_ctx")},
        "final_decision": FINAL_DECISION,
        "dct_aproximada": not res.get("dct_real_jpeg", False),
        "tiempo_ms": res["tiempo_ms"],
    }
    if mascara_png is not None:
        out["mascara_png_b64"] = base64.b64encode(mascara_png).decode("ascii")
    return out


def salida_error(doc_id: str | None, exc: ErrorCapa4, *, sha256: str | None = None,
                 model_version: str | None = None, tiempo_ms: int = 0) -> dict:
    return {"doc_id": doc_id, "sha256_original": sha256, "model_version": model_version, "calibration": None,
            "capture": None, "doc_score": None, "decision": "ERROR", "n_regions": 0, "regions": [],
            "context_module": None, "final_decision": FINAL_DECISION, "dct_aproximada": None, "tiempo_ms": tiempo_ms,
            "error": {"codigo": exc.codigo, "mensaje": str(exc)}}
