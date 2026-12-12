# CAPA: 6 · Presentación (resumen para el revisor)
"""Lo que el revisor necesita para decidir, dicho en palabras (adaptado de resumenParaRevisor del sistema del equipo).

* resumen_revisor(): un párrafo que dice qué encontró el sistema y QUÉ MIRAR, más las pruebas por otras vías
  (cuentas, emisor) marcadas ✓/✗ y los avisos de captura (compresión, WhatsApp, desenfoque). No decide nada.
* zonas(): por cada región, qué dato cae debajo, si cae sobre texto o papel en blanco, y si es débil (la red
  sola no llega al umbral documental: puede ser falsa alarma).
* pasos_auditoria(): el recorrido técnico paso a paso, para el informe de auditoría.

Todo se calcula al vuelo a partir del resultado del modelo y de la lectura guardados: los análisis antiguos
también lo muestran.
"""
from __future__ import annotations

from .interpretacion import umbral_aplicado

CALIDAD_BAJA = 90   # capture.canal_mensajeria (11-dic): por debajo, el archivo se regrabó o pasó por mensajería


def _pct(v) -> str:
    return "—" if v is None else f"{100 * float(v):.1f} %".replace(".", ",")


def _plural(n: int, uno: str, varios: str) -> str:
    return f"{n} {uno if n == 1 else varios}"


def _solape(a, b) -> float:
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    menor = min(a[2] * a[3], b[2] * b[3])
    return ix * iy / menor if menor else 0.0


def _y(lista: list[str]) -> str:
    return lista[0] if len(lista) == 1 else ", ".join(lista[:-1]) + " y " + lista[-1]


def lectura_con_ia(lec: dict | None, asis: dict | None) -> dict | None:
    """La lectura del OCR completada con la de Claude donde el OCR no leyó nada.

    Los datos de Claude no reemplazan a los del OCR: solo llenan huecos y van marcados («ia»: True). Con los datos
    completados se rehacen las cuentas y la consulta al emisor (también marcadas). «ia_sugerido» lista lo que puso
    Claude; «error_ocr» conserva el error del OCR si lo hubo."""
    if lec is None or not asis or asis.get("estado") != "LISTO":
        return lec
    from . import asistente_ia
    from . import lectura as L
    o = asis.get("resultado") or {}
    if "lectura" not in o:   # segundas lecturas anteriores a la v2.3
        return lec
    sug = asistente_ia.campos_de_ia(o["lectura"])
    c = dict(lec.get("campos") or {})
    puestos = [k for k in (*asistente_ia.CLAVES, "items") if k in sug and not c.get(k)]
    out = {**lec, "campos": c, "ia_sugerido": puestos}
    if lec.get("error"):
        out["error_ocr"] = out.pop("error")
    for k in puestos:
        c[k] = sug[k]
    if any(k in puestos for k in ("gravada", "igv", "total", "items")):
        out["cuentas"] = [{**x, "ia": True} for x in L.cuentas(c)]
    if c.get("ruc") and c.get("serie") and any(k in puestos for k in ("ruc", "serie", "fecha", "total")):
        em = L.consultar_emisor(c)
        if em is not None:
            out["emisor"] = {**em, "ia": True}
    regs = {g["n"]: dict(g) for g in lec.get("regiones") or []}
    for z in o.get("zonas") or []:
        if (d := (z.get("dato_debajo") or "").strip()):
            regs.setdefault(z["zona"], {"n": z["zona"], "datos": []})["dato_ia"] = d
    out["regiones"] = sorted(regs.values(), key=lambda g: g["n"])
    return out


def zonas(res: dict | None, lectura: dict | None) -> list[dict]:
    """[{n, score, ffdn, debil, datos, dato_ia, sobre_texto, zona}] en el orden de las regiones del modelo."""
    if not res:
        return []
    umbral = umbral_aplicado(res.get("calibracion"))
    alto = float(res.get("alto") or 1)
    lineas = (lectura or {}).get("lineas") or []
    datos = {g["n"]: g.get("datos") or [] for g in (lectura or {}).get("regiones") or []}
    dato_ia = {g["n"]: g.get("dato_ia") for g in (lectura or {}).get("regiones") or []}
    out = []
    for g in res.get("regions") or []:
        x, y, w, h = g["bbox"]
        cy = (y + h / 2) / alto
        ffdn = g.get("ffdn")
        out.append({
            "n": g["n"], "score": g.get("score"), "ffdn": ffdn, "bbox": g["bbox"],
            "debil": ffdn is not None and ffdn < umbral,
            "datos": datos.get(g["n"], []), "dato_ia": dato_ia.get(g["n"]),
            "sobre_texto": any(_solape(g["bbox"], ln["caja"]) >= 0.2 for ln in lineas) if lineas else None,
            "zona": "parte superior" if cy < 1 / 3 else "parte central" if cy < 2 / 3 else "parte inferior",
        })
    return out


def avisos_captura(res: dict | None, canal: str | None = None) -> list[str]:
    avisos = []
    cap = (res or {}).get("capture") or {}
    q = cap.get("jpeg_quality_est")
    if cap.get("canal_mensajeria") or (q is not None and q < CALIDAD_BAJA):
        avisos.append("El archivo llegó regrabado o reenviado por mensajería"
                      + (f" (calidad JPEG ≈ {q:.0f}" if q is not None else " (")
                      + f", {max(cap.get('height') or 0, cap.get('width') or 0)} px de lado)"
                      + (", como hace WhatsApp al reenviarlo" if canal == "whatsapp" else "")
                      + ": la recompresión borra las huellas de edición y el detector pierde sensibilidad. "
                        "Pida al remitente el archivo original de la cámara.")
    elif canal == "whatsapp":
        avisos.append("Llegó por WhatsApp, que suele recomprimir las fotos. Si hay dudas, pida el archivo original.")
    if (cap.get("sharpness_lapvar") or 999) < 150:
        avisos.append(f"La foto llegó desenfocada (nitidez {cap.get('sharpness_lapvar') or 0:.0f} < 150): "
                      "el resultado del detector es menos fiable; revísela con más cuidado.")
    if ((res or {}).get("preproceso") or {}).get("reescalado"):
        avisos.append("La imagen se redujo por ser muy grande: el re-escalado borra parte de las huellas de compresión.")
    return avisos


def resumen_revisor(res: dict | None, lectura: dict | None, *, estado: str = "COMPLETADO",
                    canal: str | None = None, sujeto: str = "El comprobante", asistente: dict | None = None) -> dict:
    """{tono, texto, puntos, pruebas[{ok, texto}], avisos}. tono: rojo | ambar | neutro.

    `lectura` puede venir completada por Claude (lectura_con_ia): lo que salió de esa lectura se dice."""
    from .asistente_ia import NOMBRE_CAMPO
    pruebas: list[dict] = []
    avisos: list[str] = []
    lec = lectura or {}
    cuentas = lec.get("cuentas") or []
    fallan = [c for c in cuentas if not c["ok"]]
    con_ia = " con los datos que leyó Claude (IA)" if any(c.get("ia") for c in cuentas) else ""
    if fallan:
        pruebas.append({"ok": False, "texto": f"Las cuentas no cuadran{con_ia}: " + " ".join(c["texto"] for c in fallan)})
    elif cuentas:
        pruebas.append({"ok": True, "texto": f"Las cuentas cuadran{con_ia}: los productos suman el total y el IGV es el "
                                             "18 %. Ojo: cambiar la fecha o una cantidad no altera las sumas."})
    em = lec.get("emisor")
    pre = "Consulta al emisor (simulada" + (", con datos que leyó Claude" if em and em.get("ia") else "") + "): "
    if em and em.get("consultado"):
        pruebas.append({"ok": bool(em.get("encontrado") and em.get("coincide")), "texto": pre + em["texto"]})
    elif em:
        avisos.append(pre + em["texto"])
    if lec.get("ia_sugerido"):
        avisos.append("El OCR no leyó " + _y([NOMBRE_CAMPO[k] for k in lec["ia_sugerido"]])
                      + ": los leyó Claude (IA) en la imagen. Son una sugerencia: confírmelos antes de decidir.")
    elif asistente and asistente.get("estado") == "PENDIENTE" and asistente.get("automatico"):
        avisos.append("El OCR no leyó los datos clave: Claude (IA) los está leyendo en la imagen. Este resumen se "
                      "completará en cuanto termine.")
    if lectura is not None and (lec.get("error") or not cuentas):
        avisos.append("No se pudieron leer los montos del comprobante: compruebe las cuentas a mano.")
    avisos += avisos_captura(res, canal)

    if estado == "ERROR" or not res:
        return {"tono": "ambar", "puntos": [], "pruebas": pruebas, "avisos": avisos,
                "texto": f"{sujeto} no se pudo analizar. Pida el archivo original o una foto nueva, nítida y "
                         "completa, antes de decidir."}

    umbral = umbral_aplicado(res.get("calibracion"))
    cifra = f"{_pct(res.get('doc_score'))} frente a un umbral de {_pct(umbral)}"
    zs = zonas(res, lectura)
    contra = [p for p in pruebas if not p["ok"]]
    if not zs:
        texto = (f"{sujeto} no supera el umbral del detector ({cifra}), pero otras comprobaciones no cuadran "
                 "(abajo). El detector puede no ver una alteración bien hecha: revise los datos señalados antes de decidir."
                 if contra else
                 f"{sujeto} no supera el umbral ({cifra}) y el modelo no marcó zonas: no encontró evidencia de "
                 "alteración. Eso no prueba que sea auténtico; si el reclamo depende de un dato concreto, compruébelo en la imagen.")
        return {"tono": "rojo" if contra else "neutro", "texto": texto, "puntos": [], "pruebas": pruebas, "avisos": avisos}

    n = len(zs)
    supera = res.get("decision") == "REVISAR"
    if supera:
        frase = f"{sujeto} tiene una puntuación alta ({cifra}) y {_plural(n, 'zona posiblemente alterada', 'zonas posiblemente alteradas')}"
    else:
        frase = (f"{sujeto} no llega al umbral documental ({cifra}), pero el modelo marcó "
                 f"{_plural(n, 'zona con señales de edición', 'zonas con señales de edición')}")
    fuertes = [z for z in zs if not z["debil"]] or zs
    datos = list(dict.fromkeys(d for z in fuertes for d in z["datos"]))
    datos_ia = list(dict.fromkeys(z["dato_ia"] for z in fuertes if z.get("dato_ia")))
    if datos:
        frase += f" que {'cae' if n == 1 else 'caen'} sobre {_y(datos)}. Compruebe {'ese dato' if len(datos) == 1 else 'esos datos'} en la imagen antes de decidir."
    elif datos_ia:
        frase += (f". Según Claude (IA), debajo {'hay' if len(datos_ia) == 1 else 'están'} {_y(datos_ia)}. "
                  f"Compruébelo en la imagen antes de decidir.")
    elif lectura and lec.get("lineas"):
        if not any(z["sobre_texto"] for z in fuertes):
            frase += (f"{' que cae' if n == 1 else '; las principales caen'} sobre papel en blanco, sin texto. Puede ser un "
                      "retoque que no cambia el contenido (por ejemplo, borrar una mancha); confírmelo en la imagen antes de decidir.")
        else:
            frase += (", sobre texto impreso. Verifique si ese texto es un dato importante (monto, fecha, cantidad o "
                      "producto) antes de decidir.")
    else:
        frase += ". Verifique en la imagen si afectan a un dato importante (monto, fecha, cantidad o producto) antes de decidir."
    debiles = [z["n"] for z in zs if z["debil"]]
    if supera and debiles and len(debiles) < n:
        frase += (f" La zona {debiles[0]} es débil" if len(debiles) == 1 else f" Las zonas {_y([str(d) for d in debiles])} son débiles") \
                 + f" (la red sola no llega al umbral): puede{'' if len(debiles) == 1 else 'n'} ser falsa{'' if len(debiles) == 1 else 's'} alarma{'' if len(debiles) == 1 else 's'}."
    elif not supera:
        frase += " Ninguna llega sola al umbral: pueden ser alteraciones leves o falsas alarmas de la captura."
    puntos = []
    for z in zs:
        donde = (f"sobre {_y(z['datos'])}" if z["datos"] else
                 f"según Claude, {z['dato_ia']}" if z.get("dato_ia") else
                 "sin lectura" if z["sobre_texto"] is None else
                 f"{'sobre texto impreso' if z['sobre_texto'] else 'papel en blanco'}, {z['zona']}")
        puntos.append(f"Zona {z['n']} ({_pct(z['score'])}{', débil' if z['debil'] and supera else ''}): {donde}.")
    tono = "rojo" if supera or contra else "ambar"
    return {"tono": tono, "texto": frase, "puntos": puntos, "pruebas": pruebas, "avisos": avisos}


def bloque(a, *, canal: str | None = None, sujeto: str = "El comprobante", validacion: dict | None = None) -> dict:
    """Lo que las vistas de análisis y de reclamo añaden para el revisor: resumen, zonas, auditoría y asistente IA."""
    import json

    from . import asistente_ia
    res = json.loads(a.resultado_json) if a.resultado_json else None
    lec = json.loads(a.lectura_json) if a.lectura_json else None
    asis = json.loads(a.asistente_json) if getattr(a, "asistente_json", "") else None
    if asis and asis.get("estado") == "PENDIENTE" and not asistente_ia.en_curso(a.id):
        asis = {**asis, "estado": "ERROR", "error": "La consulta se interrumpió (¿se reinició el servidor?). Vuelva a pedirla."}
    listo = a.estado in ("COMPLETADO", "ERROR")
    vista = lectura_con_ia(lec, asis)
    return {
        "revision": resumen_revisor(res, vista, estado=a.estado, canal=canal, sujeto=sujeto, asistente=asis) if listo else None,
        "zonas": zonas(res, vista),
        "lectura_vista": vista,
        "auditoria": pasos_auditoria(res, lec, estado=a.estado, error=a.error or "", asistente=asis,
                                     validacion=validacion) if listo else [],
        "asistente": asis,
        "asistente_estado": asistente_ia.estado(),
    }


def validar_asistente(a) -> None:
    from fastapi import HTTPException

    from . import asistente_ia
    if a.estado != "COMPLETADO":
        raise HTTPException(409, "El comprobante debe estar analizado antes de pedir la segunda lectura.")
    e = asistente_ia.estado()
    if not e["disponible"]:
        raise HTTPException(503, e["motivo"])
    if asistente_ia.en_curso(a.id):
        raise HTTPException(409, "La segunda lectura ya está en curso.")


def _ms(t: dict, *claves) -> int | None:
    v = [t[k] for k in claves if k in t]
    return sum(v) if v else None


def pasos_auditoria(res: dict | None, lectura: dict | None, *, estado: str = "COMPLETADO", error: str = "",
                    asistente: dict | None = None, validacion: dict | None = None) -> list[dict]:
    """[{titulo, modulo, estado ok|aviso|error|pendiente, ms, detalle[]}]: el proceso de la Capa 4 paso a paso."""
    if not res:
        return [{"titulo": "Análisis del comprobante", "modulo": "Capa 4", "estado": "error" if estado == "ERROR" else "pendiente",
                 "ms": None, "detalle": [error or "Sin resultado."]}]
    t = res.get("tiempos_ms") or {}
    pre = res.get("preproceso") or {}
    cap = res.get("capture") or {}
    cal = res.get("calibracion") or {}
    geo = res.get("geometria") or {}
    ctx = res.get("context_module") or {}
    pasos = [
        {"titulo": "Entrada y decodificación", "modulo": "Pasos 1-2", "ms": _ms(t, "entrada_y_decodificacion"),
         "estado": "aviso" if pre.get("reescalado") or pre.get("convertido_a_jpeg95") else "ok",
         "detalle": [f"Formato original {pre.get('formato_original', '—')}"
                     + (" → convertido a JPEG 95" if pre.get("convertido_a_jpeg95") else "")
                     + (f" · reducido ×{pre['reescalado']}" if pre.get("reescalado") else ""),
                     f"{res.get('ancho')}×{res.get('alto')} px · SHA-256 {str(res.get('sha256_original', ''))[:16]}…"
                     + (" · JPEG entregado byte a byte" if pre.get("jpeg_intacto") else
                        " · hash recalculado sobre lo enviado" if pre.get("sha256_enviado") else ""),
                     "Coeficientes DCT leídos del flujo JPEG" if res.get("dct_real_jpeg") else
                     "Coeficientes DCT recalculados (sin lector JPEG): la puntuación puede variar"]},
        {"titulo": "Calidad de la captura", "modulo": "Módulo 1", "ms": _ms(t, "modulo1_captura"),
         "estado": "aviso" if cap.get("captura_degradada") or (cap.get("jpeg_quality_est") or 100) < CALIDAD_BAJA else "ok",
         "detalle": [f"Nitidez {cap.get('sharpness_lapvar') or 0:.0f} (mínimo 150) · ruido {cap.get('noise_std') or 0:.1f}",
                     f"Calidad JPEG estimada {cap.get('jpeg_quality_est') or 0:.0f}"
                     + (" · CANAL DE MENSAJERÍA / REGRABADO" if cap.get("canal_mensajeria") else "")
                     + (" · CAPTURA DEGRADADA" if cap.get("captura_degradada") else "")]},
        {"titulo": "Red FFDN (huellas de compresión)", "modulo": "Módulo 3", "ms": _ms(t, "modulo3_ffdn"), "estado": "ok",
         "detalle": [f"{geo.get('ventanas')} ventana(s) de {geo.get('tile')} px en {res.get('dispositivo')}"
                     + (f" · pico {res['pico_gpu_gib']} GiB" if res.get("pico_gpu_gib") else ""),
                     f"Temperatura {cal.get('temperature')} · perfil {res.get('perfil_modelo')}"]},
        {"titulo": "Regiones y contexto", "modulo": "Pasos 5-6 · Módulo 2", "ms": _ms(t, "regiones_y_contexto"), "estado": "ok",
         "detalle": [f"{_plural(res.get('n_regions', 0), 'región', 'regiones')} sobre el umbral de píxel {cal.get('pixel_threshold')}",
                     f"Contexto tardío: modo {ctx.get('mode')}" + (f" (α {ctx.get('alpha')})" if ctx.get("alpha") is not None else "")
                     + ("" if ctx.get("regiones_de_texto") is not False else " · sin regiones de texto para comparar")]},
        {"titulo": "Veredicto preliminar", "modulo": "Paso 7", "ms": _ms(t, "figuras"),
         "estado": "aviso" if res.get("decision") == "REVISAR" else "ok",
         "detalle": [f"Puntuación del documento {_pct(res.get('doc_score'))} frente al umbral documental {_pct(umbral_aplicado(cal))}" + (f" (operativo; calibrado {_pct(cal.get('doc_threshold_fpr5'))} a FPR 5 %)" if cal.get("umbral_origen") == "operativo" else " (calibrado, FPR 5 %)"),
                     "REVISAR: supera el umbral" if res.get("decision") == "REVISAR" else "SIN_EVIDENCIA: no supera el umbral",
                     "La decisión final es humana."]},
    ]
    lec = lectura or {}
    if lectura is not None:
        c = lec.get("campos") or {}
        leidos = [k for k in ("ruc", "serie", "fecha", "gravada", "igv", "total") if k in c]
        cuentas = lec.get("cuentas") or []
        em = lec.get("emisor") or {}
        pasos.append({"titulo": "Lectura del comprobante", "modulo": "OCR · cuentas · emisor",
                      "ms": round(lec["segundos"] * 1000) if lec.get("segundos") else None,
                      "estado": "error" if lec.get("error") else "aviso" if any(not x["ok"] for x in cuentas)
                      or (em.get("consultado") and not em.get("coincide", True)) else "ok",
                      "detalle": [lec["error"]] if lec.get("error") else [
                          f"{lec.get('motor')}: {len(lec.get('lineas') or [])} líneas leídas",
                          f"Campos: {', '.join(leidos) or 'ninguno'} · {len(c.get('items') or [])} producto(s)",
                          f"Cuentas: {sum(x['ok'] for x in cuentas)} de {len(cuentas)} cuadran" if cuentas else "Cuentas: sin importes suficientes",
                          f"Emisor (simulado): {em.get('texto', 'sin consulta')}"]})
    if asistente and asistente.get("estado") in ("LISTO", "ERROR", "PENDIENTE"):
        from .asistente_ia import NOMBRE_CAMPO
        puso = (lectura_con_ia(lectura, asistente) or {}).get("ia_sugerido") or []
        pasos.append({"titulo": "Segunda lectura con IA", "modulo": asistente.get("modelo", "Claude"),
                      "ms": asistente.get("ms"),
                      "estado": {"LISTO": "ok", "ERROR": "error", "PENDIENTE": "pendiente"}[asistente["estado"]],
                      "detalle": [("Automática: el OCR no leyó los datos clave" if asistente.get("automatico")
                                   else f"Pedida por {asistente.get('solicitado_por', '—')}"),
                                  *([f"Completó lo que no leyó el OCR: {', '.join(NOMBRE_CAMPO[k] for k in puso)} (sugerencia)"] if puso else []),
                                  asistente.get("error") or (asistente.get("resultado") or {}).get("resumen", "En curso…")]})
    pasos.append({"titulo": "Dictamen humano", "modulo": "Revisor", "ms": None,
                  "estado": "ok" if validacion else "pendiente",
                  "detalle": [f"{validacion['dictamen_texto']} · {validacion['revisor']}" if validacion else "Pendiente de dictamen."]})
    return pasos
