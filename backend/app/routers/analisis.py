# CAPA: 6 · Presentación (API de análisis) · también 2 (solicitud) y 5 (consulta)
"""API de análisis: solicitud (Capa 2), detalle y evidencia (Capas 5 y 6), validación humana, informes y panel."""
from __future__ import annotations

import json
import re
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, Response
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select, true
from sqlalchemy.orm import Session

from ..capa2_ingesta import cola
from ..capa2_ingesta.recepcion import EXT, TIPOS_DOCUMENTO, leer_subida, modelo_listo, registrar_analisis
from ..capa3_preproceso.origen import revisar_origen
from ..capa5_persistencia import almacen
from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Analisis, Auditoria, Reclamo, Usuario, Validacion
from ..capa6_presentacion import asistente_ia, informe_tecnico, revision
from ..capa6_presentacion.interpretacion import DICTAMENES
from ..capa6_presentacion.reclamos import TIPOS as TIPOS_RECLAMO
from ..capa6_presentacion.vistas import iso as _iso
from ..capa6_presentacion.vistas import resumen_analisis as _resumen
from ..config import MAX_SUBIDA_MB
from ..transversal.deps import auditar, ip_de, requiere, requiere_alguno
from ..transversal.security import utc

router = APIRouter(prefix="/api", tags=["análisis"])


def _puede_ver(u: Usuario, a: Analisis) -> bool:
    p = u.permisos()
    return "analisis.ver_todos" in p or ("analisis.ver_propios" in p and a.usuario_id == u.id)


def _obtener(db: Session, aid: int, u: Usuario) -> Analisis:
    a = db.get(Analisis, aid)
    if a is None or not _puede_ver(u, a):
        raise HTTPException(404, "Análisis no encontrado.")
    return a


# CAPA 2 · Ingesta: opciones de la subida
@router.get("/analisis/opciones")
def opciones(_: Usuario = Depends(requiere("analisis.crear"))):
    return {"tipos_documento": TIPOS_DOCUMENTO, "max_mb": MAX_SUBIDA_MB, "extensiones": sorted(EXT)}


# CAPA 2 · Ingesta: recibe el archivo y lo encola (luego 3 → 4 → 6 → 5 en la cola)
@router.post("/analisis", status_code=201)
async def crear(request: Request, imagen: UploadFile = File(...), mascara: UploadFile | None = File(None),
                tipo_documento: str = Form("Comprobante de pago"), referencia_caso: str = Form(""),
                observaciones: str = Form(""), u: Usuario = Depends(requiere("analisis.crear")),
                db: Session = Depends(get_db)):
    modelo_listo()
    data, ext = await leer_subida(imagen, "Documento")
    ref = await leer_subida(mascara, "Máscara de referencia") if mascara is not None and mascara.filename else None
    a = registrar_analisis(db, u, data, ext, imagen.filename, tipo_documento, referencia_caso, observaciones, ref)
    auditar(db, u, "ANALISIS_SOLICITADO", f"{a.codigo} · {a.nombre_archivo} · sha256 {a.sha256_original[:16]}…",
            ip_de(request))
    db.commit()
    cola.encolar(a.id)
    return {"id": a.id, "codigo": a.codigo, "en_cola": cola.pendientes()}


# CAPA 5 · Persistencia → 6 · Presentación: historial
@router.get("/analisis")
def listar(estado: str | None = None, categoria: str | None = None, validacion: str | None = None,
           q: str | None = None, desde: str | None = None, hasta: str | None = None, solo_mios: bool = False,
           pagina: int = 1, por_pagina: int = 20,
           u: Usuario = Depends(requiere_alguno("analisis.ver_propios", "analisis.ver_todos")),
           db: Session = Depends(get_db)):
    filtros = []
    if "analisis.ver_todos" not in u.permisos() or solo_mios:
        filtros.append(Analisis.usuario_id == u.id)
    if estado: filtros.append(Analisis.estado == estado)
    if categoria: filtros.append(Analisis.categoria == categoria)
    if validacion: filtros.append(Analisis.estado_validacion == validacion)
    if q:
        patron = f"%{q.strip()[:80]}%"
        filtros.append(or_(Analisis.codigo.ilike(patron), Analisis.nombre_archivo.ilike(patron),
                           Analisis.referencia_caso.ilike(patron), Analisis.sha256_original.ilike(patron)))
    try:
        if desde: filtros.append(Analisis.creado >= datetime.fromisoformat(desde).replace(tzinfo=timezone.utc))
        if hasta: filtros.append(Analisis.creado < datetime.fromisoformat(hasta).replace(tzinfo=timezone.utc) + timedelta(days=1))
    except ValueError:
        raise HTTPException(400, "Fecha inválida (use AAAA-MM-DD).")
    por_pagina = max(5, min(100, por_pagina)); pagina = max(1, pagina)
    cond = and_(*filtros) if filtros else true()
    total = db.scalar(select(func.count(Analisis.id)).where(cond)) or 0
    filas = db.scalars(select(Analisis).where(cond).order_by(Analisis.creado.desc(), Analisis.id.desc())
                       .offset((pagina - 1) * por_pagina).limit(por_pagina)).unique()
    return {"total": total, "pagina": pagina, "por_pagina": por_pagina, "items": [_resumen(a) for a in filas]}


# CAPA 5 · Persistencia → 6 · Presentación: expediente (+ revisión de origen de la Capa 3)
@router.get("/analisis/{aid}")
def detalle(aid: int, u: Usuario = Depends(requiere_alguno("analisis.ver_propios", "analisis.ver_todos")),
            db: Session = Depends(get_db)):
    a = _obtener(db, aid, u)
    out = _resumen(a)
    out["observaciones"] = a.observaciones
    out["sha256_original"] = a.sha256_original
    out["model_version"] = a.model_version
    out["resultado"] = json.loads(a.resultado_json) if a.resultado_json else None
    out["interpretacion"] = json.loads(a.interpretacion_json) if a.interpretacion_json else None
    out["lectura"] = json.loads(a.lectura_json) if a.lectura_json else None
    rec = db.scalar(select(Reclamo).where(Reclamo.analisis_id == a.id))
    out["reclamo"] = ({"id": rec.id, "codigo": rec.codigo, "estado": rec.estado}
                      if rec and "reclamos.ver" in u.permisos() else None)
    out["imagenes"] = almacen.imagenes_evidencia(a.codigo)
    v = a.validacion
    out["validacion"] = ({"dictamen": v.dictamen, "dictamen_texto": DICTAMENES.get(v.dictamen, v.dictamen),
                          "comentario": v.comentario, "revisor": v.revisor.nombre, "revisor_login": v.revisor.usuario,
                          "creado": _iso(v.creado)} if v else None)
    p = u.permisos()
    out["puede_validar"] = ("analisis.validar" in p and a.estado == "COMPLETADO" and v is None
                            and (a.usuario_id != u.id or "sistema.gestionar" in p))
    out["motivo_no_validar"] = (None if out["puede_validar"] else
                                "Usted solicitó este análisis: la validación la debe hacer otra persona."
                                if "analisis.validar" in p and a.usuario_id == u.id and v is None and a.estado == "COMPLETADO"
                                else None)
    out["en_cola"] = cola.pendientes() if a.estado in ("EN_COLA", "PROCESANDO") else 0
    # revisión de origen (Capa 3): visible desde que el archivo entra, sin esperar a la red
    org = ((out["resultado"] or {}).get("preproceso") or {}).get("origen")
    if org is None:
        try:
            org = revisar_origen(almacen.archivo_entrada(a.codigo).read_bytes())
        except FileNotFoundError:
            org = None
    out["revision_origen"] = org
    out.update(revision.bloque(a, canal=rec.canal if rec else None, validacion=out["validacion"]))
    out["asistente_puede"] = "analisis.validar" in p and a.estado == "COMPLETADO"
    return out


# CAPA 6 · Presentación: segunda lectura con Claude
@router.post("/analisis/{aid}/asistente")
def pedir_asistente(aid: int, request: Request, u: Usuario = Depends(requiere("analisis.validar")),
                    db: Session = Depends(get_db)):
    """Segunda lectura con Claude: la imagen del comprobante sale del equipo hacia la API de Anthropic."""
    a = _obtener(db, aid, u)
    revision.validar_asistente(a)
    rec = db.scalar(select(Reclamo).where(Reclamo.analisis_id == a.id))
    auditar(db, u, "ASISTENTE_IA_SOLICITADO", f"{a.codigo} · {asistente_ia.MODELO}", ip_de(request))
    db.commit()
    asistente_ia.lanzar(a.id, u.nombre, TIPOS_RECLAMO.get(rec.tipo_reclamo) if rec else None)
    return {"ok": True}


# CAPA 5 · Persistencia: figuras de evidencia
@router.get("/analisis/{aid}/imagen/{nombre}")
def imagen(aid: int, nombre: str, u: Usuario = Depends(requiere_alguno("analisis.ver_propios", "analisis.ver_todos")),
           db: Session = Depends(get_db)):
    a = _obtener(db, aid, u)
    if not re.fullmatch(r"[a-z0-9_]+\.(jpg|png)", nombre):
        raise HTTPException(404, "Imagen no encontrada.")
    p = almacen.evidencia(a.codigo) / nombre
    if not p.is_file():
        raise HTTPException(404, "Imagen no encontrada.")
    return FileResponse(p, media_type="image/png" if nombre.endswith(".png") else "image/jpeg",
                        headers={"Cache-Control": "private, max-age=3600"})


class ValidacionDatos(BaseModel):
    dictamen: str
    comentario: str = Field(default="", max_length=4000)


# CAPA 6 · Presentación: decisión humana (se guarda en la Capa 5)
@router.post("/analisis/{aid}/validacion")
def validar(aid: int, d: ValidacionDatos, request: Request, u: Usuario = Depends(requiere("analisis.validar")),
            db: Session = Depends(get_db)):
    a = _obtener(db, aid, u)
    if a.estado != "COMPLETADO":
        raise HTTPException(400, "Solo se validan análisis completados.")
    if a.validacion is not None:
        raise HTTPException(409, "Este análisis ya fue validado.")
    if a.usuario_id == u.id and "sistema.gestionar" not in u.permisos():
        raise HTTPException(403, "Usted solicitó este análisis: la validación la debe hacer otra persona.")
    if d.dictamen not in DICTAMENES:
        raise HTTPException(400, "Dictamen no válido.")
    if d.dictamen in ("FRAUDE_CONFIRMADO", "NO_CONCLUYENTE") and len(d.comentario.strip()) < 10:
        raise HTTPException(400, "Fundamente el dictamen con un comentario (mínimo 10 caracteres).")
    db.add(Validacion(analisis_id=a.id, revisor_id=u.id, dictamen=d.dictamen, comentario=d.comentario.strip()))
    a.estado_validacion = "VALIDADO"
    auditar(db, u, "ANALISIS_VALIDADO", f"{a.codigo} · {DICTAMENES[d.dictamen]}", ip_de(request))
    db.commit()
    return {"ok": True}


# CAPA 6 · Presentación: informe de auditoría PDF/HTML
@router.get("/analisis/{aid}/reporte.{fmt}")
def reporte(aid: int, fmt: str, request: Request, u: Usuario = Depends(requiere("reportes.descargar")),
            db: Session = Depends(get_db)):
    a = _obtener(db, aid, u)
    if a.estado != "COMPLETADO":
        raise HTTPException(400, "El análisis aún no tiene resultados.")
    if fmt not in ("html", "pdf"):
        raise HTTPException(404, "Formato no disponible.")
    auditar(db, u, "REPORTE_DESCARGADO", f"{a.codigo} · {fmt.upper()}", ip_de(request)); db.commit()
    nombre = f"ForenseDOC_{a.codigo}.{fmt}"
    eventos = db.scalars(select(Auditoria).where(Auditoria.detalle.like(f"{a.codigo}%"))
                         .order_by(Auditoria.creado, Auditoria.id)).all()
    t = informe_tecnico.contexto(a, informe_tecnico.eventos_de(eventos), emitido_por=u.nombre)
    if fmt == "html":
        return HTMLResponse(informe_tecnico.html(t), headers={"Content-Disposition": f'inline; filename="{nombre}"'})
    return Response(informe_tecnico.pdf(t), media_type="application/pdf",
                    headers={"Content-Disposition": f'inline; filename="{nombre}"'})


# CAPA 5 · Persistencia: eliminación
@router.delete("/analisis/{aid}")
def eliminar(aid: int, request: Request, u: Usuario = Depends(requiere("analisis.eliminar")), db: Session = Depends(get_db)):
    a = _obtener(db, aid, u)
    if a.estado in ("EN_COLA", "PROCESANDO"):
        raise HTTPException(400, "Espere a que termine el análisis para eliminarlo.")
    if db.scalar(select(Reclamo.id).where(Reclamo.analisis_id == a.id)):
        raise HTTPException(409, "Este análisis es la evidencia de un reclamo: no se puede eliminar.")
    codigo = a.codigo
    almacen.eliminar(codigo)
    db.delete(a)
    auditar(db, u, "ANALISIS_ELIMINADO", codigo, ip_de(request)); db.commit()
    return {"ok": True}


# CAPA 6 · Presentación: panel
@router.get("/panel")
def panel(u: Usuario = Depends(requiere("panel.ver")), db: Session = Depends(get_db)):
    base = [] if "analisis.ver_todos" in u.permisos() else [Analisis.usuario_id == u.id]
    def cuenta(*c):
        return db.scalar(select(func.count(Analisis.id)).where(*base, *c)) or 0
    por_cat = dict(db.execute(select(Analisis.categoria, func.count(Analisis.id))
                              .where(*base, Analisis.estado == "COMPLETADO").group_by(Analisis.categoria)).all())
    hace = datetime.now(timezone.utc) - timedelta(days=13)
    dias = {}
    for (creado,) in db.execute(select(Analisis.creado).where(*base, Analisis.creado >= hace)):
        k = utc(creado).date().isoformat(); dias[k] = dias.get(k, 0) + 1
    serie = [{"dia": (hace + timedelta(days=i)).date().isoformat(),
              "n": dias.get((hace + timedelta(days=i)).date().isoformat(), 0)} for i in range(14)]
    recientes = db.scalars(select(Analisis).where(*base).order_by(Analisis.creado.desc()).limit(6)).unique()
    pendientes = db.scalars(select(Analisis).where(*base, Analisis.estado == "COMPLETADO",
                                                   Analisis.estado_validacion == "PENDIENTE")
                            .order_by(Analisis.doc_score.desc().nullslast(), Analisis.creado).limit(6)).unique()
    return {"total": cuenta(), "completados": cuenta(Analisis.estado == "COMPLETADO"),
            "en_proceso": cuenta(Analisis.estado.in_(("EN_COLA", "PROCESANDO"))), "errores": cuenta(Analisis.estado == "ERROR"),
            "pendientes_validacion": cuenta(Analisis.estado == "COMPLETADO", Analisis.estado_validacion == "PENDIENTE"),
            "validados": cuenta(Analisis.estado_validacion == "VALIDADO"),
            "por_categoria": por_cat, "serie_14_dias": serie,
            "recientes": [_resumen(a) for a in recientes], "por_validar": [_resumen(a) for a in pendientes]}
