# CAPA: 6 · Presentación (informe de auditoría PDF/HTML)
"""Informe de auditoría técnica del comprobante (PDF con ReportLab y HTML con Jinja), siete secciones:

  1 Proceso de análisis · 2 Identificación y cadena de custodia · 3 Análisis forense (Capa 4) ·
  4 Procesamiento interno FFDN nivel por nivel · 5 Pruebas complementarias · 6 Hallazgos y conclusión ·
  7 Trazabilidad

`contexto()` reúne TODO lo que el informe dice ya formateado (listas de filas y figuras); el PDF y el HTML
solo lo maquetan, así dicen exactamente lo mismo. Diseño compacto A4: figuras en filas de 3-4, datos en
rejillas de dos columnas, tablas de cuerpo 7-8 pt.
"""
from __future__ import annotations

import io
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import Flowable, Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..capa5_persistencia.almacen import evidencia
from ..config import INSTITUCION, ZONA_HORARIA
from ..transversal.security import utc
from . import revision
from .interpretacion import DICTAMENES, umbral_aplicado

# ---------------------------------------------------------------- paleta
AZUL = "#1f3a5f"; TINTA = "#1b1f24"; GRAFITO = "#5b6270"; LINEA = "#d9d4c7"; FONDO = "#f4f2ec"
ROJO = "#b4361f"; AMBAR = "#a8651a"; VERDE = "#2f6b4f"; PIZARRA = "#2f5d7c"
NIVEL_COLOR = {"alto": ROJO, "medio": AMBAR, "consideracion": PIZARRA, "bajo": VERDE}
ESTADO_PASO = {"ok": (VERDE, "Correcto"), "aviso": (AMBAR, "Con avisos"), "error": (ROJO, "Falló"),
               "pendiente": ("#8a8f99", "Pendiente")}
ACCIONES = {"ANALISIS_SOLICITADO": "Análisis solicitado", "ANALISIS_COMPLETADO": "Análisis completado",
            "ANALISIS_VALIDADO": "Dictamen emitido", "REPORTE_DESCARGADO": "Informe generado",
            "ASISTENTE_IA": "Segunda lectura con IA", "ASISTENTE_IA_AUTOMATICO": "Segunda lectura con IA (automática)",
            "RECLAMO_REGISTRADO": "Reclamo registrado", "RECLAMO_ATENDIDO": "Reclamo respondido"}


# ---------------------------------------------------------------- formato
def fecha(dt, seg=False) -> str:
    if dt is None:
        return "—"
    if isinstance(dt, str):
        dt = datetime.fromisoformat(dt)
    return utc(dt).astimezone(ZoneInfo(ZONA_HORARIA)).strftime("%d/%m/%Y %H:%M" + (":%S" if seg else ""))


def n(v, d=2) -> str:
    """Número con coma decimal y espacio de millares (estilo peruano)."""
    if v is None:
        return "—"
    s = f"{float(v):,.{d}f}"
    return s.replace(",", " ").replace(".", ",")


def pct(v, d=1) -> str:
    """Fracción 0-1 como porcentaje."""
    return "—" if v is None else n(100 * float(v), d) + " %"


def ms(v) -> str:
    return "—" if v is None else (n(v / 1000, 2) + " s" if v >= 1000 else f"{int(v)} ms")


# ---------------------------------------------------------------- datos
FIG = {  # archivo -> leyenda
    "original.jpg": "Documento analizado (imagen RGB)",
    "superposicion.jpg": "Zonas marcadas por el detector (R-nn)",
    "mapa_calor.jpg": "Mapa de píxeles sospechosos (escala 0–1)",
    "n_captura_bordes.png": "Bordes (Canny 80/160)",
    "n_captura_residuo95.png": "Residuo al recomprimir a JPEG 95 (×15)",
    "n_entrada_mosaico.jpg": "Entrada RGB · ventana 1",
    "n_entrada_luminancia.png": "Luminancia Y · ventana 1",
    "n_entrada_dct_log.png": "Magnitud DCT |coef|·QT (log)",
    "n_entrada_dct_cuant.png": "Entrada DCT |coef| recortado 0–20",
    "n_entrada_histograma.png": "Histograma RGB normalizado",
    "n_mosaicos.jpg": "Recorrido en ventanas",
    "n_contexto_z.png": "Anomalía contextual z (gris: sin texto)",
    "n_mapa_probabilidad.png": "Probabilidad por píxel (FFDN)",
    "n_mascara_cruda.png": "Máscara cruda",
    "n_mascara_final.png": "Máscara final",
    "n_referencia.png": "Máscara de referencia (alteración real)",
    "comparacion_referencia.png": "Verde acierto · rojo falsa marca · azul omisión",
    "ela.png": "Nivel de error (ELA)",
    "ruido.png": "Ruido local",
}


def _figs(ev: Path, nombres, leyendas: dict | None = None) -> list[tuple[Path, str]]:
    leyendas = leyendas or {}
    return [(ev / x, leyendas.get(x, FIG.get(x, x))) for x in nombres if (ev / x).is_file()]


def contexto(a, eventos: list[dict], *, emitido_por: str = "", canal: str | None = None,
             sujeto: str = "El comprobante", ev: Path | None = None) -> dict:
    res = json.loads(a.resultado_json) if a.resultado_json else None
    i = json.loads(a.interpretacion_json) if a.interpretacion_json else None
    v = a.validacion
    extra = revision.bloque(a, canal=canal, sujeto=sujeto,
                            validacion={"dictamen_texto": DICTAMENES.get(v.dictamen, v.dictamen),
                                        "revisor": v.revisor.nombre} if v else None)
    ev = ev or evidencia(a.codigo)
    lec = extra["lectura_vista"]
    asis = extra["asistente"] if (extra["asistente"] or {}).get("estado") == "LISTO" else None
    t: dict = {"a": a, "res": res, "i": i, "v": v, "rv": extra["revision"], "asis": asis, "ev": ev,
               "codigo": a.codigo, "emitido": fecha(datetime.now(ZoneInfo(ZONA_HORARIA))), "emitido_por": emitido_por,
               "institucion": INSTITUCION, "dictamenes": DICTAMENES,
               "aviso_pendiente": None if v else ("Pendiente de validación humana: no utilice este resultado para tomar "
                                                  "decisiones hasta que un revisor autorizado emita su dictamen.")}
    # ---- cabecera
    if res and i:
        cal = res.get("calibracion") or {}
        umbral = umbral_aplicado(cal)
        t.update(termino=i["termino"], resumen=i["resumen"], color=NIVEL_COLOR.get(i.get("nivel"), TINTA),
                 decision=res["decision"], score=float(res["doc_score"]), umbral=umbral,
                 umbral_txt=pct(umbral), score_txt=pct(res["doc_score"]),
                 umbral_origen=("operativo; calibrado " + pct(cal.get("doc_threshold_fpr5")) + " a FPR 5 %")
                 if cal.get("umbral_origen") == "operativo" else "calibrado a FPR 5 %")
        t["kpis"] = [("Puntuación del documento", pct(res["doc_score"])), ("Umbral operativo", pct(umbral)),
                     ("Regiones localizadas", str(res["n_regions"])),
                     ("Área marcada", n(res.get("area_marcada_pct"), 3) + " %"),
                     ("Dictamen humano", DICTAMENES.get(v.dictamen, v.dictamen) if v else "Pendiente")]
    else:
        t.update(termino="El comprobante no se pudo analizar", resumen=a.error or "Sin resultado.", color=ROJO,
                 decision="ERROR", score=None, umbral=None, umbral_txt="—", score_txt="—", umbral_origen="", kpis=[])
    # ---- 1 proceso
    t["pasos"] = [{"n": k, "titulo": p["titulo"], "modulo": p["modulo"], "ms": ms(p["ms"]) if p["ms"] is not None else "",
                   "color": ESTADO_PASO.get(p["estado"], (TINTA, p["estado"]))[0],
                   "estado": ESTADO_PASO.get(p["estado"], (TINTA, p["estado"]))[1], "detalle": " · ".join(p["detalle"])}
                  for k, p in enumerate(extra["auditoria"], 1)]
    # ---- 2 custodia
    pre = (res or {}).get("preproceso") or {}
    desc_pre = ("Se analiza el archivo recibido tal cual (JPEG, sin recompresión)" if not pre.get("convertido_a_jpeg95")
                else f"{pre.get('formato_original', '—')} convertido a JPEG calidad 95 para la red")
    if pre.get("reescalado"):
        desc_pre += f" · reducido ×{pre['reescalado']}"
    t["custodia"] = [
        ("Documento", f"{a.tipo_documento}" + (f" · caso {a.referencia_caso}" if a.referencia_caso else ""), False),
        ("Expediente", a.codigo, False),
        ("Archivo recibido", a.nombre_archivo, False),
        ("Formato y tamaño", f"{pre.get('formato_original', '—')} · {n((pre.get('bytes_original') or 0) / 1024, 1)} KB · "
                             f"{pre.get('ancho_original', '—')} × {pre.get('alto_original', '—')} px", False),
        ("Recibido", f"{fecha(a.creado)} · {a.usuario.nombre}", False),
        ("Analizado", fecha(a.completado), False),
        ("Origen", {"web": "Portal web del cliente", "correo": "Correo electrónico", "whatsapp": "WhatsApp",
                    "tienda": "Tienda (presencial)"}.get(canal, "Carga en el sistema (Capa 2)"), False),
        ("Imagen analizada", f"{(res or {}).get('ancho', '—')} × {(res or {}).get('alto', '—')} px", False),
        ("SHA-256 del archivo recibido", a.sha256_original, True),
        ("SHA-256 de la imagen analizada", (res or {}).get("sha256_analizado", "—"), True),
        ("Preproceso (Capa 3)", desc_pre, True),
    ]
    if pre.get("sha256_enviado"):
        t["custodia"].append(("Entrega a la Capa 4",
                              "JPEG entregado byte a byte: el SHA-256 enviado coincide con el registrado al recibirlo"
                              if pre.get("jpeg_intacto") else
                              "Archivo regrabado por el preproceso (declarado); hash recalculado sobre los bytes enviados "
                              f"{pre['sha256_enviado']}", True))
    org = pre.get("origen") or {}
    if org:
        ex = org.get("exif") or {}
        cam = " ".join(x for x in (ex.get("fabricante"), ex.get("modelo")) if x)
        t["custodia"].append(("Revisión de origen (metadatos)",
                              f"Cámara: {cam or 'sin datos'} · programa: {ex.get('software') or 'sin datos'} · "
                              f"captura: {ex.get('fecha_captura') or '—'} · modificación: {ex.get('fecha_modificacion') or '—'} · "
                              f"calidad JPEG ≈ {n(org.get('calidad_jpeg_est'), 0)} · "
                              f"{'posible regrabado o mensajería' if org.get('canal_mensajeria') else 'sin señales de mensajería'}",
                              True))
        for ind in org.get("indicios") or []:
            t["custodia"].append(("Indicio de origen" + (" (aviso)" if ind.get("nivel") == "aviso" else ""), ind["texto"], True))
    if a.observaciones:
        t["custodia"].append(("Observaciones", a.observaciones, True))
    if not res:
        t.update(zonas=[], figs_forense=[], recortes=[], insp=None, captura_kv=[], inferencia_kv=[], tiempos=[],
                 regiones_ext=[], metricas=[], pruebas=[], figs_pruebas=[], hallazgos=[t["resumen"]],
                 recomendaciones=[], trazabilidad=[], eventos=eventos)
        return t
    # ---- 3 análisis forense
    cal = res.get("calibracion") or {}
    regs = {g["n"]: g for g in res.get("regions") or []}
    t["zonas"] = []
    for z in extra["zonas"]:
        g = regs.get(z["n"], {})
        x, y, w, h = z["bbox"]
        debajo = (", ".join(z["datos"]) if z["datos"] else f"según Claude: {z['dato_ia']}" if z.get("dato_ia") else
                  "sin lectura de texto" if z["sobre_texto"] is None else
                  ("texto impreso" if z["sobre_texto"] else "papel en blanco") + f" · {z['zona']}")
        t["zonas"].append({"n": f"R-{z['n']:02d}", "ubic": f"{x}, {y} · {w}×{h}", "area": f"{g.get('area', 0):,}".replace(",", " ")
                           + f" px ({n(g.get('area_pct'), 3)} %)", "red": pct(g.get("ffdn")),
                           "ctx": "—" if g.get("ctx") is None else pct(g["ctx"]), "score": pct(z["score"]),
                           "debajo": debajo + (" · débil: la red sola no llega al umbral" if z["debil"] and res["decision"] == "REVISAR" else "")})
    t["figs_forense"] = _figs(ev, ["original.jpg", "superposicion.jpg", "mapa_calor.jpg"])
    t["recortes"] = _figs(ev, [f"region_{g['n']:02d}.jpg" for g in (res.get("regions") or [])[:6]],
                          {f"region_{g['n']:02d}.jpg": f"R-{g['n']:02d} · {pct(g.get('score'))}" for g in res.get("regions") or []})
    t["nota_umbral"] = (f"La red asigna a cada píxel una probabilidad de alteración (calibrada con temperatura T = "
                        f"{n(cal.get('temperature'), 3)}). Los píxeles por encima de {n(cal.get('pixel_threshold'), 2)} forman "
                        f"regiones de al menos {((res.get('inspeccion') or {}).get('resumen') or {}).get('area_minima', 16)} px; "
                        f"cada región se puntúa combinando la red con la comparación contextual. La puntuación del documento "
                        f"es la de la región más alta y se compara con el umbral documental {pct(umbral_aplicado(cal))} "
                        f"({t['umbral_origen']}). Superarlo significa «revisar», no «fraude»: la decisión es humana.")
    # ---- 4 FFDN nivel por nivel
    insp = res.get("inspeccion") or {}
    t["insp"] = insp if insp and not insp.get("error") else None
    cap = res.get("capture") or {}
    geo = res.get("geometria") or {}
    if t["insp"]:
        c = insp["captura"]; r = insp["resumen"]
        t["captura_kv"] = [
            ("Tamaño", f"{res['ancho']} × {res['alto']} px · {n(c['megapixeles'], 2)} MP · {n(c['bytes'] / 1024, 0)} KB"),
            ("Tabla QT", f"{c['qt_procedencia']} · valores {c['qt_min']}–{c['qt_max']}"),
            ("Calidad JPEG estimada", n(cap.get("jpeg_quality_est"), 0)),
            ("Luminancia · contraste", f"{n(c['luminancia_media'], 1)} · σ {n(c['contraste_desviacion'], 1)}"),
            ("Nitidez (var. Laplaciano)", f"{n(cap.get('sharpness_lapvar'), 0)} (mínimo 150)"),
            ("Ruido (σ)", n(cap.get("noise_std"), 2)),
            ("Residuo de rejilla 8×8", n(cap.get("bag_residual"), 3)),
            ("Residuo de mediana", n(c["residuo_mediana_absoluto"], 2)),
            ("Residuo JPEG 95 medio", n(c["residuo_JPEG95_medio"], 3)),
            ("Fracción de bordes", pct(c["fraccion_bordes"], 3)),
            ("Iluminación media · rango", f"{n(cap.get('illum_mean'), 1)} · {n(cap.get('illum_range'), 1)}"),
            ("Canal de mensajería / regrabado", "Sí (calidad < 90 o lado < 600 px)" if cap.get("canal_mensajeria") else "No"),
            ("Captura degradada", "Sí" if cap.get("captura_degradada") else "No"),
        ]
        t["qt"] = c.get("qt")
        t["figs_captura"] = _figs(ev, ["original.jpg", "n_captura_bordes.png", "n_captura_residuo95.png"])
        t["figs_entrada"] = _figs(ev, ["n_entrada_mosaico.jpg", "n_entrada_luminancia.png", "n_entrada_dct_log.png",
                                       "n_entrada_dct_cuant.png", "n_entrada_histograma.png"])
        t["figs_mosaico"] = _figs(ev, ["n_mosaicos.jpg", "n_contexto_z.png"])
        t["mosaico_txt"] = (f"Imagen rellenada a {r['ancho_con_relleno']} × {r['alto_con_relleno']} px. "
                            f"{r['mosaicos']} ventana(s) de {r['lado_mosaico']} px con solape {r['solape']} px "
                            f"(sin ventanas hasta {r['lado_max_sin_mosaicos']} px de lado); {r['union']}. "
                            f"Comparación contextual (modo {r['modo_contexto']}): {r['regiones_texto']} regiones de texto, "
                            f"{n(r['contexto_cobertura_pct'], 1)} % de la página con contexto; "
                            f"{'modifica' if r['contexto_modifica_mascara'] else 'no modifica'} la máscara.")
        t["figs_salida"] = _figs(ev, ["n_mapa_probabilidad.png", "n_mascara_cruda.png", "n_mascara_final.png", "superposicion.jpg"],
                                 {"n_mapa_probabilidad.png": f"Probabilidad por píxel (T = {n(cal.get('temperature'), 2)})",
                                  "n_mascara_cruda.png": f"Máscara cruda (p > {n(cal.get('pixel_threshold'), 2)})",
                                  "n_mascara_final.png": f"Máscara final (regiones ≥ {r['area_minima']} px)",
                                  "superposicion.jpg": "Regiones sobre el documento"})
        extra_r = {x["n"]: x for x in insp.get("regiones") or []}
        t["regiones_ext"] = [{"n": f"R-{g['n']:02d}", "area": f"{g['area']:,}".replace(",", " "), "pag": n(g.get("area_pct"), 3),
                              "pm": n(extra_r.get(g["n"], {}).get("p_media"), 3), "px": n(extra_r.get(g["n"], {}).get("p_max"), 3),
                              "red": n(g.get("ffdn"), 3), "ctx": "—" if g.get("ctx") is None else n(g["ctx"], 3),
                              "z": n(extra_r.get(g["n"], {}).get("z_mediana"), 2),
                              "pxc": f"{extra_r.get(g['n'], {}).get('px_contexto', 0):,}".replace(",", " "),
                              "score": n(g.get("score"), 3)} for g in res.get("regions") or []]
        inf_extra = [("Píxeles marcados (cruda)", f"{r['pixeles_marcados_crudos']:,}".replace(",", " ")
                      + f" · {n(r['area_marcada_cruda_pct'], 3)} % · {r['componentes_crudos']} componente(s)"),
                     ("Píxeles marcados (final)", f"{r['pixeles_marcados_finales']:,}".replace(",", " ") + f" · {n(r['area_final_pct'], 3)} %")]
    else:
        t.update(captura_kv=[], qt=None, figs_captura=[], figs_entrada=[], figs_mosaico=[], mosaico_txt="", figs_salida=[],
                 regiones_ext=[])
        inf_extra = []
        t["insp_falta"] = ("Este análisis se hizo antes de la versión 2.5, que guarda los niveles internos de la red. "
                           "Vuelva a analizar el comprobante para obtener las figuras y tablas de esta sección. "
                           + (f"(Detalle: {insp['error']})" if insp.get("error") else ""))
    t["inferencia_kv"] = [
        ("Modelo", res.get("model_version") or "—"), ("Perfil", res.get("perfil_modelo") or "—"),
        ("Dispositivo", (res.get("dispositivo") or "—") + (f" · pico {n(res['pico_gpu_gib'], 2)} GiB" if res.get("pico_gpu_gib") else "")),
        ("Ventanas", f"{geo.get('ventanas', '—')} × {geo.get('tile', '—')} px · solape {geo.get('overlap', '—')}"),
        ("Calibración", f"T {n(cal.get('temperature'), 3)} · píxel {n(cal.get('pixel_threshold'), 2)} · "
                        f"{cal.get('etiqueta') or '—'} ({cal.get('fecha') or 'sin fecha'})" + ("" if cal.get("calibrada", True) else " · SIN CALIBRAR")),
        ("Probabilidad por píxel", f"máx. {n(res.get('prob_max'), 4)} · media {n(res.get('prob_media'), 4)}"),
        *inf_extra,
        ("Contexto", f"{(res.get('context_module') or {}).get('mode', '—')}"
                     + (f" · α {(res.get('context_module') or {}).get('alpha')}" if (res.get('context_module') or {}).get('alpha') is not None else "")),
        ("Lector DCT", "coeficientes reales del JPEG" if res.get("dct_real_jpeg") else "DCT recalculada (aproximada)"),
        ("Puntuación del documento", f"{pct(res['doc_score'], 2)} frente a {pct(umbral_aplicado(cal), 1)} → {res['decision']}"),
    ]
    tms = res.get("tiempos_ms") or {}
    etiquetas = [("entrada_y_decodificacion", "Entrada y decodificación (pasos 1-2)"), ("modulo1_captura", "Módulo 1 · captura"),
                 ("modulo3_ffdn", "Módulo 3 · inferencia FFDN"), ("regiones_y_contexto", "Regiones y contexto (pasos 5-6)"),
                 ("figuras", "Veredicto y figuras (paso 7)")]
    t["tiempos"] = [(e, ms(tms[k])) for k, e in etiquetas if k in tms]
    if t["insp"] and insp.get("ms") is not None:
        t["tiempos"].append(("Niveles internos para el informe", ms(insp["ms"])))
    if lec and lec.get("segundos"):
        t["tiempos"].append(("Lectura OCR y pruebas complementarias", ms(lec["segundos"] * 1000)))
    if asis and asis.get("ms"):
        t["tiempos"].append(("Segunda lectura con IA", ms(asis["ms"])))
    t["tiempos"].append(("Total Capa 4", ms(res.get("tiempo_ms"))))
    # 4.7 referencia
    t["metricas"] = []
    for m in (insp.get("metricas") if t["insp"] else None) or []:
        t["metricas"].append([m["mascara"], n(m["F1"], 3), n(m["IoU"], 3), n(m["precision"], 3), n(m["recall"], 3),
                              f"{m['TP']} / {m['FP']} / {m['FN']}"])
    mr = res.get("metricas_referencia_imagen")
    if mr and not t["metricas"]:
        t["metricas"].append(["final", n(mr.get("F1"), 3), n(mr.get("IoU"), 3), n(mr.get("precision"), 3),
                              n(mr.get("recall"), 3), f"{mr['TP']} / {mr['FP']} / {mr['FN']}"])
    t["figs_ref"] = _figs(ev, ["n_referencia.png", "comparacion_referencia.png"])
    # ---- 5 pruebas complementarias
    t["figs_pruebas"] = _figs(ev, ["ela.png", "ruido.png", "original.jpg"])
    q = cap.get("jpeg_quality_est")
    pr = [("Calidad JPEG estimada", n(q, 0),
           "Alta: conserva las huellas de compresión" if q and q >= revision.CALIDAD_BAJA and not cap.get("canal_mensajeria") else
           "Regrabado o mensajería: la recompresión borró huellas; pida el archivo original"),
          ("Nitidez (var. Laplaciano)", n(cap.get("sharpness_lapvar"), 0),
           "Desenfocada: resultado menos fiable" if (cap.get("sharpness_lapvar") or 999) < 150 else "Adecuada (≥ 150)"),
          ("Ruido (σ)", n(cap.get("noise_std"), 2), "Informativo: en papel térmico es normal 10–12"),
          ("Rejilla 8×8", n(cap.get("bag_residual"), 3),
           "Bloques JPEG visibles (> 1,1)" if (cap.get("bag_residual") or 0) > 1.1 else "Sin bloques marcados")]
    if lec:
        if lec.get("error") or lec.get("error_ocr"):
            pr.append(("Lectura OCR", "—", lec.get("error") or lec.get("error_ocr")))
        else:
            pr.append(("Lectura OCR", f"{len(lec.get('lineas') or [])} líneas", f"Motor {lec.get('motor', '—')}"))
        cp = lec.get("campos") or {}
        leidos = [(k, cp[k]) for k in ("ruc", "serie", "fecha", "gravada", "igv", "total") if k in cp]
        if leidos:
            pr.append(("Datos leídos", f"{len(leidos)} de 6", ", ".join(
                f"{k.upper() if k in ('ruc', 'igv') else k} {n(x['valor'], 2) if isinstance(x['valor'], (int, float)) else x['valor']}{' [IA]' if x.get('ia') else ''}" for k, x in leidos)))
        for x in lec.get("cuentas") or []:
            pr.append(("Cuentas", "Cuadra" if x["ok"] else "No cuadra", x["texto"] + (" [IA]" if x.get("ia") else "")))
        if lec.get("emisor"):
            em = lec["emisor"]
            pr.append(("Emisor (consulta simulada)", "No consultado" if not em.get("consultado") else
                       "Coincide" if em.get("coincide", True) else "Difiere",
                       lec["emisor"].get("texto", "")))
    if asis:
        o = asis["resultado"]
        pr.append(("Segunda lectura con IA", f"Atención {o.get('nivel_atencion', '—')}", o.get("resumen", "")))
    t["pruebas"] = pr
    # ---- 6 hallazgos
    h = [f"La puntuación del documento es {pct(res['doc_score'])} y {'supera' if res['decision'] == 'REVISAR' else 'no supera'} "
         f"el umbral documental {pct(umbral_aplicado(cal))}: decisión preliminar {res['decision'].replace('_', ' ')}."]
    if res["n_regions"]:
        z0 = t["zonas"][0]
        h.append(f"El detector localizó {res['n_regions']} región(es). La principal, {z0['n']}, puntúa {z0['score']} "
                 f"(red {z0['red']}, contexto {z0['ctx']}) y cae sobre: {z0['debajo']}.")
    else:
        h.append("El detector no localizó regiones por encima del umbral de píxel.")
    rv = t["rv"] or {}
    h += [("Correcto · " if p["ok"] else "Atención · ") + p["texto"] for p in rv.get("pruebas") or []]
    cons = (i or {}).get("consideraciones") or []
    h += cons or (rv.get("avisos") or [])   # las consideraciones ya cubren los avisos de captura, con más detalle
    if t["metricas"]:
        h.append(f"Contra la máscara de referencia: F1 {t['metricas'][-1][1]} e IoU {t['metricas'][-1][2]} (máscara final).")
    t["hallazgos"] = h
    t["lectura_revisor"] = rv.get("texto")
    t["recomendaciones"] = (i or {}).get("recomendaciones") or []
    # ---- 7 trazabilidad
    t["trazabilidad"] = [
        ("Modelo", res.get("model_version") or "—"),
        ("Calibración", f"umbral documental calibrado {pct(cal.get('doc_threshold_fpr5'))} (FPR 5 %) · aplicado "
                        f"{pct(umbral_aplicado(cal))} ({cal.get('umbral_origen', 'calibrado')})"),
        ("Ejecución", f"{res.get('dispositivo', '—')} · {ms(res.get('tiempo_ms'))} · completado {fecha(a.completado, True)}"),
        ("Informe", f"emitido {t['emitido']}" + (f" por {emitido_por}" if emitido_por else "")),
    ]
    t["eventos"] = eventos
    return t


def eventos_de(filas) -> list[dict]:
    return [{"creado": fecha(x.creado, True), "accion": ACCIONES.get(x.accion, x.accion.replace("_", " ").capitalize()),
             "detalle": x.detalle, "usuario": x.usuario_nombre or "portal"} for x in filas]


# ================================================================ PDF
_SUST = {"≥": ">=", "≤": "<=", "→": "->", "α": "alfa", "σ": "sigma", "✓": "", "✗": "", "≈": "~", "–": "-"}


def esc(t) -> str:
    s = str(t)
    for k, v in _SUST.items():
        s = s.replace(k, v)
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def estilos() -> dict:
    b = dict(fontName="Helvetica", fontSize=8.4, leading=10.8, textColor=colors.HexColor(TINTA))
    return {
        "p": ParagraphStyle("p", **b),
        "j": ParagraphStyle("j", **b, alignment=4),
        "s": ParagraphStyle("s", **{**b, "fontSize": 7.2, "leading": 9, "textColor": colors.HexColor(GRAFITO)}),
        "c": ParagraphStyle("c", **{**b, "fontSize": 6.8, "leading": 8.4, "textColor": colors.HexColor(GRAFITO), "alignment": 1}),
        "t": ParagraphStyle("t", **{**b, "fontSize": 7.4, "leading": 9.2}),
        "tb": ParagraphStyle("tb", **{**b, "fontName": "Helvetica-Bold", "fontSize": 7.4, "leading": 9.2}),
        "th": ParagraphStyle("th", **{**b, "fontName": "Helvetica-Bold", "fontSize": 6.8, "leading": 8.4,
                                      "textColor": colors.white}),
        "m": ParagraphStyle("m", **{**b, "fontName": "Courier", "fontSize": 7.4, "leading": 9.2}),
        "h3": ParagraphStyle("h3", **{**b, "fontName": "Helvetica-Bold", "fontSize": 8.6, "leading": 11,
                                      "textColor": colors.HexColor(AZUL), "spaceBefore": 7, "spaceAfter": 3,
                                      "keepWithNext": 1}),
        "li": ParagraphStyle("li", **b, leftIndent=13, bulletIndent=1, spaceAfter=1.5, bulletFontName="Helvetica-Bold",
                             bulletFontSize=8.4),
    }


def _lienzo(codigo: str, titulo: str):
    class Lienzo(rl_canvas.Canvas):
        def __init__(self, *a, **k):
            super().__init__(*a, **k)
            self._estados = []

        def showPage(self):
            self._estados.append(dict(self.__dict__))
            self._startPage()

        def save(self):
            total = len(self._estados)
            for st in self._estados:
                self.__dict__.update(st)
                self._marco(total)
                super().showPage()
            super().save()

        def _marco(self, total):
            W, H = A4
            self.saveState()
            self.setFillColor(colors.HexColor(AZUL)); self.rect(0, H - 11 * mm, W, 11 * mm, stroke=0, fill=1)
            self.setFillColor(colors.white); self.setFont("Helvetica-Bold", 10.5)
            self.drawString(14 * mm, H - 7.2 * mm, "ForenseDOC")
            self.setFont("Helvetica", 7.4)
            self.drawString(40 * mm, H - 7.2 * mm, esc(f"{titulo} · {INSTITUCION}"))
            self.setFont("Helvetica-Bold", 8.4); self.drawRightString(W - 14 * mm, H - 7.2 * mm, codigo)
            self.setStrokeColor(colors.HexColor(LINEA)); self.setLineWidth(0.6)
            self.line(14 * mm, 11 * mm, W - 14 * mm, 11 * mm)
            self.setFillColor(colors.HexColor(GRAFITO)); self.setFont("Helvetica", 6.6)
            self.drawString(14 * mm, 7.4 * mm, "Las regiones señaladas son sospechas para revisión, no prueba de fraude. "
                                               "La decisión final es humana.")
            self.setFont("Helvetica-Bold", 7); self.drawRightString(W - 14 * mm, 7.4 * mm, f"Página {self._pageNumber} de {total}")
            self.restoreState()
    return Lienzo


class Barra(Flowable):
    """Puntuación del documento frente al umbral, con escala 0-100 %."""

    def __init__(self, ancho, score, umbral, color):
        super().__init__()
        self.ancho, self.score, self.umbral, self.color = ancho, score, umbral, color
        self.height = 12 * mm

    def wrap(self, *_):
        return self.ancho, self.height

    def draw(self):
        c, w = self.canv, self.ancho
        y = 4.2 * mm; h = 3.2 * mm
        c.setFillColor(colors.HexColor("#ebe7dd")); c.roundRect(0, y, w, h, 1.5, stroke=0, fill=1)
        c.setFillColor(colors.HexColor(self.color)); c.roundRect(0, y, w * max(0.0, min(1.0, self.score)), h, 1.5, stroke=0, fill=1)
        xu = w * self.umbral
        c.setStrokeColor(colors.HexColor(TINTA)); c.setLineWidth(1.3); c.line(xu, y - 1.2 * mm, xu, y + h + 1.2 * mm)
        c.setFont("Helvetica-Bold", 7); c.setFillColor(colors.HexColor(TINTA))
        c.drawCentredString(xu, y + h + 2 * mm, esc(f"Umbral {pct(self.umbral)}"))
        c.setFont("Helvetica", 6.4); c.setFillColor(colors.HexColor(GRAFITO))
        for k in range(0, 101, 25):
            c.drawCentredString(w * k / 100 if 0 < k < 100 else (4 if k == 0 else w - 6), 0.6 * mm, f"{k} %")
        xs = w * max(0.0, min(1.0, self.score))
        etiqueta = esc(f"Documento {pct(self.score)}")
        c.setFont("Helvetica-Bold", 7)
        if xs > 30 * mm:   # dentro de la barra, en blanco
            c.setFillColor(colors.white); c.drawRightString(xs - 1.5 * mm, y + 0.9 * mm, etiqueta)
        else:              # a la derecha del relleno
            c.setFillColor(colors.HexColor(TINTA)); c.drawString(xs + 1.5 * mm, y + 0.9 * mm, etiqueta)


def _seccion(num, titulo, ancho):
    t = Table([[Paragraph(f"<font color='white'><b>{num}</b>&nbsp;&nbsp;{esc(titulo.upper())}</font>",
                          ParagraphStyle("sec", fontName="Helvetica-Bold", fontSize=8.6, leading=10.5))]], colWidths=[ancho])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(AZUL)), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3), ("LEFTPADDING", (0, 0), (-1, -1), 6)]))
    t.spaceBefore = 9; t.spaceAfter = 5; t._pegar = True
    return t


def _kv(filas, ancho, s, cols=2):
    """Rejilla clave/valor en `cols` columnas; filas con completo=True ocupan todo el ancho."""
    kw = 31 * mm if cols == 2 else 40 * mm
    vw = (ancho - cols * kw) / cols
    data, spans, fila = [], [], []
    for item in filas:
        k, v = item[0], item[1]
        completo = len(item) > 2 and item[2]
        if completo:
            if fila:
                data.append(fila + [""] * (2 * cols - len(fila))); fila = []
            data.append([Paragraph(esc(k), s["s"]), Paragraph(esc(v), s["m"] if "SHA" in k else s["t"])] + [""] * (2 * cols - 2))
            spans.append(("SPAN", (1, len(data) - 1), (-1, len(data) - 1)))
            continue
        fila += [Paragraph(esc(k), s["s"]), Paragraph(esc(v), s["t"])]
        if len(fila) == 2 * cols:
            data.append(fila); fila = []
    if fila:
        data.append(fila + [""] * (2 * cols - len(fila)))
    t = Table(data, colWidths=[kw, vw] * cols)
    st = [("VALIGN", (0, 0), (-1, -1), "TOP"), ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor(LINEA)),
          ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    for c in range(cols):
        st.append(("BACKGROUND", (2 * c, 0), (2 * c, -1), colors.HexColor(FONDO)))
    t.setStyle(TableStyle(st + spans))
    return t


def _tabla(cabecera, filas, anchos, s, num_desde=None):
    data = [[Paragraph(esc(c), s["th"]) for c in cabecera]]
    for f in filas:
        data.append([x if isinstance(x, Flowable) else Paragraph(esc(x), s["t"]) for x in f])
    t = Table(data, colWidths=anchos, repeatRows=1)
    st = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(AZUL)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LINEBELOW", (0, 1), (-1, -1), 0.4, colors.HexColor(LINEA)),
          ("TOPPADDING", (0, 0), (-1, -1), 2.2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.2),
          ("LEFTPADDING", (0, 0), (-1, -1), 3.5), ("RIGHTPADDING", (0, 0), (-1, -1), 3.5)]
    for k in range(2, len(data), 2):
        st.append(("BACKGROUND", (0, k), (-1, k), colors.HexColor("#faf9f5")))
    t.setStyle(TableStyle(st))
    return t


class _Num:
    def __init__(self):
        self.k = 0

    def __call__(self):
        self.k += 1
        return f"F-{self.k:02d}"


def _fila_figs(figs, ancho, alto, s, num, extra=None):
    """Figuras en una fila, misma altura máxima, con leyenda numerada. `extra`: flowables adicionales (p. ej. tabla QT)."""
    celdas = []
    items = list(figs) + ([("__extra__", e) for e in extra] if extra else [])
    if not items:
        return Spacer(1, 0)
    cw = ancho / len(items)
    from PIL import Image as PIL
    for f in items:
        if f[0] == "__extra__":
            flow, ley = f[1]
            celdas.append([flow, Paragraph(f"<b>{num()}</b> {esc(ley)}", s["c"])])
            continue
        path, ley = f
        with PIL.open(path) as im:
            w, h = im.size
        k = min((cw - 6) / w, alto / h)
        celdas.append([Image(str(path), width=w * k, height=h * k), Paragraph(f"<b>{num()}</b> {esc(ley)}", s["c"])])
    t = Table([celdas], colWidths=[cw] * len(celdas))
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
                           ("LEFTPADDING", (0, 0), (-1, -1), 2), ("RIGHTPADDING", (0, 0), (-1, -1), 2),
                           ("TOPPADDING", (0, 0), (-1, -1), 1), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def _celda_figura(flows):
    """Envuelve [imagen, leyenda] en una tabla de una columna para usarla dentro de otra fila."""
    t = Table([[f] for f in flows])
    t.setStyle(TableStyle([("ALIGN", (0, 0), (-1, -1), "CENTER"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 0), ("TOPPADDING", (0, 0), (-1, -1), 1),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 1)]))
    return t


def _tabla_qt(qt, lado, s):
    vals = [v for fila in qt for v in fila]
    lo, hi = min(vals), max(vals) or 1
    c = lado / 8
    t = Table([[str(v) for v in fila] for fila in qt], colWidths=[c] * 8, rowHeights=[c] * 8)
    st = [("FONT", (0, 0), (-1, -1), "Helvetica", 6.2), ("ALIGN", (0, 0), (-1, -1), "CENTER"),
          ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("GRID", (0, 0), (-1, -1), 0.3, colors.white),
          ("TOPPADDING", (0, 0), (-1, -1), 0), ("BOTTOMPADDING", (0, 0), (-1, -1), 0)]
    for r, fila in enumerate(qt):
        for k, v in enumerate(fila):
            g = 0.25 + 0.7 * (v - lo) / max(hi - lo, 1)
            st.append(("BACKGROUND", (k, r), (k, r), colors.Color(g, g, g)))
            st.append(("TEXTCOLOR", (k, r), (k, r), colors.white if g < 0.6 else colors.black))
    t.setStyle(TableStyle(st))
    return t


def portada(t, s, ancho, titulo, subtitulo) -> list:
    E = []
    cab = Table([[[Paragraph(f"<font size='7' color='{GRAFITO}'><b>INFORME DE AUDITORÍA TÉCNICA</b></font>", s["p"]),
                   Paragraph(f"<font face='Times-Bold' size='16'>{esc(titulo)}</font>",
                             ParagraphStyle("tt", fontName="Times-Bold", fontSize=16, leading=19, spaceBefore=2)),
                   Paragraph(esc(subtitulo), s["s"])],
                  [Paragraph(f"<font color='{t['color']}' size='10.5'><b>{esc(t['termino'].upper())}</b></font>",
                             ParagraphStyle("v", fontName="Helvetica-Bold", fontSize=10.5, leading=12.5, alignment=1)),
                   Spacer(1, 2),
                   Paragraph(f"<font face='Courier-Bold' size='9' color='{t['color']}'>{esc(t['decision'].replace('_', ' '))}</font>"
                             f"<br/><font size='6.4' color='{GRAFITO}'>DECISIÓN PRELIMINAR · LA FINAL ES HUMANA</font>",
                             ParagraphStyle("v2", fontName="Helvetica", fontSize=7, leading=10, alignment=1))]]],
                colWidths=[ancho - 62 * mm, 62 * mm])
    cab.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (0, 0), 0),
                             ("BOX", (1, 0), (1, 0), 1.6, colors.HexColor(t["color"])),
                             ("BACKGROUND", (1, 0), (1, 0), colors.HexColor("#fdfbf7")),
                             ("TOPPADDING", (1, 0), (1, 0), 6), ("BOTTOMPADDING", (1, 0), (1, 0), 6)]))
    E.append(cab)
    if t["kpis"]:
        k = Table([[Paragraph(f"<font face='Helvetica-Bold' size='11.5'>{esc(v)}</font><br/>"
                              f"<font size='6.4' color='{GRAFITO}'>{esc(e.upper())}</font>",
                              ParagraphStyle("k", fontName="Helvetica", fontSize=8, leading=12)) for e, v in t["kpis"]]],
                  colWidths=[ancho / len(t["kpis"])] * len(t["kpis"]))
        k.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor(LINEA)),
                               ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor(LINEA)),
                               ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(FONDO)),
                               ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4)]))
        E += [Spacer(1, 6), k, Spacer(1, 4), Barra(ancho, t["score"], t["umbral"], t["color"])]
    txt = t.get("lectura_revisor") or t["resumen"]
    caja = Table([[Paragraph(f"<b>Resumen para el revisor.</b> {esc(txt)}", s["j"])]], colWidths=[ancho])
    caja.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor(t["color"])),
                              ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf7f0")),
                              ("LEFTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 5),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 5)]))
    E += [Spacer(1, 4), caja]
    if t.get("aviso_pendiente") and t["res"]:
        E += [Spacer(1, 3), Paragraph(f"<font color='{ROJO}'><b>{esc(t['aviso_pendiente'])}</b></font>", s["s"])]
    return E


def secciones(t, s, ancho, pre="") -> list:
    """Secciones 1-7. `pre` antepone una letra a la numeración (anexo del informe de reclamo)."""
    E, num = [], _Num()
    sec = lambda k, x: _seccion(f"{pre}{k}", x, ancho)  # noqa: E731
    # 1
    E.append(sec(1, "Proceso de análisis"))
    filas = [[Paragraph(f"<font color='{p['color']}'><b>●</b></font> <b>{p['n']}. {esc(p['titulo'])}</b><br/>"
                        f"<font size='6.6' color='{GRAFITO}'>{esc(p['modulo'])}</font>", s["t"]),
              Paragraph(esc(p["detalle"]), s["t"]), Paragraph(p["ms"], s["t"]),
              Paragraph(f"<font color='{p['color']}'><b>{p['estado']}</b></font>", s["t"])] for p in t["pasos"]]
    E.append(_tabla(["Etapa", "Qué se hizo y qué resultó", "Tiempo", "Estado"], filas,
                    [44 * mm, ancho - 44 * mm - 32 * mm, 14 * mm, 18 * mm], s))
    # 2
    E += [sec(2, "Identificación y cadena de custodia"), _kv(t["custodia"], ancho, s)]
    if not t["res"]:
        E += [sec(3, "Resultado"), Paragraph(esc(t["resumen"]), s["p"])]
        E += _seccion_7(t, s, ancho, sec)
        return pegar(E)
    # 3
    E.append(sec(3, "Análisis forense (Capa 4)"))
    if pre:   # en el anexo no hay portada con la barra
        E.append(Barra(ancho, t["score"], t["umbral"], t["color"]))
    f = _fila_figs(t["figs_forense"], ancho, 92 * mm, s, num)
    if f:
        E += [Spacer(1, 3), f]
    if t["recortes"]:
        E += [Paragraph("Ampliación de las zonas", s["h3"]),
              _fila_figs(t["recortes"], ancho * min(1, len(t["recortes"]) / 5) if len(t["recortes"]) < 5 else ancho, 30 * mm, s, num)]
    if t["zonas"]:
        E.append(Paragraph("Zonas localizadas", s["h3"]))
        E.append(_tabla(["Zona", "Ubicación x, y · w×h", "Área", "Red", "Contexto", "Puntuación", "Qué hay debajo"],
                        [[z["n"], z["ubic"], z["area"], z["red"], z["ctx"], Paragraph(f"<b>{z['score']}</b>", s["t"]), z["debajo"]]
                         for z in t["zonas"]],
                        [13 * mm, 29 * mm, 27 * mm, 14 * mm, 15 * mm, 17 * mm, ancho - 115 * mm], s))
    E += [Spacer(1, 3), Paragraph(f"<b>Cómo leer el umbral.</b> {esc(t['nota_umbral'])}", s["s"])]
    # 4
    E.append(sec(4, "Procesamiento interno FFDN nivel por nivel"))
    if t["insp"]:
        E.append(Paragraph("4.1 Condiciones de captura", s["h3"]))
        E.append(_fila_figs(t["figs_captura"], ancho, 62 * mm, s, num))
        E += [Spacer(1, 3), _kv(t["captura_kv"], ancho, s)]
        E.append(Paragraph("4.2 Entradas de la red FFDN", s["h3"]))
        qt = [(_tabla_qt(t["qt"], 30 * mm, s), "Tabla de cuantización QT 8×8")] if t.get("qt") else []
        E.append(_fila_figs(t["figs_entrada"][:3], ancho, 46 * mm, s, num))
        E.append(_fila_figs(t["figs_entrada"][3:], ancho, 40 * mm, s, num, extra=qt))
        bloque = [Paragraph("4.3 Recorrido en ventanas y comparación contextual", s["h3"]),
                  _fila_figs(t["figs_mosaico"], ancho, 62 * mm, s, num), Paragraph(esc(t["mosaico_txt"]), s["s"])]
        E.append(KeepTogether(bloque))
        E.append(Paragraph("4.4 Salida de la red y regiones", s["h3"]))
        E.append(_fila_figs(t["figs_salida"], ancho, 52 * mm, s, num))
        if t["regiones_ext"]:
            E += [Spacer(1, 3), _tabla(["Región", "Área px", "% pág.", "p media", "p máx.", "Red", "Contexto", "z mediana",
                                        "Px con contexto", "Puntuación"],
                                       [[r["n"], r["area"], r["pag"], r["pm"], r["px"], r["red"], r["ctx"], r["z"], r["pxc"],
                                         Paragraph(f"<b>{r['score']}</b>", s["t"])] for r in t["regiones_ext"]],
                                       [ancho / 10] * 10, s)]
    else:
        E.append(Paragraph(esc(t.get("insp_falta", "")), s["s"]))
    kv = _kv(t["inferencia_kv"], ancho * 0.62, s, cols=1)
    tm = _tabla(["Etapa", "Tiempo"], [[e, x] for e, x in t["tiempos"]], [ancho * 0.36 - 30 * mm, 26 * mm], s)
    par = Table([[[Paragraph("4.5 Resumen de la inferencia", s["h3"]), kv],
                  [Paragraph("4.6 Tiempos por etapa", s["h3"]), tm]]], colWidths=[ancho * 0.62 + 2, ancho * 0.38 - 2])
    par.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                             ("RIGHTPADDING", (0, 0), (0, 0), 6), ("RIGHTPADDING", (1, 0), (1, 0), 0)]))
    E.append(par)
    if t["metricas"]:
        E.append(Paragraph("4.7 Comparación con la máscara de referencia", s["h3"]))
        E.append(_tabla(["Máscara", "F1", "IoU", "Precisión", "Recobrado", "TP / FP / FN"], t["metricas"],
                        [ancho - 110 * mm, 16 * mm, 16 * mm, 18 * mm, 20 * mm, 40 * mm], s))
        f = _fila_figs(t["figs_ref"], ancho * 0.66, 55 * mm, s, num)
        if f:
            E += [Spacer(1, 3), f]
    # 5
    E.append(sec(5, "Pruebas complementarias"))
    f = _fila_figs(t["figs_pruebas"], ancho, 62 * mm, s, num)
    if f:
        E.append(f)
    E += [Spacer(1, 3), _tabla(["Prueba", "Resultado", "Interpretación"], [list(x) for x in t["pruebas"]],
                               [40 * mm, 30 * mm, ancho - 70 * mm], s)]
    # 6
    E.append(sec(6, "Hallazgos y conclusión"))
    E += [Paragraph(esc(x), s["li"], bulletText=f"{k}.") for k, x in enumerate(t["hallazgos"], 1)]
    concl = [Paragraph(f"<font color='{t['color']}' size='10.5'><b>{esc(t['termino'])}</b></font>", s["p"]),
             Spacer(1, 2), Paragraph(esc(t["resumen"]), s["j"])]
    if t["recomendaciones"]:
        concl += [Spacer(1, 3), Paragraph("<b>Recomendación</b>", s["p"])] + \
                 [Paragraph(esc(x), s["li"], bulletText="•") for x in t["recomendaciones"]]
    caja = Table([[concl]], colWidths=[ancho])
    caja.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, colors.HexColor(t["color"])),
                              ("LINEBEFORE", (0, 0), (0, 0), 4, colors.HexColor(t["color"])),
                              ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fdfaf6")),
                              ("LEFTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, -1), 6),
                              ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    v = t["v"]
    if v:
        izq = Paragraph(f"<font size='6.6' color='{GRAFITO}'>DICTAMEN DEL REVISOR</font><br/><font face='Times-Bold' size='12'>"
                        f"{esc(DICTAMENES.get(v.dictamen, v.dictamen))}</font><br/>{esc(v.comentario or 'Sin comentarios.')}", s["p"])
        der = Paragraph(f"<font size='6.6' color='{GRAFITO}'>REVISOR</font><br/>{esc(v.revisor.nombre)} ({esc(v.revisor.usuario)})<br/>"
                        f"{fecha(v.creado)}<br/><br/>______________________________<br/><font size='6.6'>Firma</font>", s["p"])
    else:
        izq = Paragraph(f"<font size='6.6' color='{GRAFITO}'>DICTAMEN DEL REVISOR</font><br/><font face='Times-Bold' size='12'>Pendiente</font><br/>"
                        "[  ] Fraude confirmado&nbsp;&nbsp;&nbsp;[  ] Alteración sin intención fraudulenta<br/>"
                        "[  ] Sin alteración (falsa alarma)&nbsp;&nbsp;&nbsp;[  ] No concluyente", s["p"])
        der = Paragraph("<br/>______________________________<br/><font size='6.6'>Nombre y firma del revisor</font><br/><br/>"
                        "______________________________<br/><font size='6.6'>Fecha</font>", s["p"])
    dv = Table([[izq, der]], colWidths=[ancho * 0.6, ancho * 0.4])
    dv.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, colors.HexColor(TINTA)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LINEBEFORE", (1, 0), (1, 0), 0.4, colors.HexColor(LINEA)),
                            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                            ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    E += [Spacer(1, 5), KeepTogether([caja, Spacer(1, 5), dv])]
    E += _seccion_7(t, s, ancho, sec)
    return pegar(E)


def pegar(E: list) -> list:
    """Une cada título (sección o subtítulo) con el bloque que le sigue, para que no quede solo al pie de página."""
    out, k = [], 0
    while k < len(E):
        f = E[k]
        es_titulo = getattr(f, "_pegar", False) or (isinstance(f, Paragraph) and f.style.name == "h3")
        if es_titulo and k + 1 < len(E):
            grupo = [f]
            while k + 1 < len(E) and (getattr(grupo[-1], "_pegar", False) or isinstance(grupo[-1], Spacer) or
                                      (isinstance(grupo[-1], Paragraph) and grupo[-1].style.name == "h3")):
                k += 1; grupo.append(E[k])
            out.append(KeepTogether(grupo))
        else:
            out.append(f)
        k += 1
    return out


def _seccion_7(t, s, ancho, sec):
    E = [sec(7, "Trazabilidad")]
    if t["trazabilidad"]:
        E.append(_kv(t["trazabilidad"], ancho, s, cols=1))
    if t["eventos"]:
        E += [Paragraph("Bitácora de eventos", s["h3"]),
              _tabla(["Fecha y hora", "Evento", "Detalle", "Usuario"],
                     [[e["creado"], e["accion"], e["detalle"], e["usuario"]] for e in t["eventos"]],
                     [28 * mm, 34 * mm, ancho - 84 * mm, 22 * mm], s)]
    return E


def documento(flowables, codigo, titulo) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=14 * mm, rightMargin=14 * mm, topMargin=16 * mm,
                            bottomMargin=15 * mm, title=f"{titulo} {codigo}", author="ForenseDOC")
    doc.build(flowables, canvasmaker=_lienzo(codigo, titulo))
    return buf.getvalue()


ANCHO = A4[0] - 28 * mm


def pdf(t) -> bytes:
    s = estilos()
    a = t["a"]
    E = portada(t, s, ANCHO, f"Revisión del comprobante {a.codigo}",
                f"{a.tipo_documento} · {a.nombre_archivo} · recibido {fecha(a.creado)} · informe emitido {t['emitido']}")
    E += secciones(t, s, ANCHO)
    return documento(E, a.codigo, "Informe de auditoría técnica")


# ================================================================ HTML
def _env():
    from jinja2 import Environment, FileSystemLoader, select_autoescape
    return Environment(loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
                       autoescape=select_autoescape(["html"]))


def imagenes_html(t) -> dict:
    """Data URI de cada figura que el informe usa (el HTML es autocontenido)."""
    import base64
    claves = ("figs_forense", "recortes", "figs_captura", "figs_entrada", "figs_mosaico", "figs_salida", "figs_ref", "figs_pruebas")
    out = {}
    for k in claves:
        for p, _ in t.get(k) or []:
            if p.name not in out:
                mime = "image/png" if p.suffix == ".png" else "image/jpeg"
                out[p.name] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
    return out


def html(t) -> str:
    return _env().get_template("informe_tecnico.html").render(t=t, img=imagenes_html(t), fecha=fecha)


def css_con_ambito(ambito: str = ".anexo") -> str:
    """Los estilos del informe limitados a un contenedor (para incrustar el anexo en otro HTML sin alterar su diseño)."""
    import re
    css = (Path(__file__).resolve().parent / "templates" / "_estilo_informe.html").read_text(encoding="utf-8")
    css = re.sub(r"\{#.*?#\}", "", css, flags=re.S).replace("<style>", "").replace("</style>", "")   # sin comentarios Jinja

    def prefijar(sel: str) -> str:
        out = []
        for x in sel.split(","):
            x = x.strip()
            if x in (":root", "body", "*"):
                out.append(ambito if x != "*" else f"{ambito} *")
            else:
                out.append(f"{ambito} {x}")
        return ",".join(out)

    def bloque(texto: str) -> str:
        res, k = [], 0
        while k < len(texto):
            m = re.compile(r"\s*([^{}]+)\{").match(texto, k)
            if not m:
                break
            cab = m.group(1).strip(); k = m.end()
            if cab.startswith("@page"):
                fin = texto.index("}", k); k = fin + 1; continue
            if cab.startswith("@media"):
                prof, j = 1, k
                while prof:
                    prof += {"{": 1, "}": -1}.get(texto[j], 0); j += 1
                res.append(f"{cab}{{{bloque(texto[k:j - 1])}}}"); k = j; continue
            fin = texto.index("}", k)
            res.append(f"{prefijar(cab)}{{{texto[k:fin]}}}"); k = fin + 1
        return "\n".join(res)
    return bloque(css)
