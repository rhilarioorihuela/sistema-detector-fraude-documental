# CAPA: 5 · Persistencia (archivos de cada análisis)
"""Capa 5 · almacén de archivos de cada análisis: datos/analisis/<código>/

    entrada.<ext>        archivo original tal como llegó (su SHA-256 queda en la base)
    referencia.<ext>     máscara de la alteración real, si se adjuntó
    resultado.json       JSON COMPLETO del veredicto de la Capa 4 (con model_version)
    evidencia/           figuras para el revisor (superposición, mapa de calor, máscara PNG, recortes)
"""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from ..config import ANALISIS_DIR


def carpeta(codigo: str) -> Path:
    p = ANALISIS_DIR / codigo
    p.mkdir(parents=True, exist_ok=True)
    return p


def guardar_entrada(codigo: str, data: bytes, ext: str, referencia: tuple[bytes, str] | None = None) -> None:
    d = carpeta(codigo)
    (d / f"entrada{ext}").write_bytes(data)
    if referencia:
        (d / f"referencia{referencia[1]}").write_bytes(referencia[0])


def archivo_entrada(codigo: str) -> Path:
    p = next(iter(sorted(carpeta(codigo).glob("entrada.*"))), None)
    if p is None:
        raise FileNotFoundError("No se encontró el archivo de entrada del análisis.")
    return p


def archivo_referencia(codigo: str) -> Path | None:
    return next(iter(sorted(carpeta(codigo).glob("referencia.*"))), None)


def guardar_resultado(codigo: str, resultado: dict, imagenes: dict[str, bytes]) -> None:
    d = carpeta(codigo)
    ev = d / "evidencia"; ev.mkdir(exist_ok=True)
    for nombre, datos in imagenes.items():
        (ev / nombre).write_bytes(datos)
    (d / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=2), encoding="utf-8")


def evidencia(codigo: str) -> Path:
    return carpeta(codigo) / "evidencia"


def imagenes_evidencia(codigo: str) -> list[str]:
    ev = evidencia(codigo)
    return sorted(p.name for p in ev.iterdir()) if ev.is_dir() else []


def eliminar(codigo: str) -> None:
    shutil.rmtree(ANALISIS_DIR / codigo, ignore_errors=True)
