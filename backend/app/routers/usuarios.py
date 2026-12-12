# CAPA: Transversal · usuarios, perfiles y permisos (API)
"""Módulo de usuarios, perfiles (roles) y permisos."""
from __future__ import annotations

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..capa5_persistencia.db import get_db
from ..capa5_persistencia.models import Permiso, Rol, Usuario
from ..transversal.deps import auditar, ip_de, requiere
from ..transversal.security import clave_temporal, hash_clave, politica_clave, utc

router = APIRouter(prefix="/api", tags=["usuarios y perfiles"])


def _u(u: Usuario) -> dict:
    return {"id": u.id, "usuario": u.usuario, "nombre": u.nombre, "correo": u.correo, "cargo": u.cargo,
            "rol_id": u.rol_id, "rol": u.rol.nombre if u.rol else None, "activo": u.activo,
            "debe_cambiar_clave": u.debe_cambiar_clave,
            "bloqueado": bool(u.bloqueado_hasta and utc(u.bloqueado_hasta) > datetime.now(timezone.utc)),
            "ultimo_acceso": utc(u.ultimo_acceso).isoformat() if u.ultimo_acceso else None,
            "creado": utc(u.creado).isoformat()}


class UsuarioNuevo(BaseModel):
    usuario: str = Field(min_length=3, max_length=60)
    nombre: str = Field(min_length=2, max_length=120)
    correo: str = Field(default="", max_length=160)
    cargo: str = Field(default="", max_length=120)
    rol_id: int
    clave: str | None = Field(default=None, max_length=200)


class UsuarioEdicion(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    correo: str | None = Field(default=None, max_length=160)
    cargo: str | None = Field(default=None, max_length=120)
    rol_id: int | None = None
    activo: bool | None = None


def _admins_activos(db: Session) -> int:
    return db.scalar(select(func.count(Usuario.id)).join(Rol).where(Rol.nombre == "Administrador", Usuario.activo.is_(True))) or 0


def _administrable(db: Session, uid: int) -> Usuario:
    from ..transversal.seed import USUARIO_PORTAL
    u = db.get(Usuario, uid)
    if not u or u.usuario == USUARIO_PORTAL:
        raise HTTPException(404, "Usuario no encontrado.")
    return u


@router.get("/usuarios")
def listar(_: Usuario = Depends(requiere("usuarios.ver")), db: Session = Depends(get_db)):
    from ..transversal.seed import USUARIO_PORTAL  # cuenta técnica del portal: no se administra desde aquí
    return [_u(u) for u in db.scalars(select(Usuario).where(Usuario.usuario != USUARIO_PORTAL).order_by(Usuario.nombre))]


@router.post("/usuarios", status_code=201)
def crear(d: UsuarioNuevo, request: Request, yo: Usuario = Depends(requiere("usuarios.gestionar")),
          db: Session = Depends(get_db)):
    login = d.usuario.strip().lower()
    if not re.fullmatch(r"[a-z0-9._-]{3,60}", login):
        raise HTTPException(400, "El usuario solo admite letras minúsculas, números, punto, guion y guion bajo.")
    if db.scalar(select(Usuario).where(func.lower(Usuario.usuario) == login)):
        raise HTTPException(409, "Ya existe un usuario con ese nombre.")
    rol = db.get(Rol, d.rol_id)
    if not rol:
        raise HTTPException(400, "El perfil indicado no existe.")
    clave = d.clave or clave_temporal()
    motivo = politica_clave(clave)
    if motivo:
        raise HTTPException(400, motivo)
    u = Usuario(usuario=login, nombre=d.nombre.strip(), correo=d.correo.strip(), cargo=d.cargo.strip(), rol=rol,
                clave_hash=hash_clave(clave), debe_cambiar_clave=True)
    db.add(u); db.flush()
    auditar(db, yo, "USUARIO_CREADO", f"{login} · perfil {rol.nombre}", ip_de(request)); db.commit()
    return {"usuario": _u(u), "clave_temporal": clave if not d.clave else None}


@router.put("/usuarios/{uid}")
def editar(uid: int, d: UsuarioEdicion, request: Request, yo: Usuario = Depends(requiere("usuarios.gestionar")),
           db: Session = Depends(get_db)):
    u = _administrable(db, uid)
    cambios = []
    era_admin_activo = u.activo and u.rol.nombre == "Administrador"
    if d.nombre is not None: u.nombre = d.nombre.strip(); cambios.append("nombre")
    if d.correo is not None: u.correo = d.correo.strip(); cambios.append("correo")
    if d.cargo is not None: u.cargo = d.cargo.strip(); cambios.append("cargo")
    if d.rol_id is not None and d.rol_id != u.rol_id:
        rol = db.get(Rol, d.rol_id)
        if not rol:
            raise HTTPException(400, "El perfil indicado no existe.")
        u.rol = rol; u.version_token += 1; cambios.append(f"perfil→{rol.nombre}")
    if d.activo is not None and d.activo != u.activo:
        if u.id == yo.id and not d.activo:
            raise HTTPException(400, "No puede desactivar su propia cuenta.")
        u.activo = d.activo; u.version_token += 1; cambios.append("activada" if d.activo else "desactivada")
    db.flush()
    if era_admin_activo and not (u.activo and u.rol.nombre == "Administrador") and _admins_activos(db) == 0:
        db.rollback()
        raise HTTPException(400, "Debe quedar al menos un administrador activo.")
    auditar(db, yo, "USUARIO_EDITADO", f"{u.usuario}: {', '.join(cambios) or 'sin cambios'}", ip_de(request)); db.commit()
    return _u(u)


@router.post("/usuarios/{uid}/restablecer-clave")
def restablecer(uid: int, request: Request, yo: Usuario = Depends(requiere("usuarios.gestionar")),
                db: Session = Depends(get_db)):
    u = _administrable(db, uid)
    clave = clave_temporal()
    u.clave_hash = hash_clave(clave); u.debe_cambiar_clave = True; u.version_token += 1
    u.intentos_fallidos = 0; u.bloqueado_hasta = None
    auditar(db, yo, "CLAVE_RESTABLECIDA", u.usuario, ip_de(request)); db.commit()
    return {"clave_temporal": clave}


# ---------------- perfiles y permisos ----------------
class RolDatos(BaseModel):
    nombre: str = Field(min_length=3, max_length=80)
    descripcion: str = Field(default="", max_length=300)
    permisos: list[str] = []


def _r(r: Rol, n_usuarios: int) -> dict:
    return {"id": r.id, "nombre": r.nombre, "descripcion": r.descripcion, "es_sistema": r.es_sistema,
            "permisos": sorted(p.codigo for p in r.permisos), "usuarios": n_usuarios}


@router.get("/permisos")
def permisos(_: Usuario = Depends(requiere("usuarios.ver")), db: Session = Depends(get_db)):
    return [{"codigo": p.codigo, "nombre": p.nombre, "modulo": p.modulo, "descripcion": p.descripcion}
            for p in db.scalars(select(Permiso).order_by(Permiso.id))]


@router.get("/roles")
def roles(_: Usuario = Depends(requiere("usuarios.ver")), db: Session = Depends(get_db)):
    cuenta = dict(db.execute(select(Usuario.rol_id, func.count(Usuario.id)).group_by(Usuario.rol_id)).all())
    return [_r(r, cuenta.get(r.id, 0)) for r in db.scalars(select(Rol).order_by(Rol.id))]


def _permisos_validos(db: Session, codigos: list[str]) -> list[Permiso]:
    ps = list(db.scalars(select(Permiso).where(Permiso.codigo.in_(codigos))))
    if len(ps) != len(set(codigos)):
        raise HTTPException(400, "Hay permisos desconocidos en la lista.")
    return ps


@router.post("/roles", status_code=201)
def crear_rol(d: RolDatos, request: Request, yo: Usuario = Depends(requiere("roles.gestionar")), db: Session = Depends(get_db)):
    if db.scalar(select(Rol).where(func.lower(Rol.nombre) == d.nombre.strip().lower())):
        raise HTTPException(409, "Ya existe un perfil con ese nombre.")
    r = Rol(nombre=d.nombre.strip(), descripcion=d.descripcion.strip(), permisos=_permisos_validos(db, d.permisos))
    db.add(r); db.flush()
    auditar(db, yo, "PERFIL_CREADO", f"{r.nombre}: {', '.join(sorted(d.permisos))}", ip_de(request)); db.commit()
    return _r(r, 0)


@router.put("/roles/{rid}")
def editar_rol(rid: int, d: RolDatos, request: Request, yo: Usuario = Depends(requiere("roles.gestionar")),
               db: Session = Depends(get_db)):
    r = db.get(Rol, rid)
    if not r:
        raise HTTPException(404, "Perfil no encontrado.")
    if r.nombre == "Administrador":
        raise HTTPException(400, "El perfil Administrador no se modifica: conserva todos los permisos.")
    otro = db.scalar(select(Rol).where(func.lower(Rol.nombre) == d.nombre.strip().lower(), Rol.id != rid))
    if otro:
        raise HTTPException(409, "Ya existe un perfil con ese nombre.")
    r.nombre = d.nombre.strip(); r.descripcion = d.descripcion.strip(); r.permisos = _permisos_validos(db, d.permisos)
    for u in r.usuarios:  # los permisos cambian: se renuevan las sesiones de ese perfil
        u.version_token += 1
    auditar(db, yo, "PERFIL_EDITADO", f"{r.nombre}: {', '.join(sorted(d.permisos))}", ip_de(request)); db.commit()
    return _r(r, len(r.usuarios))


@router.delete("/roles/{rid}")
def borrar_rol(rid: int, request: Request, yo: Usuario = Depends(requiere("roles.gestionar")), db: Session = Depends(get_db)):
    r = db.get(Rol, rid)
    if not r:
        raise HTTPException(404, "Perfil no encontrado.")
    if r.es_sistema:
        raise HTTPException(400, "Los perfiles del sistema no se eliminan; puede editarlos.")
    if r.usuarios:
        raise HTTPException(400, "El perfil tiene usuarios asignados. Reasígnelos antes de eliminarlo.")
    db.delete(r)
    auditar(db, yo, "PERFIL_ELIMINADO", r.nombre, ip_de(request)); db.commit()
    return {"ok": True}
