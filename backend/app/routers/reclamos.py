# CAPA: 6 · Presentación (API de reclamos) · también 2 (portal y tienda)
"""API de reclamos de clientes (tickets): portal público, registro en tienda, bandeja, atención e informes.
Las reglas del módulo (catálogos, plazo, prioridad, texto de respuesta) están en capa6_presentacion/reclamos.py.
"""
from __future__ import annotations

import json
import re
import threading
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select, true
from sqlalchemy.orm import Session

from ..capa2_ingesta import cola
from ..capa2_ingesta.recepcion import EXT, leer_subida, modelo_listo, registrar_analisis
from ..capa5_persistencia import almacen
from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Auditoria, Correo, Reclamo, Usuario, Validacion
from ..capa6_presentacion import asistente_ia, reportes, revision
from ..capa6_presentacion.interpretacion import DICTAMENES
from ..capa6_presentacion.reclamos import (
    CANALES,
    PLAZO_DIAS,
    PORTAL_ACTIVO,
    RESOLUCIONES,
    SUGERIDA,
    TIPOS,
    ordenar_cola,
    plantilla,
    prioridad,
)
from ..capa6_presentacion.vistas import iso as _iso
from ..capa6_presentacion.vistas import resumen_analisis as _resumen
from ..config import MAX_SUBIDA_MB
from ..transversal.deps import auditar, ip_de, requiere
from ..transversal.security import utc

router = APIRouter(prefix="/api", tags=["reclamos"])
CORREO_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")


def _resumen_reclamo(r: Reclamo) -> dict:
    a = r.analisis
    return {"id": r.id, "codigo": r.codigo, "cliente_nombre": r.cliente_nombre, "cliente_correo": r.cliente_correo,
            "cliente_documento": r.cliente_documento, "motivo": r.motivo, "tipo_reclamo": r.tipo_reclamo,
            "tipo_reclamo_texto": TIPOS.get(r.tipo_reclamo, r.tipo_reclamo), "monto_reclamado": r.monto_reclamado,
            "canal": r.canal, "canal_texto": CANALES.get(r.canal, r.canal), "estado": r.estado,
            "resolucion": r.resolucion, "resolucion_texto": RESOLUCIONES.get(r.resolucion or "", None),
            "creado": _iso(r.creado), "vence": _iso(r.vence), "respondido": _iso(r.respondido),
            "vencido": r.estado == "ABIERTO" and utc(r.vence) < datetime.now(timezone.utc),
            "prioridad": prioridad(r),
            "registrado_por": r.registrado_por.nombre if r.registrado_por else "Portal de clientes",
            "revisor": r.revisor.nombre if r.revisor else None,
            "analisis": {"id": a.id, "codigo": a.codigo, "estado": a.estado, "categoria": a.categoria,
                         "termino": a.termino, "doc_score": a.doc_score, "certeza_pct": a.certeza_pct,
                         "estado_validacion": a.estado_validacion,
                         "dictamen": a.validacion.dictamen if a.validacion else None,
                         "nombre_archivo": a.nombre_archivo}}


def _nuevo_codigo(db: Session) -> str:
    anio = datetime.now(timezone.utc).year
    n = db.scalar(select(func.count(Reclamo.id)).where(Reclamo.codigo.like(f"TK-{anio}-%"))) or 0
    while True:
        n += 1
        codigo = f"TK-{anio}-{n:05d}"
        if not db.scalar(select(Reclamo.id).where(Reclamo.codigo == codigo)):
            return codigo


def _validar_datos(nombre: str, correo: str, motivo: str, tipo: str, canal: str, monto: str, documento: str):
    nombre, correo, motivo, documento = nombre.strip(), correo.strip().lower(), motivo.strip(), documento.strip()
    if len(nombre) < 3:
        raise HTTPException(400, "Indique el nombre completo del cliente.")
    if not CORREO_RE.match(correo) or len(correo) > 254:
        raise HTTPException(400, "El correo del cliente no es válido.")
    if len(motivo) < 10:
        raise HTTPException(400, "Describa el motivo del reclamo (mínimo 10 caracteres).")
    if tipo not in TIPOS:
        raise HTTPException(400, "Tipo de reclamo no válido.")
    if canal not in CANALES:
        raise HTTPException(400, "Canal no válido.")
    if documento and not re.fullmatch(r"\d{8}|\d{11}|[A-Z0-9]{6,12}", documento.upper()):
        raise HTTPException(400, "Documento de identidad no válido (DNI de 8 dígitos, RUC de 11 o carné de extranjería).")
    valor = None
    if monto.strip():
        try:
            valor = round(float(monto.replace(",", ".").replace("S/", "").strip()), 2)
        except ValueError:
            raise HTTPException(400, "Monto no válido.")
        if not 0 <= valor <= 1_000_000:
            raise HTTPException(400, "Monto fuera de rango.")
    return nombre[:160], correo, motivo[:4000], documento.upper()[:20], valor


async def _crear(db: Session, request: Request, usuario_analisis: Usuario, registrador: Usuario | None,
                 comprobante: UploadFile, nombre: str, correo: str, documento: str, tipo: str, monto: str,
                 motivo: str, canal: str) -> Reclamo:
    modelo_listo()
    nombre, correo, motivo, documento, valor = _validar_datos(nombre, correo, motivo, tipo, canal, monto, documento)
    data, ext = await leer_subida(comprobante, "Comprobante")
    codigo = _nuevo_codigo(db)
    a = registrar_analisis(db, usuario_analisis, data, ext, comprobante.filename, "Boleta de venta",
                           referencia_caso=f"Reclamo {codigo}",
                           observaciones=f"Comprobante adjunto al reclamo {codigo} ({CANALES[canal]}): {motivo}")
    ahora = datetime.now(timezone.utc)
    r = Reclamo(codigo=codigo, cliente_nombre=nombre, cliente_correo=correo, cliente_documento=documento,
                motivo=motivo, tipo_reclamo=tipo, monto_reclamado=valor, canal=canal, analisis_id=a.id,
                registrado_por_id=registrador.id if registrador else None, creado=ahora,
                vence=ahora + timedelta(days=PLAZO_DIAS))
    db.add(r); db.flush()
    auditar(db, registrador, "RECLAMO_RECIBIDO" if registrador is None else "RECLAMO_REGISTRADO",
            f"{codigo} · {CANALES[canal]} · {TIPOS[tipo]} · análisis {a.codigo}", ip_de(request))
    db.commit()
    cola.encolar(a.id)
    return r


# ---------------------------------------------------------------- portal público (clientes)
_intentos: dict[str, list[float]] = {}
_intentos_lock = threading.Lock()


def _limitar(ip: str, maximo: int = 6, ventana: int = 600) -> None:
    """Freno simple contra abuso del portal: pocos reclamos por IP cada 10 minutos.
    Las peticiones del propio equipo (127.0.0.1 sin proxy delante) no se limitan: así se cargan las demos."""
    if ip.removeprefix("consulta:") in ("127.0.0.1", "::1"):
        return
    ahora = time.time()
    with _intentos_lock:
        lista = [t for t in _intentos.get(ip, []) if ahora - t < ventana]
        if len(lista) >= maximo:
            raise HTTPException(429, "Demasiados envíos desde esta conexión. Intente de nuevo en unos minutos.")
        lista.append(ahora); _intentos[ip] = lista


# CAPA 2 · Ingesta: portal público de clientes
@router.get("/portal/info")
def portal_info():
    return {"activo": PORTAL_ACTIVO, "tipos": TIPOS, "max_mb": MAX_SUBIDA_MB, "extensiones": sorted(EXT),
            "plazo_dias": PLAZO_DIAS}


# CAPA 2 · Ingesta: el cliente envía su comprobante (portal público)
@router.post("/portal/reclamos", status_code=201)
async def portal_presentar(request: Request, comprobante: UploadFile = File(...), cliente_nombre: str = Form(...),
                           cliente_correo: str = Form(...), cliente_documento: str = Form(""),
                           tipo_reclamo: str = Form("OTRO"), monto_reclamado: str = Form(""),
                           motivo: str = Form(...), acepta: str = Form(""), db: Session = Depends(get_db)):
    if not PORTAL_ACTIVO:
        raise HTTPException(404, "El portal de reclamos no está habilitado.")
    if acepta not in ("1", "true", "on", "si"):
        raise HTTPException(400, "Debe aceptar el tratamiento de sus datos para registrar el reclamo.")
    _limitar(ip_de(request))
    from ..transversal.seed import USUARIO_PORTAL
    portal = db.scalar(select(Usuario).where(Usuario.usuario == USUARIO_PORTAL))
    r = await _crear(db, request, portal, None, comprobante, cliente_nombre, cliente_correo, cliente_documento,
                     tipo_reclamo, monto_reclamado, motivo, "web")
    return {"codigo": r.codigo, "vence": _iso(r.vence),
            "mensaje": f"Registramos su reclamo {r.codigo}. Le responderemos a {r.cliente_correo} en un plazo máximo "
                       f"de {PLAZO_DIAS} días. Guarde este código para consultar el estado."}


class Consulta(BaseModel):
    codigo: str = Field(max_length=30)
    correo: str = Field(max_length=254)


# CAPA 6 · Presentación: el cliente consulta su reclamo
@router.post("/portal/consulta")
def portal_consulta(d: Consulta, request: Request, db: Session = Depends(get_db)):
    _limitar("consulta:" + ip_de(request), maximo=20)
    r = db.scalar(select(Reclamo).where(Reclamo.codigo == d.codigo.strip().upper()))
    if r is None or r.cliente_correo != d.correo.strip().lower():  # mismo mensaje: no revela qué códigos existen
        raise HTTPException(404, "No encontramos un reclamo con ese código y correo.")
    out = {"codigo": r.codigo, "estado": "Respondido" if r.estado == "RESPONDIDO" else "En revisión",
           "creado": _iso(r.creado), "vence": _iso(r.vence), "tipo": TIPOS.get(r.tipo_reclamo)}
    if r.estado == "RESPONDIDO":
        out.update(resolucion=RESOLUCIONES.get(r.resolucion or ""), respuesta=r.respuesta, respondido=_iso(r.respondido))
    return out


# ---------------------------------------------------------------- personal
# CAPA 2 · Ingesta: opciones del registro en tienda
@router.get("/reclamos/opciones")
def opciones(_: Usuario = Depends(requiere("reclamos.ver"))):
    return {"tipos": TIPOS, "canales": CANALES, "resoluciones": RESOLUCIONES, "sugerida": SUGERIDA,
            "dictamenes": DICTAMENES, "max_mb": MAX_SUBIDA_MB, "extensiones": sorted(EXT), "plazo_dias": PLAZO_DIAS}


# CAPA 2 · Ingesta: registro en tienda
@router.post("/reclamos", status_code=201)
async def registrar(request: Request, comprobante: UploadFile = File(...), cliente_nombre: str = Form(...),
                    cliente_correo: str = Form(...), cliente_documento: str = Form(""), tipo_reclamo: str = Form("OTRO"),
                    monto_reclamado: str = Form(""), motivo: str = Form(...), canal: str = Form("tienda"),
                    u: Usuario = Depends(requiere("reclamos.registrar")), db: Session = Depends(get_db)):
    r = await _crear(db, request, u, u, comprobante, cliente_nombre, cliente_correo, cliente_documento,
                     tipo_reclamo, monto_reclamado, motivo, canal)
    return {"id": r.id, "codigo": r.codigo}


# CAPA 6 · Presentación: bandeja
@router.get("/reclamos")
def listar(estado: str | None = None, q: str | None = None, resolucion: str | None = None, tipo: str | None = None,
           pagina: int = 1, por_pagina: int = 25, _: Usuario = Depends(requiere("reclamos.ver")),
           db: Session = Depends(get_db)):
    filtros = []
    if estado in ("ABIERTO", "RESPONDIDO"): filtros.append(Reclamo.estado == estado)
    if resolucion: filtros.append(Reclamo.resolucion == resolucion)
    if tipo: filtros.append(Reclamo.tipo_reclamo == tipo)
    if q:
        p = f"%{q.strip()[:80]}%"
        filtros.append(or_(Reclamo.codigo.ilike(p), Reclamo.cliente_nombre.ilike(p), Reclamo.cliente_correo.ilike(p),
                           Reclamo.motivo.ilike(p), Reclamo.cliente_documento.ilike(p)))
    cond = and_(*filtros) if filtros else true()
    todos = list(db.scalars(select(Reclamo).where(cond)).unique())
    ahora = datetime.now(timezone.utc)
    abiertos = ordenar_cola(r for r in todos if r.estado == "ABIERTO")
    cerrados = sorted((r for r in todos if r.estado != "ABIERTO"), key=lambda r: r.respondido or r.creado, reverse=True)
    lista = abiertos + cerrados
    por_pagina = max(5, min(100, por_pagina)); pagina = max(1, pagina)
    conteos = dict(db.execute(select(Reclamo.estado, func.count(Reclamo.id)).group_by(Reclamo.estado)).all())
    vencidos = db.scalar(select(func.count(Reclamo.id)).where(Reclamo.estado == "ABIERTO", Reclamo.vence < ahora)) or 0
    por_res = dict(db.execute(select(Reclamo.resolucion, func.count(Reclamo.id)).where(Reclamo.estado == "RESPONDIDO")
                              .group_by(Reclamo.resolucion)).all())
    return {"total": len(lista), "pagina": pagina, "por_pagina": por_pagina,
            "conteos": {"abiertos": conteos.get("ABIERTO", 0), "respondidos": conteos.get("RESPONDIDO", 0),
                        "vencidos": vencidos, "por_resolucion": por_res},
            "items": [_resumen_reclamo(r) for r in lista[(pagina - 1) * por_pagina: pagina * por_pagina]]}


def _obtener(db: Session, rid: int) -> Reclamo:
    r = db.get(Reclamo, rid)
    if r is None:
        raise HTTPException(404, "Reclamo no encontrado.")
    return r


def _historial(db: Session, r: Reclamo) -> list[dict]:
    a = r.analisis
    filas = db.scalars(select(Auditoria).where(or_(Auditoria.detalle.like(f"{r.codigo}%"),
                                                   Auditoria.detalle.like(f"{a.codigo}%")))
                       .order_by(Auditoria.creado, Auditoria.id)).all()
    return [{"accion": x.accion, "detalle": x.detalle, "usuario": x.usuario_nombre or "portal", "creado": _iso(x.creado)}
            for x in filas]


# CAPA 6 · Presentación: atención del reclamo
@router.get("/reclamos/{rid}")
def detalle(rid: int, u: Usuario = Depends(requiere("reclamos.ver")), db: Session = Depends(get_db)):
    r = _obtener(db, rid)
    a = r.analisis
    out = _resumen_reclamo(r)
    out["respuesta"] = r.respuesta
    out["correos"] = [{"id": c.id, "para": c.para, "asunto": c.asunto, "cuerpo": c.cuerpo, "modo": c.modo,
                       "enviado": _iso(c.enviado)} for c in r.correos]
    out["analisis_detalle"] = {**_resumen(a), "model_version": a.model_version, "sha256_original": a.sha256_original,
                               "resultado": json.loads(a.resultado_json) if a.resultado_json else None,
                               "interpretacion": json.loads(a.interpretacion_json) if a.interpretacion_json else None,
                               "lectura": json.loads(a.lectura_json) if a.lectura_json else None}
    out["imagenes"] = almacen.imagenes_evidencia(a.codigo)
    v = a.validacion
    out["validacion"] = ({"dictamen": v.dictamen, "dictamen_texto": DICTAMENES.get(v.dictamen, v.dictamen),
                          "comentario": v.comentario, "revisor": v.revisor.nombre, "creado": _iso(v.creado)} if v else None)
    p = u.permisos()
    propio = a.usuario_id == u.id and "sistema.gestionar" not in p
    out["puede_atender"] = ("reclamos.atender" in p and r.estado == "ABIERTO" and a.estado in ("COMPLETADO", "ERROR")
                            and not (propio and v is None and a.estado == "COMPLETADO"))
    out["motivo_no_atender"] = ("Usted registró este comprobante: el dictamen lo debe emitir otra persona."
                                if "reclamos.atender" in p and r.estado == "ABIERTO" and propio and v is None
                                and a.estado == "COMPLETADO" else
                                "El comprobante aún se está analizando." if a.estado in ("EN_COLA", "PROCESANDO") else None)
    nombre = u.nombre
    out["plantillas"] = {k: plantilla(k, r, nombre) for k in RESOLUCIONES}
    out["historial"] = _historial(db, r)
    out.update(revision.bloque(a, canal=r.canal, sujeto=f"La boleta del reclamo {r.codigo}", validacion=out["validacion"]))
    out["asistente_puede"] = "reclamos.atender" in p and a.estado == "COMPLETADO"
    # siguiente ticket pendiente, en el mismo orden que la bandeja «Por atender»
    pendientes = ordenar_cola(db.scalars(select(Reclamo).where(Reclamo.estado == "ABIERTO", Reclamo.id != r.id)).unique())
    out["siguiente_id"] = pendientes[0].id if pendientes else None
    return out


# CAPA 6 · Presentación: segunda lectura con Claude
@router.post("/reclamos/{rid}/asistente")
def pedir_asistente(rid: int, request: Request, u: Usuario = Depends(requiere("reclamos.atender")),
                    db: Session = Depends(get_db)):
    """Segunda lectura con Claude: la imagen del comprobante sale del equipo hacia la API de Anthropic."""
    r = _obtener(db, rid)
    revision.validar_asistente(r.analisis)
    auditar(db, u, "ASISTENTE_IA_SOLICITADO", f"{r.codigo} · {r.analisis.codigo} · {asistente_ia.MODELO}", ip_de(request))
    db.commit()
    asistente_ia.lanzar(r.analisis.id, u.nombre, TIPOS.get(r.tipo_reclamo, r.tipo_reclamo))
    return {"ok": True}


# CAPA 5 · Persistencia: imágenes del reclamo
@router.get("/reclamos/{rid}/imagen/{nombre}")
def imagen(rid: int, nombre: str, _: Usuario = Depends(requiere("reclamos.ver")), db: Session = Depends(get_db)):
    r = _obtener(db, rid)
    if not re.fullmatch(r"[a-z0-9_]+\.(jpg|png)", nombre):
        raise HTTPException(404, "Imagen no encontrada.")
    p = almacen.evidencia(r.analisis.codigo) / nombre
    if not p.is_file():
        raise HTTPException(404, "Imagen no encontrada.")
    return FileResponse(p, media_type="image/png" if nombre.endswith(".png") else "image/jpeg",
                        headers={"Cache-Control": "private, max-age=3600"})


class Atencion(BaseModel):
    dictamen: str | None = None
    comentario: str = Field(default="", max_length=4000)
    resolucion: str
    respuesta: str = Field(min_length=20, max_length=8000)


# CAPA 6 · Presentación: dictamen y resolución (se guarda en la Capa 5)
@router.post("/reclamos/{rid}/atender")
def atender(rid: int, d: Atencion, request: Request, u: Usuario = Depends(requiere("reclamos.atender")),
            db: Session = Depends(get_db)):
    r = _obtener(db, rid)
    a = r.analisis
    if r.estado != "ABIERTO":
        raise HTTPException(409, "Este reclamo ya fue respondido.")
    if d.resolucion not in RESOLUCIONES:
        raise HTTPException(400, "Resolución no válida.")
    if a.estado in ("EN_COLA", "PROCESANDO"):
        raise HTTPException(409, "Espere a que termine el análisis del comprobante.")
    if a.estado == "ERROR":
        if d.resolucion != "FALTA_INFO":
            raise HTTPException(400, "El comprobante no se pudo analizar: solo cabe pedir más información al cliente.")
    elif a.validacion is None:
        # el dictamen humano sobre la boleta es obligatorio y lo emite alguien distinto de quien la registró
        if a.usuario_id == u.id and "sistema.gestionar" not in u.permisos():
            raise HTTPException(403, "Usted registró este comprobante: el dictamen lo debe emitir otra persona.")
        if d.dictamen not in DICTAMENES:
            raise HTTPException(400, "Emita su dictamen sobre el comprobante.")
        if d.dictamen in ("FRAUDE_CONFIRMADO", "NO_CONCLUYENTE") and len(d.comentario.strip()) < 10:
            raise HTTPException(400, "Fundamente el dictamen con un comentario (mínimo 10 caracteres).")
        db.add(Validacion(analisis_id=a.id, revisor_id=u.id, dictamen=d.dictamen,
                          comentario=(d.comentario.strip() or f"Dictamen emitido al atender el reclamo {r.codigo}.")))
        a.estado_validacion = "VALIDADO"
        auditar(db, u, "ANALISIS_VALIDADO", f"{a.codigo} · {DICTAMENES[d.dictamen]} · reclamo {r.codigo}", ip_de(request))
    ahora = datetime.now(timezone.utc)
    r.estado, r.resolucion, r.respuesta = "RESPONDIDO", d.resolucion, d.respuesta.strip()
    r.revisor_id, r.respondido = u.id, ahora
    db.add(Correo(reclamo_id=r.id, para=r.cliente_correo, asunto=f"Respuesta a su reclamo {r.codigo}",
                  cuerpo=r.respuesta, modo="SIMULADO", enviado=ahora))
    auditar(db, u, "RECLAMO_ATENDIDO", f"{r.codigo} · {RESOLUCIONES[d.resolucion]} · correo simulado a {r.cliente_correo}",
            ip_de(request))
    db.commit()
    return {"ok": True}


# CAPA 6 · Presentación: informe del reclamo
@router.get("/reclamos/{rid}/reporte.{fmt}")
def reporte(rid: int, fmt: str, request: Request, u: Usuario = Depends(requiere("reclamos.ver", "reportes.descargar")),
            db: Session = Depends(get_db)):
    r = _obtener(db, rid)
    if fmt not in ("html", "pdf"):
        raise HTTPException(404, "Formato no disponible.")
    if r.analisis.estado in ("EN_COLA", "PROCESANDO"):
        raise HTTPException(400, "El comprobante aún se está analizando.")
    auditar(db, u, "REPORTE_DESCARGADO", f"{r.codigo} · informe del reclamo · {fmt.upper()}", ip_de(request)); db.commit()
    datos = {**_resumen_reclamo(r), "respuesta": r.respuesta, "historial": _historial(db, r),
             "correos": [{"para": c.para, "asunto": c.asunto, "cuerpo": c.cuerpo, "modo": c.modo,
                          "enviado": reportes._fecha(c.enviado)} for c in r.correos]}
    nombre = f"ForenseDOC_{r.codigo}.{fmt}"
    if fmt == "html":
        return HTMLResponse(reportes.html_reclamo(r, datos), headers={"Content-Disposition": f'inline; filename="{nombre}"'})
    return Response(reportes.pdf_reclamo(r, datos), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{nombre}"'})


# CAPA 6 · Presentación: resumen de la bandeja
@router.get("/reclamos-resumen")
def resumen(_: Usuario = Depends(requiere("reclamos.ver")), db: Session = Depends(get_db)):
    ahora = datetime.now(timezone.utc)
    abiertos = db.scalar(select(func.count(Reclamo.id)).where(Reclamo.estado == "ABIERTO")) or 0
    vencidos = db.scalar(select(func.count(Reclamo.id)).where(Reclamo.estado == "ABIERTO", Reclamo.vence < ahora)) or 0
    por_res = dict(db.execute(select(Reclamo.resolucion, func.count(Reclamo.id)).where(Reclamo.estado == "RESPONDIDO")
                              .group_by(Reclamo.resolucion)).all())
    recientes = db.scalars(select(Reclamo).where(Reclamo.estado == "ABIERTO").order_by(Reclamo.vence).limit(5)).unique()
    return {"abiertos": abiertos, "vencidos": vencidos, "por_resolucion": por_res,
            "proximos": [_resumen_reclamo(r) for r in recientes]}
