# CAPA: 5 · Persistencia (modelo de datos)
"""Modelo de datos: usuarios, perfiles (roles), permisos, análisis, validaciones y auditoría."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Table, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def ahora() -> datetime:
    return datetime.now(timezone.utc)


rol_permiso = Table(
    "rol_permiso", Base.metadata,
    Column("rol_id", ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
    Column("permiso_id", ForeignKey("permisos.id", ondelete="CASCADE"), primary_key=True),
)


class Permiso(Base):
    __tablename__ = "permisos"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    modulo: Mapped[str] = mapped_column(String(60))
    descripcion: Mapped[str] = mapped_column(String(300), default="")


class Rol(Base):
    __tablename__ = "roles"
    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(80), unique=True)
    descripcion: Mapped[str] = mapped_column(String(300), default="")
    es_sistema: Mapped[bool] = mapped_column(Boolean, default=False)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    permisos: Mapped[list[Permiso]] = relationship(secondary=rol_permiso, lazy="selectin")
    usuarios: Mapped[list[Usuario]] = relationship(back_populates="rol")


class Usuario(Base):
    __tablename__ = "usuarios"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    nombre: Mapped[str] = mapped_column(String(120))
    correo: Mapped[str] = mapped_column(String(160), default="")
    cargo: Mapped[str] = mapped_column(String(120), default="")
    clave_hash: Mapped[str] = mapped_column(String(255))
    rol_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    activo: Mapped[bool] = mapped_column(Boolean, default=True)
    debe_cambiar_clave: Mapped[bool] = mapped_column(Boolean, default=True)
    intentos_fallidos: Mapped[int] = mapped_column(Integer, default=0)
    bloqueado_hasta: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    ultimo_acceso: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    version_token: Mapped[int] = mapped_column(Integer, default=0)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    rol: Mapped[Rol] = relationship(back_populates="usuarios", lazy="joined")

    def permisos(self) -> set[str]:
        return {p.codigo for p in self.rol.permisos} if self.rol else set()


class Analisis(Base):
    __tablename__ = "analisis"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, index=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    nombre_archivo: Mapped[str] = mapped_column(String(255))
    tipo_documento: Mapped[str] = mapped_column(String(60), default="Comprobante")
    referencia_caso: Mapped[str] = mapped_column(String(120), default="")
    observaciones: Mapped[str] = mapped_column(Text, default="")
    sha256_original: Mapped[str] = mapped_column(String(64), index=True)
    tiene_referencia: Mapped[bool] = mapped_column(Boolean, default=False)
    estado: Mapped[str] = mapped_column(String(20), default="EN_COLA", index=True)
    error: Mapped[str] = mapped_column(Text, default="")
    # veredicto
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    categoria: Mapped[str | None] = mapped_column(String(40), nullable=True, index=True)
    termino: Mapped[str | None] = mapped_column(String(120), nullable=True)
    doc_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    certeza_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    certeza_fuente: Mapped[str | None] = mapped_column(String(40), nullable=True)
    iou: Mapped[float | None] = mapped_column(Float, nullable=True)
    f1: Mapped[float | None] = mapped_column(Float, nullable=True)
    n_regiones: Mapped[int | None] = mapped_column(Integer, nullable=True)
    captura_degradada: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    canal_mensajeria: Mapped[bool | None] = mapped_column(Boolean, nullable=True)   # capture.canal_mensajeria (11-dic)
    model_version: Mapped[str | None] = mapped_column(String(160), nullable=True)
    perfil_modelo: Mapped[str | None] = mapped_column(String(40), nullable=True)
    dispositivo: Mapped[str | None] = mapped_column(String(20), nullable=True)
    tiempo_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    resultado_json: Mapped[str] = mapped_column(Text, default="")
    interpretacion_json: Mapped[str] = mapped_column(Text, default="")
    estado_validacion: Mapped[str] = mapped_column(String(20), default="PENDIENTE", index=True)
    # lectura del comprobante (OCR), sus cuentas y la consulta al emisor: ayuda al revisor, no cambia el veredicto
    lectura_json: Mapped[str] = mapped_column(Text, default="")
    # segunda lectura opcional con un modelo de IA externo (Claude), pedida por un revisor; no cambia el veredicto
    asistente_json: Mapped[str] = mapped_column(Text, default="")
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora, index=True)
    completado: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    usuario: Mapped[Usuario] = relationship(lazy="joined")
    validacion: Mapped[Validacion | None] = relationship(back_populates="analisis", uselist=False,
                                                           lazy="joined", cascade="all, delete-orphan")


class Validacion(Base):
    __tablename__ = "validaciones"
    __table_args__ = (UniqueConstraint("analisis_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    analisis_id: Mapped[int] = mapped_column(ForeignKey("analisis.id", ondelete="CASCADE"))
    revisor_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    dictamen: Mapped[str] = mapped_column(String(40))
    comentario: Mapped[str] = mapped_column(Text, default="")
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    analisis: Mapped[Analisis] = relationship(back_populates="validacion")
    revisor: Mapped[Usuario] = relationship(lazy="joined")


class Reclamo(Base):
    """Reclamo de un cliente que llega con la foto de su comprobante (lógica de tickets del sistema del equipo).

    La boleta se analiza como cualquier documento (un Analisis). El revisor dictamina sobre la boleta, decide si el
    reclamo procede y responde al cliente. La respuesta queda como correo SIMULADO: se registra, no se envía."""
    __tablename__ = "reclamos"
    id: Mapped[int] = mapped_column(primary_key=True)
    codigo: Mapped[str] = mapped_column(String(30), unique=True, index=True)  # TK-2026-00012
    cliente_nombre: Mapped[str] = mapped_column(String(160))
    cliente_correo: Mapped[str] = mapped_column(String(254))
    cliente_documento: Mapped[str] = mapped_column(String(20), default="")      # DNI / RUC (opcional)
    motivo: Mapped[str] = mapped_column(Text)
    tipo_reclamo: Mapped[str] = mapped_column(String(40), default="OTRO")
    monto_reclamado: Mapped[float | None] = mapped_column(Float, nullable=True)
    canal: Mapped[str] = mapped_column(String(20), default="web")               # web | correo | whatsapp | tienda
    analisis_id: Mapped[int] = mapped_column(ForeignKey("analisis.id", ondelete="CASCADE"), index=True)
    registrado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)  # None = portal
    estado: Mapped[str] = mapped_column(String(20), default="ABIERTO", index=True)   # ABIERTO | RESPONDIDO
    resolucion: Mapped[str | None] = mapped_column(String(20), nullable=True)       # PROCEDE | NO_PROCEDE | FALTA_INFO
    respuesta: Mapped[str] = mapped_column(Text, default="")
    revisor_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"), nullable=True)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora, index=True)
    vence: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    respondido: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    analisis: Mapped[Analisis] = relationship(lazy="joined")
    registrado_por: Mapped[Usuario | None] = relationship(foreign_keys=[registrado_por_id], lazy="joined")
    revisor: Mapped[Usuario | None] = relationship(foreign_keys=[revisor_id], lazy="joined")
    correos: Mapped[list[Correo]] = relationship(back_populates="reclamo", order_by="Correo.id",
                                                   cascade="all, delete-orphan", lazy="selectin")


class Correo(Base):
    """Bandeja de salida. Los correos son SIMULADOS: se guardan tal como saldrían y no se envían a nadie."""
    __tablename__ = "correos"
    id: Mapped[int] = mapped_column(primary_key=True)
    reclamo_id: Mapped[int] = mapped_column(ForeignKey("reclamos.id", ondelete="CASCADE"), index=True)
    para: Mapped[str] = mapped_column(String(254))
    asunto: Mapped[str] = mapped_column(String(255))
    cuerpo: Mapped[str] = mapped_column(Text)
    modo: Mapped[str] = mapped_column(String(20), default="SIMULADO")
    enviado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    reclamo: Mapped[Reclamo] = relationship(back_populates="correos")


class Auditoria(Base):
    __tablename__ = "auditoria"
    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    usuario_nombre: Mapped[str] = mapped_column(String(60), default="")
    accion: Mapped[str] = mapped_column(String(60), index=True)
    detalle: Mapped[str] = mapped_column(Text, default="")
    ip: Mapped[str] = mapped_column(String(64), default="")
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora, index=True)
