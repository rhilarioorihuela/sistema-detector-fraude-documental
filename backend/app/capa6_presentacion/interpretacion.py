"""Capa 6 · traduce el veredicto técnico de la Capa 4 en un dictamen preliminar legible.

Reglas (no hay aprendizaje aquí; todo es trazable al JSON de la Capa 4):
  * categoría según doc_score frente a los umbrales calibrados y la calidad de captura;
  * certeza: F1/IoU medidos en la imagen si hay máscara de referencia; si no, F1/IoU de
    validación del modelo (estimación poblacional, no de este documento);
  * recomendaciones según categoría y condiciones de la captura;
  * la decisión final es siempre humana.
"""
from __future__ import annotations

CATEGORIAS = {
    "INDICIOS_FRAUDE": {
        "termino": "Indicios de fraude documental", "nivel": "alto",
        "resumen": "El modelo localizó regiones con huellas de manipulación por encima del umbral documental. "
                   "El documento podría haber sido alterado.",
    },
    "CAMBIOS_SOSPECHOSOS": {
        "termino": "Cambios sospechosos por revisar", "nivel": "medio",
        "resumen": "Hay regiones con señales de edición, pero por debajo del umbral documental. "
                   "Pueden ser alteraciones leves o artefactos de captura.",
    },
    "CONSIDERACIONES": {
        "termino": "Sin hallazgos concluyentes · con consideraciones", "nivel": "consideracion",
        "resumen": "No se localizaron alteraciones, pero las condiciones de la imagen reducen la fiabilidad "
                   "del análisis.",
    },
    "SIN_EVIDENCIA": {
        "termino": "Sin evidencia de alteración", "nivel": "bajo",
        "resumen": "El modelo no localizó regiones compatibles con manipulación en esta imagen.",
    },
}

DICTAMENES = {
    "FRAUDE_CONFIRMADO": "Fraude confirmado",
    "ALTERACION_NO_FRAUDULENTA": "Alteración sin intención fraudulenta",
    "SIN_ALTERACION": "Sin alteración (falsa alarma)",
    "NO_CONCLUYENTE": "No concluyente · requiere más evidencia",
}


def _pct(v):
    return None if v is None else round(100.0 * float(v), 1)


def umbral_aplicado(cal: dict | None) -> float:
    """Umbral que decidió el documento (operativo o calibrado); los resultados antiguos solo traen el calibrado."""
    cal = cal or {}
    v = cal.get("doc_threshold_aplicado", cal.get("doc_threshold_fpr5", 0.5))
    return float(v if v is not None else 0.5)


def interpretar(res: dict, ficha: dict, lectura: dict | None = None) -> dict:
    cal = res.get("calibracion", {})
    thr_doc = umbral_aplicado(cal)
    thr_pix = float(cal.get("pixel_threshold", 0.5))
    score = float(res.get("doc_score", 0.0))
    cap = res.get("capture", {}) or {}
    pre = res.get("preproceso", {}) or {}
    n_reg = int(res.get("n_regions", 0))

    consideraciones = []
    if cap.get("captura_degradada"):
        consideraciones.append(f"Captura degradada: nitidez {cap.get('sharpness_lapvar', 0):.0f} (mínimo 150). "
                               "El desenfoque reduce el rendimiento del detector entre 28 % y 63 %.")
    if pre.get("reescalado"):
        consideraciones.append(f"La imagen se redujo al {pre['reescalado'] * 100:.0f} % por exceder 4 000 px; "
                               "el re-escalado borra parte de las huellas de compresión.")
    if pre.get("convertido_a_jpeg95"):
        consideraciones.append(f"El archivo original era {pre.get('formato_original')}; se convirtió a JPEG 95 para "
                               "analizarlo. Esa copia no conserva el historial de compresión del original.")
    q = cap.get("jpeg_quality_est")
    if q is not None and q < 70:
        consideraciones.append(f"Compresión JPEG fuerte (calidad estimada {q:.0f}); puede ocultar o simular huellas.")
    if not cal.get("calibrada", True):
        consideraciones.append("Perfil de modelo SIN calibrar (pesos TDOC base): los umbrales son de trabajo y el "
                               "veredicto es orientativo.")
    if res.get("context_module", {}).get("regiones_de_texto") is False:
        consideraciones.append("No se detectaron regiones de texto para la comparación contextual.")

    if res.get("decision") == "REVISAR":
        cat = "INDICIOS_FRAUDE"
    elif n_reg > 0 and score >= thr_pix:
        cat = "CAMBIOS_SOSPECHOSOS"
    elif consideraciones and (cap.get("captura_degradada") or pre.get("reescalado") or (q is not None and q < 70)):
        cat = "CONSIDERACIONES"
    else:
        cat = "SIN_EVIDENCIA"
    base = CATEGORIAS[cat]

    # ---- certeza ----
    m = res.get("metricas_referencia_imagen")
    val = (ficha or {}).get("metricas_validacion") or {}
    if m:
        certeza = {"fuente": "IMAGEN", "etiqueta": "Medida en esta imagen contra la máscara de referencia",
                   "F1_pct": _pct(m.get("F1")), "IoU_pct": _pct(m.get("IoU")),
                   "precision_pct": _pct(m.get("precision")), "recall_pct": _pct(m.get("recall")),
                   "certeza_pct": _pct(m.get("F1"))}
    else:
        certeza = {"fuente": "MODELO", "etiqueta": "Estimada con la validación del modelo (sin máscara de referencia)",
                   "F1_pct": _pct(val.get("F1")), "IoU_pct": _pct(val.get("IoU")),
                   "precision_pct": None, "recall_pct": None,
                   "recobrado_documental_pct": _pct(val.get("recobrado_documental_fpr5")),
                   "certeza_pct": _pct(val.get("F1")) if val.get("F1") is not None else _pct(val.get("IoU"))}
    certeza["puntuacion_documento_pct"] = _pct(score)
    certeza["umbral_documental_pct"] = _pct(thr_doc)
    certeza["umbral_calibrado_pct"] = _pct(cal.get("doc_threshold_fpr5"))
    certeza["umbral_origen"] = cal.get("umbral_origen", "calibrado")
    certeza["nota"] = ("El F1 mide cuánto coincide la zona marcada con la alteración real (equilibrio entre "
                       "precisión y exhaustividad); el IoU mide la superposición entre ambas. La puntuación del "
                       "documento es la salida calibrada de la red en su región más fuerte: no es una probabilidad "
                       "de fraude.")

    # ---- recomendaciones ----
    rec = []
    if cat == "INDICIOS_FRAUDE":
        top = ", ".join(str(r["n"]) for r in res.get("regions", [])[:3])
        rec += [f"Revisar visualmente las regiones {top} empezando por la de mayor puntuación (montos, fechas, RUC, totales).",
                "Solicitar el documento original o confirmarlo con el emisor antes de cualquier decisión.",
                "Verificar la coherencia aritmética (subtotales, IGV, total) y la tipografía de las cifras marcadas.",
                "Conservar el archivo original sin modificar; su SHA-256 queda registrado como evidencia."]
    elif cat == "CAMBIOS_SOSPECHOSOS":
        rec += ["Inspeccionar las regiones marcadas; si coinciden con campos sensibles, solicitar el original.",
                "Si la imagen es una foto, repetir la captura con escáner o buena iluminación y volver a analizar."]
    elif cat == "CONSIDERACIONES":
        rec += ["Repetir la captura: escáner o foto nítida, de frente, sin reescalar ni reenviar por mensajería.",
                "Volver a analizar la nueva captura antes de concluir."]
    else:
        rec += ["Continuar con la revisión de rutina: el modelo no detecta todos los tipos de alteración "
                "(texto manuscrito, cambios mínimos en tickets térmicos)."]
    # ---- lectura del comprobante (no cambia la categoría del modelo; se informa aparte) ----
    from .lectura import alertas
    hallazgos = alertas(lectura)
    if hallazgos:
        rec.insert(0, "La lectura del comprobante encontró inconsistencias (ver «Lectura del comprobante»): "
                      "contrástelas con la imagen antes de dictaminar.")
    if m is None:
        rec.append("Si se dispone de la máscara de la alteración real, adjuntarla para medir IoU y F1 en este documento.")
    rec.append("Este resultado es una ayuda para la revisión: requiere validación humana y no constituye prueba de fraude.")

    return {"categoria": cat, "termino": base["termino"], "nivel": base["nivel"], "resumen": base["resumen"],
            "consideraciones": consideraciones, "certeza": certeza, "recomendaciones": rec,
            "hallazgos_lectura": hallazgos, "requiere_validacion_humana": True}
