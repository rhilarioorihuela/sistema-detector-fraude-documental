# CAPA: Transversal · permisos, perfiles y administrador inicial
"""Catálogo de permisos, perfiles por defecto y administrador inicial."""
from __future__ import annotations

import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..capa5_persistencia.models import Permiso, Rol, Usuario
from ..config import DATOS
from .security import clave_temporal, hash_clave

PERMISOS = [
    # codigo, nombre, modulo, descripcion
    ("panel.ver", "Ver panel", "Panel", "Indicadores generales del sistema."),
    ("analisis.crear", "Analizar documentos", "Análisis", "Subir imágenes y ejecutar el modelo."),
    ("analisis.ver_propios", "Ver análisis propios", "Análisis", "Consultar los análisis que creó el usuario."),
    ("analisis.ver_todos", "Ver todos los análisis", "Historial", "Consultar análisis de cualquier usuario."),
    ("analisis.validar", "Validar resultados", "Validación", "Emitir el dictamen humano de un análisis."),
    ("analisis.eliminar", "Eliminar análisis", "Historial", "Borrar un análisis y su evidencia."),
    ("reportes.descargar", "Descargar reportes", "Reportes", "Exportar reportes HTML y PDF."),
    ("reclamos.ver", "Ver reclamos", "Reclamos", "Bandeja de reclamos de clientes y su historial."),
    ("reclamos.registrar", "Registrar reclamos", "Reclamos", "Ingresar el reclamo de un cliente con su comprobante."),
    ("reclamos.atender", "Atender reclamos", "Reclamos", "Dictaminar la boleta, resolver el reclamo y responder al cliente."),
    ("usuarios.ver", "Ver usuarios", "Usuarios", "Listar cuentas del sistema."),
    ("usuarios.gestionar", "Gestionar usuarios", "Usuarios", "Crear, editar, bloquear y restablecer cuentas."),
    ("roles.gestionar", "Gestionar perfiles", "Perfiles", "Crear perfiles y asignar permisos."),
    ("auditoria.ver", "Ver auditoría", "Auditoría", "Consultar la bitácora de acciones."),
    ("sistema.ver", "Ver estado del sistema", "Sistema", "GPU, modelo y calibración."),
    ("sistema.gestionar", "Administrar el modelo", "Sistema", "Descargar pesos y recargar el modelo."),
]

ROLES = {
    "Administrador": ("Control total del sistema.", [p[0] for p in PERMISOS]),
    "Analista forense": ("Ejecuta análisis y descarga sus reportes.",
                         ["panel.ver", "analisis.crear", "analisis.ver_propios", "reportes.descargar"]),
    "Revisor": ("Valida los resultados del modelo (dictamen humano) y atiende reclamos.",
                ["panel.ver", "analisis.ver_propios", "analisis.ver_todos", "analisis.validar", "reportes.descargar",
                 "reclamos.ver", "reclamos.atender"]),
    "Auditor": ("Consulta historial y bitácora, sin modificar.",
                ["panel.ver", "analisis.ver_todos", "reportes.descargar", "auditoria.ver", "sistema.ver", "reclamos.ver"]),
    "Atención al cliente": ("Registra los reclamos que llegan por tienda, correo o WhatsApp y consulta su estado.",
                            ["panel.ver", "reclamos.ver", "reclamos.registrar", "analisis.ver_propios", "reportes.descargar"]),
}
USUARIO_PORTAL = "portal.clientes"   # cuenta técnica (inactiva) a cuyo nombre se registran los reclamos del portal


def sembrar(db: Session) -> None:
    existentes = {p.codigo: p for p in db.scalars(select(Permiso))}
    nuevos = set()
    for codigo, nombre, modulo, desc in PERMISOS:
        if codigo not in existentes:
            p = Permiso(codigo=codigo, nombre=nombre, modulo=modulo, descripcion=desc)
            db.add(p); existentes[codigo] = p; nuevos.add(codigo)
    db.flush()
    primera_vez = db.scalar(select(Usuario).limit(1)) is None
    for nombre, (desc, codigos) in ROLES.items():
        rol = db.scalar(select(Rol).where(Rol.nombre == nombre))
        if rol is None:
            rol = Rol(nombre=nombre, descripcion=desc, es_sistema=True,
                      permisos=[existentes[c] for c in codigos])
            db.add(rol)
        else:
            # el administrador recibe siempre todos los permisos; los demás perfiles del sistema solo los que
            # aparecieron en esta versión (no se reponen los que un administrador quitó a propósito)
            faltan = [existentes[c] for c in codigos
                      if existentes[c] not in rol.permisos and (nombre == "Administrador" or c in nuevos)]
            rol.permisos.extend(faltan)
    db.flush()
    if db.scalar(select(Usuario).where(Usuario.usuario == USUARIO_PORTAL)) is None:
        db.add(Usuario(usuario=USUARIO_PORTAL, nombre="Portal de reclamos (clientes)", cargo="Cuenta técnica",
                       clave_hash=hash_clave(clave_temporal() + clave_temporal()), activo=False, debe_cambiar_clave=False,
                       rol=db.scalar(select(Rol).where(Rol.nombre == "Atención al cliente"))))
    db.flush()
    if primera_vez:
        admin_rol = db.scalar(select(Rol).where(Rol.nombre == "Administrador"))
        usuario = os.environ.get("FORENSEDOC_ADMIN_USUARIO", "admin")
        clave = os.environ.get("FORENSEDOC_ADMIN_CLAVE") or clave_temporal()
        db.add(Usuario(usuario=usuario, nombre="Administrador del sistema", clave_hash=hash_clave(clave),
                       rol=admin_rol, debe_cambiar_clave=True))
        if not os.environ.get("FORENSEDOC_ADMIN_CLAVE"):
            (DATOS / "CREDENCIALES_INICIALES.txt").write_text(
                "ForenseDOC - acceso inicial\n"
                f"Usuario: {usuario}\nContraseña temporal: {clave}\n\n"
                "El sistema pedirá cambiarla en el primer ingreso. Borre este archivo después.\n",
                encoding="utf-8")
    db.commit()
