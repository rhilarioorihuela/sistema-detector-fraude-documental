# CAPA: 5 · Persistencia (registro del veredicto)
"""Capa 5 · registro del veredicto en la base.

Se guarda el JSON completo (no solo la decisión) junto con model_version: sin ella el veredicto no
es auditable y dos doc_score solo son comparables si comparten model_version. Las columnas sueltas
(decisión, doc_score, categoría...) son copias para listar y filtrar rápido.
"""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .models import Analisis


def registrar(a: Analisis, res: dict, interpretacion: dict, lectura: dict | None) -> None:
    a.resultado_json = json.dumps(res, ensure_ascii=False)
    a.interpretacion_json = json.dumps(interpretacion, ensure_ascii=False)
    a.lectura_json = json.dumps(lectura, ensure_ascii=False)
    a.decision = res["decision"]; a.doc_score = res["doc_score"]; a.n_regiones = res["n_regions"]
    a.categoria = interpretacion["categoria"]; a.termino = interpretacion["termino"]
    a.captura_degradada = bool(res["capture"].get("captura_degradada"))
    a.canal_mensajeria = bool(res["capture"].get("canal_mensajeria"))   # el capture completo va en resultado_json
    a.certeza_pct = interpretacion["certeza"].get("certeza_pct"); a.certeza_fuente = interpretacion["certeza"]["fuente"]
    mi = res.get("metricas_referencia_imagen") or {}
    a.iou, a.f1 = mi.get("IoU"), mi.get("F1")
    a.model_version = res["model_version"]; a.perfil_modelo = res["perfil_modelo"]
    a.dispositivo = res["dispositivo"]; a.tiempo_ms = res["tiempo_ms"]
    a.estado = "COMPLETADO"; a.error = ""
    a.completado = datetime.now(timezone.utc)


def registrar_error(a: Analisis, mensaje: str) -> None:
    """ERROR = «no analizable»: nunca se presenta como «sin evidencia»."""
    a.estado = "ERROR"
    a.error = mensaje
    a.completado = datetime.now(timezone.utc)
