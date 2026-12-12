# CAPA: 5 · Persistencia (esquema y migraciones)
"""Capa 5 · esquema de la base: crea las tablas y añade las columnas que llegaron después de la v2.0
(create_all no altera tablas que ya existen)."""
from __future__ import annotations

from sqlalchemy import inspect, text

from .db import Base, engine

COLUMNAS_NUEVAS = {"analisis": (("lectura_json", "TEXT DEFAULT ''"), ("asistente_json", "TEXT DEFAULT ''"),
                                  ("canal_mensajeria", "BOOLEAN"))}


def migrar() -> None:
    from . import models  # noqa: F401 - registra las tablas en Base.metadata
    Base.metadata.create_all(engine)
    for tabla, columnas in COLUMNAS_NUEVAS.items():
        existentes = {c["name"] for c in inspect(engine).get_columns(tabla)}
        for col, tipo in columnas:
            if col not in existentes:
                with engine.begin() as cx:
                    cx.execute(text(f"ALTER TABLE {tabla} ADD COLUMN {col} {tipo}"))
