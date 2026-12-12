# CAPA: 4 · Análisis (servicio HTTP del contrato, solo 127.0.0.1)
"""Servicio HTTP de la Capa 4 para integrarla con otros sistemas (contrato publicado).

    uvicorn capa4.api:app --host 127.0.0.1 --port 8000

    POST /analizar   JSON de entrada -> JSON de veredicto (mismo esquema en error)
    GET  /salud      {ok, device}                  para el monitor
    GET  /version    model_version y calibración    para que la Capa 5 verifique qué versión sirve

ForenseDOC NO usa este servicio: llama a Capa4.analizar dentro de su propio proceso. Arrancarlo carga
una segunda copia de la red (unos 2,5 GB de GPU). No tiene autenticación: escúchelo solo en
127.0.0.1 o detrás de una red interna. Variables: CAPA4_MODELOS (carpeta de pesos y calibración),
CAPA4_DEVICE (auto | cuda | cpu).
"""
from __future__ import annotations

import hashlib
import os
import threading
import time
from pathlib import Path

from fastapi import Body, FastAPI
from fastapi.responses import JSONResponse

from . import contrato
from .config import Config
from .errores import ErrorCapa4
from .pipeline import Capa4

_capa4: Capa4 | None = None
_lock = threading.Lock()
ESTADO_HTTP = {"ERROR_ENTRADA": 422, "ERROR_MODELO": 500}


def obtener() -> Capa4:
    global _capa4
    with _lock:
        if _capa4 is None:
            raiz = Path(__file__).resolve().parents[1]
            _capa4 = Capa4(Config(modelos_dir=Path(os.environ.get("CAPA4_MODELOS", raiz / "modelos")),
                                  dispositivo=os.environ.get("CAPA4_DEVICE", "auto")))
        return _capa4


app = FastAPI(title="Capa 4 · núcleo de análisis", version="1.0")


@app.post("/analizar")
def analizar(cuerpo: dict = Body(...)):
    t0 = time.perf_counter()
    doc_id, sha = (cuerpo or {}).get("doc_id"), None
    c4 = obtener()
    try:
        p = contrato.leer_peticion(cuerpo)
        sha = hashlib.sha256(p["jpeg"]).hexdigest()
        out = c4.analizar(p["jpeg"], doc_id=p["doc_id"], preproceso=p["preproceso"], opciones=p["opciones"],
                          sha256_esperado=p["sha256_esperado"])
        png = out["imagenes"]["mascara.png"] if p["devolver_mascara"] else None
        return contrato.salida_contrato(out["resultado"], png)
    except ErrorCapa4 as exc:
        try:
            version = c4.model_version() if c4.perfil_disponible() else None
        except Exception:  # noqa: BLE001 - la versión es informativa en un error
            version = None
        cuerpo_err = contrato.salida_error(doc_id, exc, sha256=sha, model_version=version,
                                           tiempo_ms=round((time.perf_counter() - t0) * 1000))
        return JSONResponse(cuerpo_err, status_code=ESTADO_HTTP.get(exc.codigo, 500))


@app.get("/salud")
def salud():
    c4 = obtener()
    return {"ok": True, "device": str(c4.device) if c4.perfil else c4.estado()["dispositivo"]["dispositivo"]}


@app.get("/version")
def version():
    return obtener().version()

