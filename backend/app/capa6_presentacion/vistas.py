# CAPA: 6 · Presentación (formas comunes de la API)
"""Capa 6 · formas comunes con que la API presenta los análisis (listados, bandejas, detalle)."""
from __future__ import annotations

from ..transversal.security import utc


def iso(dt):
    return utc(dt).isoformat() if dt else None


def resumen_analisis(a) -> dict:
    return {"id": a.id, "codigo": a.codigo, "nombre_archivo": a.nombre_archivo, "tipo_documento": a.tipo_documento,
            "referencia_caso": a.referencia_caso, "estado": a.estado, "categoria": a.categoria, "termino": a.termino,
            "decision": a.decision, "doc_score": a.doc_score, "certeza_pct": a.certeza_pct,
            "certeza_fuente": a.certeza_fuente, "iou": a.iou, "f1": a.f1, "n_regiones": a.n_regiones,
            "captura_degradada": a.captura_degradada, "estado_validacion": a.estado_validacion,
            "dictamen": a.validacion.dictamen if a.validacion else None,
            "usuario": a.usuario.nombre, "usuario_login": a.usuario.usuario, "creado": iso(a.creado),
            "completado": iso(a.completado), "tiempo_ms": a.tiempo_ms, "dispositivo": a.dispositivo,
            "perfil_modelo": a.perfil_modelo, "tiene_referencia": a.tiene_referencia, "error": a.error or None}
