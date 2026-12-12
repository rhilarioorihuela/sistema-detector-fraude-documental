# CAPA: Transversal · autenticación (API)
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Usuario
from ..config import BLOQUEO_MINUTOS, MAX_INTENTOS
from ..transversal.deps import auditar, ip_de, usuario_actual
from ..transversal.security import crear_token, hash_clave, politica_clave, utc, verificar_clave

router = APIRouter(prefix="/api/auth", tags=["autenticación"])


class Login(BaseModel):
    usuario: str = Field(min_length=1, max_length=60)
    clave: str = Field(min_length=1, max_length=200)


class CambioClave(BaseModel):
    actual: str
    nueva: str = Field(max_length=200)


def perfil(u: Usuario) -> dict:
    return {"id": u.id, "usuario": u.usuario, "nombre": u.nombre, "correo": u.correo, "cargo": u.cargo,
            "rol": u.rol.nombre if u.rol else None, "permisos": sorted(u.permisos()),
            "debe_cambiar_clave": u.debe_cambiar_clave,
            "ultimo_acceso": utc(u.ultimo_acceso).isoformat() if u.ultimo_acceso else None}


@router.post("/login")
def login(datos: Login, request: Request, db: Session = Depends(get_db)):
    ip = ip_de(request)
    u = db.scalar(select(Usuario).where(func.lower(Usuario.usuario) == datos.usuario.strip().lower()))
    ahora = datetime.now(timezone.utc)
    generico = HTTPException(401, "Usuario o contraseña incorrectos.")
    from ..transversal.seed import USUARIO_PORTAL
    if u is not None and u.usuario == USUARIO_PORTAL:  # cuenta técnica: nunca inicia sesión
        u = None
    if u is None:
        verificar_clave(datos.clave, hash_clave("tiempo-constante"))  # evita distinguir usuarios por tiempo
        auditar(db, None, "LOGIN_FALLIDO", f"usuario inexistente: {datos.usuario[:60]}", ip); db.commit()
        raise generico
    if u.bloqueado_hasta and utc(u.bloqueado_hasta) > ahora:
        minutos = int((utc(u.bloqueado_hasta) - ahora).total_seconds() // 60) + 1
        raise HTTPException(423, f"Cuenta bloqueada temporalmente por intentos fallidos. Intente en {minutos} min.")
    if not verificar_clave(datos.clave, u.clave_hash):
        u.intentos_fallidos += 1
        detalle = f"intento {u.intentos_fallidos}"
        if u.intentos_fallidos >= MAX_INTENTOS:
            u.bloqueado_hasta = ahora + timedelta(minutes=BLOQUEO_MINUTOS); u.intentos_fallidos = 0
            detalle += f"; bloqueada {BLOQUEO_MINUTOS} min"
        auditar(db, u, "LOGIN_FALLIDO", detalle, ip); db.commit()
        raise generico
    if not u.activo:
        auditar(db, u, "LOGIN_RECHAZADO", "cuenta desactivada", ip); db.commit()
        raise HTTPException(403, "La cuenta está desactivada. Contacte al administrador.")
    u.intentos_fallidos = 0; u.bloqueado_hasta = None
    previo = u.ultimo_acceso
    u.ultimo_acceso = ahora
    auditar(db, u, "LOGIN", "", ip); db.commit()
    datos_u = perfil(u)
    datos_u["ultimo_acceso"] = utc(previo).isoformat() if previo else None
    return {"token": crear_token(u.id, u.version_token), "usuario": datos_u}


@router.get("/yo")
def yo(u: Usuario = Depends(usuario_actual)):
    return perfil(u)


@router.post("/cambiar-clave")
def cambiar_clave(datos: CambioClave, request: Request, u: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    if not verificar_clave(datos.actual, u.clave_hash):
        raise HTTPException(400, "La contraseña actual no es correcta.")
    motivo = politica_clave(datos.nueva)
    if motivo:
        raise HTTPException(400, motivo)
    if verificar_clave(datos.nueva, u.clave_hash):
        raise HTTPException(400, "La nueva contraseña debe ser distinta de la actual.")
    u.clave_hash = hash_clave(datos.nueva); u.debe_cambiar_clave = False
    u.version_token += 1  # cierra las demás sesiones
    auditar(db, u, "CAMBIO_CLAVE", "", ip_de(request)); db.commit()
    return {"token": crear_token(u.id, u.version_token), "usuario": perfil(u)}


@router.post("/salir")
def salir(request: Request, u: Usuario = Depends(usuario_actual), db: Session = Depends(get_db)):
    auditar(db, u, "LOGOUT", "", ip_de(request)); db.commit()
    return {"ok": True}
