# CAPA: Transversal · composición de las capas en el servidor
"""ForenseDOC · servidor web: compone las capas del sistema en una sola aplicación.

    Capa 1  captura          foto o escaneo del comprobante (fuera del sistema)
    Capa 2  ingesta          capa2_ingesta/   recepción de archivos, cola y su consumidor
    Capa 3  preprocesamiento capa3_preproceso/ formato y tamaño, declarados en `preproceso`
    Capa 4  análisis         capa4/ (raíz)    proceso de 7 pasos y 4 módulos, contrato JSON
    Capa 5  persistencia     capa5_persistencia/ base de datos, archivos, veredicto con model_version
    Capa 6  presentación     capa6_presentacion/ + routers/ + frontend/  revisor, informes, reclamos
    Transversal              transversal/     usuarios, permisos, contraseñas, tokens y auditoría
"""
from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import FRONTEND, RAIZ

if str(RAIZ) not in sys.path:  # el paquete «capa4» vive en la raíz del proyecto
    sys.path.insert(0, str(RAIZ))

from .capa2_ingesta import cola  # noqa: E402
from .capa5_persistencia.db import SessionLocal  # noqa: E402
from .capa5_persistencia.migraciones import migrar  # noqa: E402
from .routers import analisis, auth, reclamos, sistema, usuarios  # noqa: E402
from .transversal.seed import sembrar  # noqa: E402

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")


@asynccontextmanager
async def ciclo(app: FastAPI):
    migrar()
    with SessionLocal() as db:
        sembrar(db)
    cola.iniciar()
    yield


app = FastAPI(title="ForenseDOC", version=__version__, lifespan=ciclo, docs_url="/api/docs", redoc_url=None)
for r in (auth.router, usuarios.router, analisis.router, reclamos.router, sistema.router):
    app.include_router(r)


@app.middleware("http")
async def cabeceras_seguridad(request: Request, call_next):
    resp = await call_next(request)
    resp.headers.setdefault("X-Content-Type-Options", "nosniff")
    resp.headers.setdefault("X-Frame-Options", "DENY")
    resp.headers.setdefault("Referrer-Policy", "no-referrer")
    return resp


@app.get("/api/salud")
def salud():
    return {"ok": True, "version": __version__}


@app.exception_handler(404)
async def no_encontrado(request: Request, exc):
    if request.url.path.startswith("/api/"):
        detalle = getattr(exc, "detail", "No encontrado.")
        return JSONResponse({"detail": detalle}, status_code=404)
    return FileResponse(FRONTEND / "index.html")


app.mount("/", StaticFiles(directory=FRONTEND, html=True), name="interfaz")
