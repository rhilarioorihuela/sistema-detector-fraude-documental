# CAPA: 4 · Análisis · paso 7 · módulo 4 (veredicto)
"""Paso 7 · módulo 4 (veredicto calibrado).

* doc_score = máxima probabilidad de la RED entre las regiones, SIN mezclar con el contexto
  (decisión del 9-dic: mezclarlo bajó el recobrado documental 0,355 -> 0,228). El contexto solo
  ordena las regiones dentro del documento.
* decision = REVISAR si doc_score >= umbral documental calibrado (cuantil 95 de auténticos: FPR 5 %);
  si no, SIN_EVIDENCIA. captura_degradada no cambia el umbral en la v1.
* final_decision es siempre HUMANA: la Capa 4 no cierra casos.
"""
from __future__ import annotations

FINAL_DECISION = "HUMANA"


def veredicto(regiones: list, umbral_doc: float, *, max_regiones: int, alto: int, ancho: int) -> tuple[float, str, list]:
    doc_score = max((r["ffdn"] for r in regiones), default=0.0)
    decision = "REVISAR" if doc_score >= umbral_doc else "SIN_EVIDENCIA"
    regiones = regiones[:max_regiones]
    for i, r in enumerate(regiones, 1):
        r["n"] = i
        r["area_pct"] = 100.0 * r["area"] / float(alto * ancho)
    return float(doc_score), decision, regiones
