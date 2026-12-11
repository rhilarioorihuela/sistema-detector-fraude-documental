"""Auditoría y estado del sistema (GPU, modelo, calibración, versión de la Capa 4)."""
from __future__ import annotations

import platform
import sys

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .. import capa4_enlace
from ..capa2_ingesta import cola
from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Auditoria, Usuario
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
def estado(_: Usuario = Depends(requiere("sistema.ver"))):
    est = capa4_enlace.capa4().estado()
    est["cola"] = cola.pendientes()
    est["umbral_operativo"] = UMBRAL_DOCUMENTAL
    est["descarga"] = dict(capa4_enlace.descarga_estado)
    est["entorno"] = {"python": sys.version.split()[0], "plataforma": platform.platform(),
                      "base_de_datos": "PostgreSQL" if DB_URL.startswith("postgresql") else "SQLite"}
    est["ocr"] = {"disponible": lectura.ocr_disponible(), "motor": lectura.MOTOR_OCR}
    est["asistente_ia"] = asistente_ia.estado()
    return est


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
