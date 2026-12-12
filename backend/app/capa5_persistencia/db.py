# CAPA: 5 · Persistencia (conexión a la base)
"""Capa 5 · conexión a la base de datos (SQLite en la laptop, PostgreSQL en Docker)."""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from ..config import DB_URL

_kw = {"pool_pre_ping": True}
if DB_URL.startswith("sqlite"):
    _kw["connect_args"] = {"check_same_thread": False}

engine = create_engine(DB_URL, **_kw)

if DB_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(conn, _):  # integridad referencial y escritura concurrente
        cur = conn.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA journal_mode=WAL")
        cur.close()

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
