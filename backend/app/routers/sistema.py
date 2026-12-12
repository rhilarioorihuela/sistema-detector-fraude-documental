# CAPA: Transversal · auditoría y estado del sistema (API)
"""Auditoría y estado del sistema (GPU, modelo, calibración, versión de la Capa 4)."""
from __future__ import annotations

import platform
import sys

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import Integer, func, select
from sqlalchemy.orm import Session

from .. import capa4_enlace
from ..capa2_ingesta import cola
from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Analisis, Auditoria, Reclamo, Usuario
from ..capa6_presentacion import asistente_ia, lectura
from ..config import DB_URL, UMBRAL_DOCUMENTAL
from ..transversal.deps import auditar, ip_de, requiere
from ..transversal.security import utc

router = APIRouter(prefix="/api", tags=["sistema"])


@router.get("/auditoria")
def auditoria(q: str | None = None, accion: str | None = None, pagina: int = 1, por_pagina: int = 30,
              _: Usuario = Depends(requiere("auditoria.ver")), db: Session = Depends(get_db)):
    filtros = []
    if accion: filtros.append(Auditoria.accion == accion)
    if q:
        patron = f"%{q.strip()[:80]}%"
        filtros.append(Auditoria.detalle.ilike(patron) | Auditoria.usuario_nombre.ilike(patron))
    por_pagina = max(10, min(100, por_pagina)); pagina = max(1, pagina)
    total = db.scalar(select(func.count(Auditoria.id)).where(*filtros)) or 0
    filas = db.scalars(select(Auditoria).where(*filtros).order_by(Auditoria.id.desc())
                       .offset((pagina - 1) * por_pagina).limit(por_pagina))
    acciones = [a for (a,) in db.execute(select(Auditoria.accion).distinct().order_by(Auditoria.accion))]
    return {"total": total, "pagina": pagina, "por_pagina": por_pagina, "acciones": acciones,
            "items": [{"id": a.id, "usuario": a.usuario_nombre or "—", "accion": a.accion, "detalle": a.detalle,
                       "ip": a.ip, "creado": utc(a.creado).isoformat()} for a in filas]}


@router.get("/sistema")
def estado(_: Usuario = Depends(requiere("sistema.ver")), db: Session = Depends(get_db)):
    est = capa4_enlace.capa4().estado()
    est["cola"] = cola.pendientes()
    est["umbral_operativo"] = UMBRAL_DOCUMENTAL
    # 11-dic: el operativo se justifica con la curva de CP-RTM, no con las boletas de demostración
    est["umbral_justificacion"] = {"fpr_estimada_pct": 4.8, "alterados_senalados_pct": 39.0, "fuente": "curva CP-RTM",
                                   "calibrado_fpr_pct": 2.9, "calibrado_alterados_pct": 29.0,
                                   "nota": "Decisión de política de la Capa 6, provisional hasta calibrar con auténticos propios."}
    est["entradas_degradadas"] = entradas_degradadas(db)
    est["descarga"] = dict(capa4_enlace.descarga_estado)
    est["entorno"] = {"python": sys.version.split()[0], "plataforma": platform.platform(),
                      "base_de_datos": "PostgreSQL" if DB_URL.startswith("postgresql") else "SQLite"}
    est["ocr"] = {"disponible": lectura.ocr_disponible(), "motor": lectura.MOTOR_OCR}
    est["asistente_ia"] = asistente_ia.estado()
    return est


ORIGENES = {"web": "Portal web", "correo": "Correo", "whatsapp": "WhatsApp", "tienda": "Tienda", None: "Carga en el sistema"}


def entradas_degradadas(db: Session) -> list[dict]:
    """Por origen del archivo: análisis completados, cuántos con captura_degradada y cuántos por canal de mensajería."""
    filas = db.execute(
        select(Reclamo.canal, func.count(Analisis.id),
               func.sum(func.coalesce(Analisis.captura_degradada, False).cast(Integer)),
               func.sum(func.coalesce(Analisis.canal_mensajeria, False).cast(Integer)))
        .select_from(Analisis).outerjoin(Reclamo, Reclamo.analisis_id == Analisis.id)
        .where(Analisis.estado == "COMPLETADO").group_by(Reclamo.canal)).all()
    out = []
    for canal, total, deg, msj in filas:
        total, deg, msj = int(total or 0), int(deg or 0), int(msj or 0)
        out.append({"origen": ORIGENES.get(canal, canal), "total": total, "degradadas": deg, "mensajeria": msj,
                    "fraccion_degradadas": round(deg / total, 3) if total else None})
    return sorted(out, key=lambda r: -r["total"])


@router.get("/sistema/capa4/version")
def version_capa4(_: Usuario = Depends(requiere("sistema.ver"))):
    """GET /version del contrato de la Capa 4: qué model_version y qué calibración sirve este proceso."""
    return capa4_enlace.capa4().version()


@router.post("/sistema/descargar-pesos")
def descargar_pesos(request: Request, u: Usuario = Depends(requiere("sistema.gestionar")), db: Session = Depends(get_db)):
    capa4_enlace.descargar_pesos_en_segundo_plano()
    auditar(db, u, "PESOS_DESCARGA", "FFDN/TDOC base (537 MiB, SHA-256 verificado)", ip_de(request)); db.commit()
    return {"ok": True}


@router.post("/sistema/cargar-modelo")
def cargar_modelo(request: Request, u: Usuario = Depends(requiere("sistema.gestionar")), db: Session = Depends(get_db)):
    m = capa4_enlace.capa4()
    m.descargar()
    try:
        m.cargar()
    except Exception as exc:
        raise HTTPException(500, f"No se pudo cargar el modelo: {exc}")
    auditar(db, u, "MODELO_CARGADO", f"{m.perfil} en {m.device}", ip_de(request)); db.commit()
    return m.estado()
