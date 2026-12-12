# CAPA: 6 · Presentación (informes del reclamo e informe v2.4)
"""Informe del análisis en HTML (autocontenido) y PDF (ReportLab, sin dependencias del sistema)."""
from __future__ import annotations

import base64
import io
import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from ..capa5_persistencia.almacen import evidencia
from ..capa5_persistencia.models import Analisis
from ..config import INSTITUCION, ZONA_HORARIA
from ..transversal.security import utc
from .interpretacion import DICTAMENES

_env = Environment(loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
                   autoescape=select_autoescape(["html"]))

TINTA = colors.HexColor("#1b1f24"); GRAFITO = colors.HexColor("#5b6270"); LINEA = colors.HexColor("#ddd7cb")
NIVEL_COLOR = {"alto": "#b4361f", "medio": "#a8651a", "consideracion": "#2f5d7c", "bajo": "#2f6b4f"}


def _fecha(dt) -> str:
    if dt is None:
        return "—"
    return utc(dt).astimezone(ZoneInfo(ZONA_HORARIA)).strftime("%d/%m/%Y %H:%M")


def _fmt(v) -> str:
    return "—" if v is None else f"{v:.1f} %"


def _datos(a: Analisis):
    r = json.loads(a.resultado_json)
    i = json.loads(a.interpretacion_json)
    ev = evidencia(a.codigo)
    return r, i, ev


def html(a: Analisis) -> str:
    from . import informe_tecnico as it
    return it.html(it.contexto(a, []))


def html_v24(a: Analisis) -> str:
    r, i, ev = _datos(a)
    img = {}
    for p in ev.iterdir():
        mime = "image/png" if p.suffix == ".png" else "image/jpeg"
        img[p.name] = f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()
    v = a.validacion
    return _env.get_template("reporte.html").render(
        a=a, r=r, i=i, m=r.get("metricas_referencia_imagen"), v=v, img=img, fmt=_fmt,
        dictamenes=DICTAMENES, institucion=INSTITUCION, fecha=_fecha(a.completado or a.creado),
        fecha_val=_fecha(v.creado) if v else "")


def _contexto_reclamo(r, d: dict) -> dict:
    a = r.analisis
    res = json.loads(a.resultado_json) if a.resultado_json else None
    i = json.loads(a.interpretacion_json) if a.interpretacion_json else None
    lec = json.loads(a.lectura_json) if a.lectura_json else None
    for h in d["historial"]:
        h["creado_txt"] = _fecha(datetime.fromisoformat(h["creado"])) if h.get("creado") else "—"
    from . import revision
    v = a.validacion
    extra = revision.bloque(a, canal=r.canal, sujeto=f"La boleta del reclamo {r.codigo}",
                            validacion={"dictamen_texto": DICTAMENES.get(v.dictamen, v.dictamen),
                                        "revisor": v.revisor.nombre} if v else None)
    asis = extra["asistente"] if (extra["asistente"] or {}).get("estado") == "LISTO" else None
    lec = extra["lectura_vista"] or lec   # completada por Claude donde el OCR no leyó (marcado «ia»)
    return {"r": r, "d": d, "a": a, "res": res, "i": i, "lec": lec, "v": v, "ev": evidencia(a.codigo),
            "rv": extra["revision"], "zs": extra["zonas"], "pasos": extra["auditoria"], "asis": asis}


def html_reclamo(r, d: dict) -> str:
    ctx = _contexto_reclamo(r, d)
    img = {}
    ev = ctx.pop("ev")
    for nombre in ("superposicion.jpg", "mapa_calor.jpg", "ela.png", "ruido.png"):
        p = ev / nombre
        if p.is_file():
            img[nombre] = f"data:{'image/png' if p.suffix == '.png' else 'image/jpeg'};base64," + base64.b64encode(p.read_bytes()).decode()
    from . import informe_tecnico as it
    tt = it.contexto(r.analisis, [], canal=r.canal, sujeto=f"La boleta del reclamo {r.codigo}") \
        if r.analisis.estado in ("COMPLETADO", "ERROR") else None
    return _env.get_template("reporte_reclamo.html").render(
        **ctx, t=tt, css_anexo=it.css_con_ambito() if tt else "", img={**img, **(it.imagenes_html(tt) if tt else {})}, fmt=_fmt, fecha=_fecha, dictamenes=DICTAMENES, institucion=INSTITUCION,
        emitido=_fecha(datetime.now(ZoneInfo(ZONA_HORARIA))))


COLOR_RES = {"PROCEDE": "#2f6b4f", "NO_PROCEDE": "#b4361f", "FALTA_INFO": "#a8651a"}


TONO_COLOR = {"rojo": "#b4361f", "ambar": "#a8651a", "neutro": "#2f6b4f"}
ESTADO_PASO = {"ok": ("#2f6b4f", "correcto"), "aviso": ("#a8651a", "con avisos"), "error": ("#b4361f", "falló"),
               "pendiente": ("#8a8f99", "pendiente")}


def pdf_reclamo(r, d: dict) -> bytes:
    ctx = _contexto_reclamo(r, d)
    a, res, i, lec, v, ev = ctx["a"], ctx["res"], ctx["i"], ctx["lec"], ctx["v"], ctx["ev"]
    rv, zs, pasos, asis = ctx["rv"], ctx["zs"], ctx["pasos"], ctx["asis"]
    s = _estilos()
    buf = io.BytesIO()
    ancho = A4[0] - 36 * mm

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(TINTA); canvas.setLineWidth(1.2)
        canvas.line(18 * mm, A4[1] - 14 * mm, A4[0] - 18 * mm, A4[1] - 14 * mm)
        canvas.setFont("Times-Bold", 11); canvas.setFillColor(TINTA)
        canvas.drawString(18 * mm, A4[1] - 12 * mm, "ForenseDOC")
        canvas.setFont("Helvetica", 7.5); canvas.setFillColor(GRAFITO)
        canvas.drawString(40 * mm, A4[1] - 12 * mm, INSTITUCION)
        canvas.drawRightString(A4[0] - 18 * mm, A4[1] - 12 * mm, f"Reclamo {d['codigo']}")
        canvas.drawString(18 * mm, 10 * mm, "El modelo señala zonas para revisión; no prueba fraude. Resolución: humana. Correos simulados.")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm,
                            bottomMargin=16 * mm, title=f"Reclamo {d['codigo']}", author="ForenseDOC")
    E = [Paragraph("Informe de atención del reclamo", s["t"]),
         Paragraph(f"{_esc(d['tipo_reclamo_texto'])} · {_esc(d['canal_texto'])} · recibido {_fecha(r.creado)}", s["sub"]),
         Spacer(1, 10)]
    if d["estado"] == "RESPONDIDO":
        col = COLOR_RES.get(d["resolucion"], "#1b1f24"); sello = d["resolucion_texto"].upper(); bajo = "RESOLUCIÓN DEL REVISOR"
    else:
        col = "#2f5d7c"; sello = "EN REVISIÓN"; bajo = f"VENCE {_fecha(r.vence)}"
    cab = Table([[Paragraph(f"<font face='Times-Bold' size='14'>{_esc(d['cliente_nombre'])}</font><br/><br/>"
                            f"<i>«{_esc(d['motivo'])}»</i>", s["p"]),
                  Paragraph(f"<font face='Courier-Bold' size='11' color='{col}'>{_esc(sello)}</font><br/>"
                            f"<font size='6.5' color='#5b6270'>{_esc(bajo)}</font>", s["p"])]],
                colWidths=[ancho - 50 * mm, 50 * mm])
    cab.setStyle(TableStyle([("BOX", (1, 0), (1, 0), 2, colors.HexColor(col)), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                             ("ALIGN", (1, 0), (1, 0), "CENTER"), ("LEFTPADDING", (0, 0), (0, 0), 0)]))
    E.append(cab)

    def tabla_kv(filas):
        t = Table([[Paragraph(k, s["small"]), Paragraph(_esc(x), s["p"])] for k, x in filas], colWidths=[40 * mm, ancho - 40 * mm])
        t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        return t

    E.append(Paragraph("1 · DATOS DEL RECLAMO", s["h2"]))
    filas = [("Cliente", d["cliente_nombre"] + (f" · Doc. {d['cliente_documento']}" if d["cliente_documento"] else "")),
             ("Correo", d["cliente_correo"]), ("Tipo", d["tipo_reclamo_texto"])]
    if d["monto_reclamado"] is not None:
        filas.append(("Monto reclamado", f"S/ {d['monto_reclamado']:.2f}"))
    filas += [("Canal", f"{d['canal_texto']} · registrado por {d['registrado_por']}"),
              ("Recibido · plazo", f"{_fecha(r.creado)} · vence {_fecha(r.vence)}{' · VENCIDO' if d['vencido'] else ''}"),
              ("Comprobante", f"{a.nombre_archivo} · análisis {a.codigo}")]
    E.append(tabla_kv(filas))

    if rv:
        col = TONO_COLOR.get(rv["tono"], "#1b1f24")
        caja = [Paragraph(_esc(rv["texto"]), ParagraphStyle("rv", parent=s["p"], fontSize=10.5, leading=15))]
        caja += [Paragraph(_esc(p), s["li"], bulletText="•") for p in rv["puntos"]]
        caja += [Paragraph(f"<font color='{'#2f6b4f' if p['ok'] else '#b4361f'}'><b>{'Correcto' if p['ok'] else 'Atención'}</b></font> · {_esc(p['texto'])}",
                           s["li"]) for p in rv["pruebas"]]
        caja += [Paragraph(f"<font color='#a8651a'>Aviso:</font> {_esc(x)}", s["small"]) for x in rv["avisos"]]
        t = Table([[caja]], colWidths=[ancho])
        t.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor(col)),
                               ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#faf7f0")),
                               ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8),
                               ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        E += [Paragraph("2 · RESUMEN PARA EL REVISOR", s["h2"]), t,
              Paragraph("Lo que encontró el sistema, dicho en palabras: indica qué mirar, no decide.", s["small"])]

    E.append(Paragraph("3 · VERIFICACIÓN DEL COMPROBANTE · MODELO FFDN", s["h2"]))
    if a.estado == "ERROR" or not i:
        E.append(Paragraph(f"<b>El comprobante no se pudo analizar.</b> {_esc(a.error or '')}", s["p"]))
    else:
        c = i["certeza"]
        E.append(Paragraph(f"<font color='{NIVEL_COLOR.get(i['nivel'])}' size='13' face='Times-Bold'>{_esc(i['termino'])}</font>", s["p"]))
        E.append(Paragraph(_esc(i["resumen"]), s["p"]))
        cifras = Table([[Paragraph(f"<font face='Courier-Bold' size='13'>{_fmt(c.get('certeza_pct'))}</font><br/><font size='7' color='#5b6270'>CERTEZA (F1)</font>", s["p"]),
                         Paragraph(f"<font face='Courier-Bold' size='13'>{_fmt(c.get('IoU_pct'))}</font><br/><font size='7' color='#5b6270'>IoU</font>", s["p"]),
                         Paragraph(f"<font face='Courier-Bold' size='13'>{_fmt(c.get('puntuacion_documento_pct'))}</font><br/><font size='7' color='#5b6270'>PUNTUACIÓN · UMBRAL {_fmt(c.get('umbral_documental_pct'))}</font>", s["p"]),
                         Paragraph(f"<font face='Courier-Bold' size='13'>{res['n_regions']}</font><br/><font size='7' color='#5b6270'>REGIONES</font>", s["p"])]],
                       colWidths=[ancho / 4] * 4)
        cifras.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINEA), ("INNERGRID", (0, 0), (-1, -1), 0.6, LINEA)]))
        E += [Spacer(1, 6), cifras, Spacer(1, 6)]
        figs = [f for f in (_img(ev / "superposicion.jpg", ancho / 2 - 4, 95 * mm), _img(ev / "mapa_calor.jpg", ancho / 2 - 4, 95 * mm)) if f]
        if figs:
            E.append(Table([figs], colWidths=[ancho / 2] * len(figs)))
        figs = [f for f in (_img(ev / "ela.png", ancho / 2 - 4, 80 * mm), _img(ev / "ruido.png", ancho / 2 - 4, 80 * mm)) if f]
        if figs:
            E += [Spacer(1, 4), Table([figs], colWidths=[ancho / 2] * len(figs))]
        E.append(Paragraph("E-01 Regiones · E-02 Mapa de la red · E-03 Nivel de error (ELA) · E-04 Ruido local", s["small"]))
        if zs:
            filas_z = [["Zona", "Puntuación", "Qué hay debajo", ""]]
            for z in zs:
                debajo = (", ".join(z["datos"]) if z["datos"] else "—" if z["sobre_texto"] is None else
                          ("texto impreso · " if z["sobre_texto"] else "papel en blanco · ") + z["zona"])
                filas_z.append([f"R-{z['n']:02d}", _fmt(100 * z["score"]) if z["score"] is not None else "—",
                                Paragraph(_esc(debajo), s["small"]),
                                "débil" if z["debil"] and res["decision"] == "REVISAR" else ""])
            tz = Table(filas_z, colWidths=[16 * mm, 24 * mm, ancho - 56 * mm, 16 * mm], repeatRows=1)
            tz.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), GRAFITO),
                                    ("FONT", (0, 1), (1, -1), "Courier", 8.5), ("FONT", (3, 1), (3, -1), "Helvetica-Bold", 7.5),
                                    ("TEXTCOLOR", (3, 1), (3, -1), colors.HexColor("#a8651a")),
                                    ("LINEBELOW", (0, 0), (-1, 0), 1, TINTA), ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINEA),
                                    ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            E += [Spacer(1, 8), tz]

    E.append(Paragraph("4 · LECTURA DE LA BOLETA", s["h2"]))
    if not lec or lec.get("error"):
        E.append(Paragraph(_esc((lec or {}).get("error") or "No hay lectura de texto para este comprobante."), s["p"]))
    else:
        cp = lec.get("campos") or {}
        marca = lambda k: " [IA]" if (cp.get(k) or {}).get("ia") else ""  # noqa: E731
        val = lambda k, f=None: ((f(cp[k]["valor"]) if f else str(cp[k]["valor"])) + marca(k)) if k in cp else "no leído"  # noqa: E731
        if lec.get("error_ocr"):
            E.append(Paragraph(f"OCR: {_esc(lec['error_ocr'])}", s["small"]))
        E.append(tabla_kv([("RUC del emisor", val("ruc")), ("Serie y número", val("serie")), ("Fecha", val("fecha")),
                           ("Total", val("total", lambda x: f"S/ {x:.2f}")),
                           ("Productos leídos", str(len(cp.get("items") or [])) + (" [IA]" if any(it.get("ia") for it in cp.get("items") or []) else ""))]))
        if cp.get("items"):
            filas_i = [["Cant.", "Descripción", "Importe"]] + [
                [str(it.get("cantidad") if it.get("cantidad") is not None else "—"),
                 Paragraph(_esc(it["descripcion"]) + (" <font color='#3d5a73'>[IA]</font>" if it.get("ia") else ""), s["small"]),
                 f"{it['importe']:.2f}"] for it in cp["items"]]
            for k, nombre in (("gravada", "Op. gravada"), ("igv", "IGV"), ("total", "TOTAL")):
                if k in cp:
                    filas_i.append(["", nombre + marca(k), f"{cp[k]['valor']:.2f}"])
            ti = Table(filas_i, colWidths=[16 * mm, ancho - 46 * mm, 30 * mm], repeatRows=1)
            ti.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), GRAFITO),
                                    ("FONT", (0, 1), (-1, -1), "Courier", 8.5), ("ALIGN", (2, 0), (2, -1), "RIGHT"),
                                    ("LINEBELOW", (0, 0), (-1, 0), 1, TINTA), ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINEA)]))
            E += [Spacer(1, 6), ti, Spacer(1, 6)]
        for x in lec.get("cuentas") or []:
            col = "#2f6b4f" if x["ok"] else "#b4361f"
            E.append(Paragraph(f"<font color='{col}'><b>{'Cuadra' if x['ok'] else 'No cuadra'}</b></font>{' [IA]' if x.get('ia') else ''} · {_esc(x['texto'])}", s["li"], bulletText="•"))
        if lec.get("emisor"):
            E.append(Paragraph(f"<b>Consulta al emisor (simulada{', con datos leídos por IA' if lec['emisor'].get('ia') else ''}):</b> {_esc(lec['emisor']['texto'])}", s["li"], bulletText="•"))
        for g in lec.get("regiones") or []:
            if g.get("datos"):
                E.append(Paragraph(f"R-{g['n']:02d} cae sobre {_esc(', '.join(g['datos']))}", s["li"], bulletText="•"))
            elif g.get("dato_ia"):
                E.append(Paragraph(f"R-{g['n']:02d}: según Claude, {_esc(g['dato_ia'])} [IA]", s["li"], bulletText="•"))
        E.append(Paragraph("Lectura automática (OCR): puede confundir caracteres; los números se confirman en la imagen."
                           + (" [IA] = dato que el OCR no leyó y que leyó Claude en la imagen: es una sugerencia, se confirma en la imagen."
                              if lec.get("ia_sugerido") else ""), s["small"]))

    if asis:
        o = asis["resultado"]
        E.append(Paragraph("5 · SEGUNDA LECTURA CON IA (NOTA DE APOYO, NO ES UN DICTAMEN)", s["h2"]))
        E.append(Paragraph(f"<b>Atención {_esc(o['nivel_atencion'])}.</b> {_esc(o['resumen'])}", s["p"]))
        if o["datos_verificados"]:
            filas_d = [["Dato", "OCR", "En la imagen", ""]] + [
                [Paragraph(_esc(x["campo"]), s["small"]), Paragraph(_esc(x["lectura_ocr"]), s["mono"]),
                 Paragraph(_esc(x["en_imagen"]), s["mono"]), "igual" if x["coincide"] else "DIFIERE"] for x in o["datos_verificados"]]
            td = Table(filas_d, colWidths=[36 * mm, (ancho - 54 * mm) / 2, (ancho - 54 * mm) / 2, 18 * mm], repeatRows=1)
            td.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), GRAFITO),
                                    ("LINEBELOW", (0, 0), (-1, 0), 1, TINTA), ("LINEBELOW", (0, 1), (-1, -1), 0.3, LINEA),
                                    ("FONT", (3, 1), (3, -1), "Helvetica-Bold", 7.5)]))
            E += [Spacer(1, 6), td]
        E += [Paragraph(f"<b>{_esc(x['zona'])}:</b> {_esc(x['observacion'])}", s["li"], bulletText="•") for x in o["observaciones"]]
        if o["que_revisar"]:
            E.append(Paragraph("<b>Qué comprobar antes de dictaminar:</b>", s["p"]))
            E += [Paragraph(_esc(x), s["li"], bulletText="–") for x in o["que_revisar"]]
        E.append(Paragraph(f"{_esc(asis.get('modelo_respondio') or asis['modelo'])} (Anthropic) · pedida por "
                           f"{_esc(asis['solicitado_por'])} · {_fecha(datetime.fromisoformat(asis['solicitado']))}. "
                           f"Limitaciones: {_esc(o['limitaciones'])}", s["small"]))

    bloque = [Paragraph("6 · DICTAMEN HUMANO SOBRE EL COMPROBANTE", s["h2"])]
    if v:
        val_t = [[Paragraph(f"<font size='7' color='#5b6270'>DICTAMEN</font><br/><font face='Times-Bold' size='13'>"
                            f"{_esc(DICTAMENES.get(v.dictamen, v.dictamen))}</font><br/>{_esc(v.comentario or 'Sin comentarios.')}", s["p"]),
                  Paragraph(f"<font size='7' color='#5b6270'>REVISOR</font><br/>{_esc(v.revisor.nombre)} ({_esc(v.revisor.usuario)})"
                            f"<br/>{_fecha(v.creado)}<br/><br/><br/>______________________<br/><font size='7'>Firma</font>", s["p"])]]
    else:
        val_t = [[Paragraph("<font size='7' color='#5b6270'>DICTAMEN</font><br/><font face='Times-Bold' size='13'>Pendiente</font>", s["p"]),
                  Paragraph("<br/><br/>______________________<br/><font size='7'>Nombre y firma del revisor</font>", s["p"])]]
    tv = Table(val_t, colWidths=[ancho * 0.58, ancho * 0.42])
    tv.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, TINTA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    bloque.append(tv)
    E.append(KeepTogether(bloque))

    E.append(Paragraph("7 · RESOLUCIÓN Y RESPUESTA AL CLIENTE", s["h2"]))
    if d["estado"] == "RESPONDIDO":
        E.append(Paragraph(f"<font color='{COLOR_RES.get(d['resolucion'])}'><b>{_esc(d['resolucion_texto'])}</b></font> · "
                           f"{_esc(d['revisor'] or '')} · {_fecha(r.respondido)}", s["p"]))
        for c in d["correos"]:
            caja = Table([[Paragraph(f"Para {_esc(c['para'])} · {_esc(c['asunto'])} · {_esc(c['enviado'])}"
                                     f"{' · <b>correo simulado (registrado, no enviado)</b>' if c['modo'] == 'SIMULADO' else ''}", s["small"])],
                          [Paragraph(_esc(c["cuerpo"]).replace("\n", "<br/>"), s["p"])]], colWidths=[ancho])
            caja.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINEA), ("LINEBELOW", (0, 0), (-1, 0), 0.6, LINEA),
                                      ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
            E += [Spacer(1, 6), caja]
    else:
        E.append(Paragraph("<b>Reclamo pendiente de respuesta.</b> Un revisor autorizado debe dictaminar el comprobante y resolver el reclamo.", s["p"]))

    if i:
        E.append(Paragraph("8 · RECOMENDACIONES DEL SISTEMA", s["h2"]))
        E += [Paragraph(_esc(x), s["li"], bulletText="•") for x in (i.get("consideraciones") or []) + (i.get("recomendaciones") or [])]

    if pasos:
        E.append(Paragraph("9 · AUDITORÍA TÉCNICA · PASO A PASO", s["h2"]))
        filas_p = []
        for n, p in enumerate(pasos, 1):
            col, txt = ESTADO_PASO.get(p["estado"], ("#1b1f24", p["estado"]))
            filas_p.append([Paragraph(f"<font face='Courier-Bold' color='{col}'>{n}</font>", s["p"]),
                            Paragraph(f"<b>{_esc(p['titulo'])}</b> <font color='#5b6270' size='7.5'>· {_esc(p['modulo'])}"
                                      f"{' · ' + str(p['ms']) + ' ms' if p['ms'] is not None else ''} · "
                                      f"<font color='{col}'>{txt}</font></font><br/>"
                                      + "<br/>".join(f"<font size='8' color='#5b6270'>{_esc(x)}</font>" for x in p["detalle"]), s["p"])])
        tp = Table(filas_p, colWidths=[8 * mm, ancho - 8 * mm])
        tp.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        E.append(tp)

    E.append(Paragraph("10 · TRAZABILIDAD", s["h2"]))
    t = Table([[Paragraph(h["creado_txt"], s["mono"]),
                Paragraph(f"<b>{_esc(h['accion'].replace('_', ' ').lower().capitalize())}</b> · {_esc(h['detalle'])} ({_esc(h['usuario'])})", s["small"])]
               for h in d["historial"]] or [["—", "—"]], colWidths=[30 * mm, ancho - 30 * mm])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    E.append(t)
    E.append(Spacer(1, 6))
    E.append(tabla_kv([("SHA-256 del comprobante", a.sha256_original)] +
                      ([("Versión del modelo", f"{res['model_version']} · {res['dispositivo']} · {res['tiempo_ms']} ms")] if res else [])))
    # anexo: el informe de auditoría técnica completo del comprobante (secciones A1-A7)
    if a.estado in ("COMPLETADO", "ERROR"):
        from reportlab.platypus import PageBreak

        from . import informe_tecnico as it
        tt = it.contexto(a, [], canal=r.canal, sujeto=f"La boleta del reclamo {r.codigo}")
        E += [PageBreak(), Paragraph("Anexo · Auditoría técnica del comprobante", s["t"]),
              Paragraph(f"{_esc(a.codigo)} · {_esc(a.nombre_archivo)}", s["sub"])]
        E += it.secciones(tt, it.estilos(), ancho, pre="A")
    doc.build(E, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()


# ---------------- PDF ----------------
def _estilos():
    base = dict(fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=TINTA)
    return {
        "t": ParagraphStyle("t", fontName="Times-Bold", fontSize=21, leading=25, textColor=TINTA, spaceAfter=2),
        "sub": ParagraphStyle("sub", **{**base, "textColor": GRAFITO}),
        "h2": ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=8.5, leading=11, textColor=GRAFITO,
                             spaceBefore=14, spaceAfter=6),
        "p": ParagraphStyle("p", **base, alignment=TA_LEFT),
        "small": ParagraphStyle("small", **{**base, "fontSize": 8, "leading": 10.5, "textColor": GRAFITO}),
        "mono": ParagraphStyle("mono", **{**base, "fontName": "Courier", "fontSize": 8, "leading": 10.5}),
        "li": ParagraphStyle("li", **base, leftIndent=10, bulletIndent=0),
    }


def _img(path: Path, ancho: float, alto_max: float):
    if not path.is_file():
        return None
    from PIL import Image as PIL
    with PIL.open(path) as im:
        w, h = im.size
    f = min(ancho / w, alto_max / h)
    return Image(str(path), width=w * f, height=h * f)


def _esc(t) -> str:
    return (str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def pdf(a: Analisis) -> bytes:
    from . import informe_tecnico as it
    return it.pdf(it.contexto(a, []))


def pdf_v24(a: Analisis) -> bytes:
    r, i, ev = _datos(a)
    s = _estilos()
    buf = io.BytesIO()
    ancho = A4[0] - 36 * mm
    color = colors.HexColor(NIVEL_COLOR.get(i["nivel"], "#1b1f24"))

    def pie(canvas, doc):
        canvas.saveState()
        canvas.setStrokeColor(TINTA); canvas.setLineWidth(1.2)
        canvas.line(18 * mm, A4[1] - 14 * mm, A4[0] - 18 * mm, A4[1] - 14 * mm)
        canvas.setFont("Times-Bold", 11); canvas.setFillColor(TINTA)
        canvas.drawString(18 * mm, A4[1] - 12 * mm, "ForenseDOC")
        canvas.setFont("Helvetica", 7.5); canvas.setFillColor(GRAFITO)
        canvas.drawString(40 * mm, A4[1] - 12 * mm, INSTITUCION)
        canvas.drawRightString(A4[0] - 18 * mm, A4[1] - 12 * mm, f"Expediente {a.codigo}")
        canvas.drawString(18 * mm, 10 * mm, "Región señalada = sospechosa para revisión, no prueba de fraude. Decisión final: humana.")
        canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Página {doc.page}")
        canvas.restoreState()

    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=20 * mm,
                            bottomMargin=16 * mm, title=f"Informe {a.codigo}", author="ForenseDOC")
    E = []
    E.append(Paragraph("Informe técnico preliminar", s["t"]))
    E.append(Paragraph(f"{_esc(a.tipo_documento)}{' · Caso ' + _esc(a.referencia_caso) if a.referencia_caso else ''} · "
                       f"{_esc(a.nombre_archivo)} · {_fecha(a.completado or a.creado)}", s["sub"]))
    E.append(Spacer(1, 10))
    veredicto = Table([[Paragraph(f"<font color='{NIVEL_COLOR.get(i['nivel'])}' size='15' face='Times-Bold'>{_esc(i['termino'])}</font>"
                                  f"<br/><br/>{_esc(i['resumen'])}", s["p"]),
                        Paragraph(f"<font face='Courier-Bold' size='10' color='{NIVEL_COLOR.get(i['nivel'])}'>"
                                  f"{'REVISAR' if r['decision'] == 'REVISAR' else 'SIN EVIDENCIA'}</font><br/>"
                                  f"<font size='6.5' color='#5b6270'>DECISIÓN FINAL: HUMANA</font>", s["p"])]],
                      colWidths=[ancho - 46 * mm, 46 * mm])
    veredicto.setStyle(TableStyle([("BOX", (1, 0), (1, 0), 2, color), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                   ("ALIGN", (1, 0), (1, 0), "CENTER"), ("LEFTPADDING", (0, 0), (0, 0), 0)]))
    E.append(veredicto)
    E.append(Spacer(1, 10))
    c = i["certeza"]
    fuente = "medida" if c["fuente"] == "IMAGEN" else "estimada"
    cifras = Table([[Paragraph(f"<font face='Courier-Bold' size='15'>{_fmt(c.get('certeza_pct'))}</font><br/>"
                               f"<font size='7' color='#5b6270'>CERTEZA (F1) · {fuente.upper()}</font>", s["p"]),
                     Paragraph(f"<font face='Courier-Bold' size='15'>{_fmt(c.get('IoU_pct'))}</font><br/>"
                               f"<font size='7' color='#5b6270'>IoU</font>", s["p"]),
                     Paragraph(f"<font face='Courier-Bold' size='15'>{_fmt(c.get('puntuacion_documento_pct'))}</font><br/>"
                               f"<font size='7' color='#5b6270'>PUNTUACIÓN DEL DOCUMENTO</font>", s["p"]),
                     Paragraph(f"<font face='Courier-Bold' size='15'>{r['n_regions']}</font><br/>"
                               f"<font size='7' color='#5b6270'>REGIONES</font>", s["p"])]],
                   colWidths=[ancho / 4] * 4)
    cifras.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, LINEA), ("INNERGRID", (0, 0), (-1, -1), 0.6, LINEA),
                                ("TOPPADDING", (0, 0), (-1, -1), 7), ("BOTTOMPADDING", (0, 0), (-1, -1), 7)]))
    E.append(cifras)
    E.append(Paragraph(f"{_esc(c['etiqueta'])}. {_esc(c['nota'])}", s["small"]))
    if not a.validacion:
        aviso = Table([[Paragraph("<b>Pendiente de validación humana.</b> No utilice este resultado para tomar "
                                  "decisiones hasta que un revisor autorizado emita su dictamen.", s["p"])]],
                      colWidths=[ancho])
        aviso.setStyle(TableStyle([("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor("#b4361f")),
                                   ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fbf1ec"))]))
        E += [Spacer(1, 8), aviso]

    E.append(Paragraph("EVIDENCIA VISUAL", s["h2"]))
    figs = [_img(ev / "superposicion.jpg", ancho / 2 - 4, 105 * mm), _img(ev / "mapa_calor.jpg", ancho / 2 - 4, 105 * mm)]
    E.append(Table([[f for f in figs if f]], colWidths=[ancho / 2] * len([f for f in figs if f])))
    E.append(Paragraph("E-01 Regiones para revisión · E-02 Mapa por píxel de la red (escala fija 0–1)", s["small"]))
    comp = _img(ev / "comparacion_referencia.png", ancho / 2, 80 * mm)
    if comp:
        E += [Spacer(1, 6), comp, Paragraph("E-03 Verde: acierto · Rojo: marca sin alteración · Azul: alteración omitida", s["small"])]

    if r["regions"]:
        E.append(Paragraph("REGIONES LOCALIZADAS", s["h2"]))
        filas = [["N.º", "x, y", "Tamaño", "Área %", "Red", "Contexto", "Puntuación"]]
        for g in r["regions"]:
            filas.append([f"{g['n']:02d}", f"{g['bbox'][0]}, {g['bbox'][1]}", f"{g['bbox'][2]}×{g['bbox'][3]}",
                          f"{g['area_pct']:.3f}", f"{g['ffdn']:.3f}", "—" if g.get("ctx") is None else f"{g['ctx']:.3f}",
                          f"{g['score']:.3f}"])
        t = Table(filas, colWidths=[12 * mm, 28 * mm, 24 * mm, 20 * mm, 20 * mm, 22 * mm, 24 * mm], repeatRows=1)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("TEXTCOLOR", (0, 0), (-1, 0), GRAFITO),
                               ("FONT", (0, 1), (-1, -1), "Courier", 8), ("LINEBELOW", (0, 0), (-1, 0), 1, TINTA),
                               ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINEA), ("ALIGN", (3, 0), (-1, -1), "RIGHT")]))
        E.append(t)
        crops = [_img(ev / f"region_{g['n']:02d}.jpg", ancho / 4 - 4, 32 * mm) for g in r["regions"][:8]]
        crops = [x for x in crops if x]
        for k in range(0, len(crops), 4):
            fila = crops[k:k + 4]
            E += [Spacer(1, 4), Table([fila], colWidths=[ancho / 4] * len(fila))]

    m = r.get("metricas_referencia_imagen")
    if m:
        E.append(Paragraph("MÉTRICAS CONTRA LA MÁSCARA DE REFERENCIA", s["h2"]))
        t = Table([["IoU", "F1", "Precisión", "Recall", "Región principal", "TP / FP / FN"],
                   [_fmt(c.get("IoU_pct")), _fmt(c.get("F1_pct")), _fmt(c.get("precision_pct")), _fmt(c.get("recall_pct")),
                    "—" if m.get("region_principal_acierta") is None else ("acierta" if m["region_principal_acierta"] else "no acierta"),
                    f"{m['TP']} / {m['FP']} / {m['FN']}"]], colWidths=[ancho / 6] * 6)
        t.setStyle(TableStyle([("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 7.5), ("FONT", (0, 1), (-1, 1), "Courier", 8.5),
                               ("LINEBELOW", (0, 0), (-1, 0), 1, TINTA)]))
        E.append(t)

    if i["consideraciones"]:
        E.append(Paragraph("CONSIDERACIONES", s["h2"]))
        E += [Paragraph(_esc(x), s["li"], bulletText="•") for x in i["consideraciones"]]
    E.append(Paragraph("RECOMENDACIONES", s["h2"]))
    E += [Paragraph(_esc(x), s["li"], bulletText="•") for x in i["recomendaciones"]]

    v = a.validacion
    bloque = [Paragraph("VALIDACIÓN HUMANA", s["h2"])]
    if v:
        val = [[Paragraph(f"<font size='7' color='#5b6270'>DICTAMEN</font><br/><font face='Times-Bold' size='13'>"
                          f"{_esc(DICTAMENES.get(v.dictamen, v.dictamen))}</font><br/>{_esc(v.comentario or 'Sin comentarios.')}", s["p"]),
                Paragraph(f"<font size='7' color='#5b6270'>REVISOR</font><br/>{_esc(v.revisor.nombre)} ({_esc(v.revisor.usuario)})"
                          f"<br/>{_fecha(v.creado)}<br/><br/><br/>______________________<br/><font size='7'>Firma</font>", s["p"])]]
    else:
        val = [[Paragraph("<font size='7' color='#5b6270'>DICTAMEN</font><br/><font face='Times-Bold' size='13'>Pendiente</font><br/>"
                          "[ ] Fraude confirmado  [ ] Alteración no fraudulenta<br/>[ ] Sin alteración  [ ] No concluyente", s["p"]),
                Paragraph("<br/><br/>______________________<br/><font size='7'>Nombre y firma del revisor</font><br/><br/>"
                          "______________________<br/><font size='7'>Fecha</font>", s["p"])]]
    tv = Table(val, colWidths=[ancho * 0.58, ancho * 0.42])
    tv.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 1.2, TINTA), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    bloque.append(tv)
    E.append(KeepTogether(bloque))

    E.append(Paragraph("ANEXO TÉCNICO", s["h2"]))
    cal = r["calibracion"]; cap = r["capture"]
    kv = [("SHA-256 original", r["sha256_original"]), ("SHA-256 analizado", r["sha256_analizado"]),
          ("Dimensiones", f"{r['ancho']} × {r['alto']} px · {r['preproceso']['formato_original']}"
                          f"{' -> JPEG 95' if r['preproceso']['convertido_a_jpeg95'] else ''}"),
          ("Versión del modelo", r["model_version"]),
          ("Calibración", f"T={cal['temperature']} · píxel {cal['pixel_threshold']} · documento "
                          + (f"{cal['doc_threshold_aplicado']} (operativo; calibrado {cal['doc_threshold_fpr5']})"
                             if cal.get("umbral_origen") == "operativo" else f"{cal['doc_threshold_fpr5']}")
                          + ("" if cal.get("calibrada", True) else " · SIN CALIBRAR")),
          ("Captura", f"nitidez {(cap.get('sharpness_lapvar') or 0):.0f} · ruido {(cap.get('noise_std') or 0):.1f} · JPEG~{(cap.get('jpeg_quality_est') or 0):.0f}"
                      f" · {'degradada' if cap['captura_degradada'] else 'adecuada'}"),
          ("Ejecución", f"{r['dispositivo']} · {r['geometria']['ventanas']} ventana(s) · {r['tiempo_ms']} ms"),
          ("Solicitado por", f"{a.usuario.nombre} ({a.usuario.usuario})")]
    t = Table([[Paragraph(k, s["small"]), Paragraph(_esc(v_), s["mono"])] for k, v_ in kv], colWidths=[38 * mm, ancho - 38 * mm])
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, LINEA), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    E.append(t)
    doc.build(E, onFirstPage=pie, onLaterPages=pie)
    return buf.getvalue()
