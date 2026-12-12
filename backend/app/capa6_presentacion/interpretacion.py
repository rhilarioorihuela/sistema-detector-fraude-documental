# CAPA: 6 · Presentación (categoría, certeza y recomendaciones)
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

    consideraciones, motivos = [], []
    q = cap.get("jpeg_quality_est")
    lado = max(int(cap.get("height") or 0), int(cap.get("width") or 0))
    if cap.get("canal_mensajeria"):
        motivos.append("mensajería" if lado and lado < 600 else "regrabado")
        det = "; ".join(x for x in (f"calidad JPEG estimada {q:.0f} (mínimo 90)" if q is not None and q < 90 else "",
                                    f"lado mayor de {lado} px (mínimo 600)" if lado and lado < 600 else "") if x)
        consideraciones.append(f"El archivo llegó regrabado o reenviado por mensajería ({det}). La recompresión borra "
                               "las huellas que busca el detector (medido: el acierto baja de 0,90 a 0,62 con un "
                               "regrabado y a 0,53 por mensajería). Pida al remitente el archivo original de la cámara.")
    sharp = cap.get("sharpness_lapvar")
    if sharp is not None and sharp < 150:
        motivos.append("desenfoque")
        consideraciones.append(f"Captura desenfocada: nitidez {sharp:.0f} (mínimo 150). "
                               "El desenfoque reduce el rendimiento del detector entre 28 % y 63 %.")
    if pre.get("reescalado"):
        motivos.append("reescalado")
        consideraciones.append(f"La imagen se redujo al {pre['reescalado'] * 100:.0f} % por exceder 4 000 px; "
                               "el re-escalado borra parte de las huellas de compresión.")
    if pre.get("convertido_a_jpeg95"):
        consideraciones.append(f"El archivo original era {pre.get('formato_original')}; se convirtió a JPEG 95 para "
                               "analizarlo. Esa copia no conserva el historial de compresión del original.")
    # revisión de origen de la Capa 3 (metadatos): indicios para el revisor, no cambian la decisión del modelo
    origen = pre.get("origen") or {}
    for ind in origen.get("indicios") or []:
        if ind.get("codigo") in ("EDITOR_DECLARADO", "APP_MENSAJERIA"):
            motivos.append("editor" if ind["codigo"] == "EDITOR_DECLARADO" else "mensajería")
            consideraciones.append(ind["texto"])
    motivos = list(dict.fromkeys(motivos))
    if not cal.get("calibrada", True):
        consideraciones.append("Perfil de modelo SIN calibrar (pesos TDOC base): los umbrales son de trabajo y el "
                               "veredicto es orientativo.")
    if res.get("context_module", {}).get("regiones_de_texto") is False:
        consideraciones.append("No se detectaron regiones de texto para la comparación contextual.")

    if res.get("decision") == "REVISAR":
        cat = "INDICIOS_FRAUDE"
    elif n_reg > 0 and score >= thr_pix:
        cat = "CAMBIOS_SOSPECHOSOS"
    elif motivos or cap.get("captura_degradada"):
        # 11-dic: con canal_mensajeria o captura_degradada un SIN_EVIDENCIA nunca es «Sin evidencia de alteración»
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
        if {"regrabado", "mensajería", "editor"} & set(motivos):
            rec.append("Pedir al remitente el archivo original de la cámara (no una captura de pantalla ni un reenvío "
                       "por mensajería) y volver a analizarlo.")
        rec += ["Repetir la captura si hace falta: escáner o foto nítida, de frente, completa y sin filtros.",
                "No concluir «sin alteración» con esta imagen: el análisis perdió sensibilidad."]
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
            "consideraciones": consideraciones, "motivos_consideracion": motivos, "certeza": certeza, "recomendaciones": rec,
            "hallazgos_lectura": hallazgos, "requiere_validacion_humana": True}
