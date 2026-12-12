# CAPA: Transversal · permisos y auditoría de la API
"""Dependencias de la API: usuario autenticado, permisos requeridos y registro de auditoría."""
from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Auditoria, Usuario
from .security import leer_token


def ip_de(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    return (fwd.split(",")[0].strip() if fwd else (request.client.host if request.client else ""))[:64]


def auditar(db: Session, usuario: Usuario | None, accion: str, detalle: str = "", ip: str = "") -> None:
    db.add(Auditoria(usuario_id=usuario.id if usuario else None, usuario_nombre=usuario.usuario if usuario else "",
                     accion=accion, detalle=detalle[:2000], ip=ip))


def usuario_actual(request: Request, db: Session = Depends(get_db)) -> Usuario:
    auth = request.headers.get("authorization", "")
    token = auth[7:] if auth.lower().startswith("bearer ") else None
    datos = leer_token(token) if token else None
    if not datos:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión no válida o expirada.")
    u = db.get(Usuario, int(datos["sub"]))
    if not u or not u.activo or datos.get("ver") != u.version_token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sesión no válida o expirada.")
    return u


def usuario_operativo(u: Usuario = Depends(usuario_actual)) -> Usuario:
    """Usuario autenticado que ya cambió su contraseña temporal."""
    if u.debe_cambiar_clave:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Debe cambiar su contraseña antes de continuar.")
    return u


def requiere(*codigos: str):
    """Dependencia: el usuario debe tener TODOS los permisos indicados."""
    def _dep(u: Usuario = Depends(usuario_operativo)) -> Usuario:
        faltan = set(codigos) - u.permisos()
        if faltan:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permiso para esta acción.")
        return u
    return _dep


def requiere_alguno(*codigos: str):
    def _dep(u: Usuario = Depends(usuario_operativo)) -> Usuario:
        if not set(codigos) & u.permisos():
            raise HTTPException(status.HTTP_403_FORBIDDEN, "No tiene permiso para esta acción.")
        return u
    return _dep
