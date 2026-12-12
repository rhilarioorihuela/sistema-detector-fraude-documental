# CAPA: Transversal · documentación (genera docs/CAPAS.md a partir de las marcas CAPA del código)
"""Mapa de capas del código: lee la línea `CAPA: …` de cada archivo fuente y escribe docs/CAPAS.md.

Cada archivo fuente lleva en sus primeras líneas una marca con su capa (1 Captura · 2 Ingesta ·
3 Preprocesamiento · 4 Análisis · 5 Persistencia · 6 Presentación · Transversal). Dentro de los archivos que
mezclan capas, comentarios `CAPA n · …` señalan cada tramo (endpoints de la API, secciones de la interfaz,
pasos de la cola). tests/test_capas.py comprueba que ningún archivo quede sin marca.

    .venv\\Scripts\\python scripts\\mapa_capas.py          # reescribe docs/CAPAS.md
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETAS = ("backend", "capa4", "frontend", "scripts", "tests")
EXTENSIONES = {".py", ".js", ".css", ".html", ".ps1", ".sh"}
EXCLUIR = ("capa4/vendor/", "__pycache__", "/.venv/")
MARCA = re.compile(r"CAPA:\s*(.+?)\s*(?:\*/|-->|#\})?\s*$")
INTERNA = re.compile(r"(?:#|//)\s.*?\bCAPA\s+([0-9][^:]*?|Transversal[^:]*?)(?::\s*(.+?))?\s*$")
NOMBRES = {"1": "Capa 1 · Captura", "2": "Capa 2 · Ingesta", "3": "Capa 3 · Preprocesamiento", "4": "Capa 4 · Análisis",
           "5": "Capa 5 · Persistencia", "6": "Capa 6 · Presentación", "T": "Transversal"}


def archivos() -> list[Path]:
    out = []
    for c in CARPETAS:
        for p in sorted((RAIZ / c).rglob("*")):
            rel = p.relative_to(RAIZ).as_posix()
            if p.is_file() and p.suffix in EXTENSIONES and not any(x in "/" + rel for x in EXCLUIR):
                out.append(p)
    return out


def marca(p: Path) -> str | None:
    for ln in p.read_text(encoding="utf-8").splitlines()[:3]:
        m = MARCA.search(ln)
        if m:
            return m.group(1)
    return None


def capa(etiqueta: str) -> str:
    return "T" if etiqueta.startswith("Transversal") else etiqueta[0]


def generar() -> str:
    grupos: dict[str, list[tuple[str, str]]] = {k: [] for k in NOMBRES}
    internas = []
    for p in archivos():
        rel = p.relative_to(RAIZ).as_posix()
        et = marca(p)
        if et is None:
            raise SystemExit(f"{rel}: sin marca CAPA en las primeras líneas")
        grupos[capa(et)].append((rel, et))
        for n, ln in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if n > 3:
                m = INTERNA.search(ln)
                if m:
                    internas.append((rel, n, m.group(1).strip(), (m.group(2) or "").strip()))
    L = ["# Mapa de capas del código de ForenseDOC", "",
         "Generado por `scripts/mapa_capas.py` a partir de la marca `CAPA:` que lleva cada archivo en sus primeras "
         "líneas. No se edita a mano: tras añadir o mover un archivo, póngale su marca y vuelva a ejecutar el script.",
         "", "| Capa | Qué hace | Dónde |", "|---|---|---|",
         "| 1 · Captura | Foto o escaneo del comprobante (fuera del sistema); instrucciones al usuario | `frontend/js/app.js` (nuevo análisis, portal) |",
         "| 2 · Ingesta | Recibe el archivo, registra su SHA-256 y lo encola | `backend/app/capa2_ingesta/` |",
         "| 3 · Preprocesamiento | JPEG intacto o convertido, hash de lo enviado, revisión de origen | `backend/app/capa3_preproceso/` |",
         "| 4 · Análisis | Siete pasos y cuatro módulos (FFDN), contrato JSON | `capa4/` |",
         "| 5 · Persistencia | Base de datos, archivos y veredicto con model_version | `backend/app/capa5_persistencia/` |",
         "| 6 · Presentación | Revisor, informes, reclamos, interfaz web | `backend/app/capa6_presentacion/`, `routers/`, `frontend/` |",
         "| Transversal | Configuración, usuarios, permisos, auditoría, operación | `backend/app/transversal/`, `config.py`, `scripts/` |",
         ""]
    for k, nombre in NOMBRES.items():
        if grupos[k]:
            L += [f"## {nombre}", "", "| Archivo | Marca |", "|---|---|"]
            L += [f"| `{rel}` | {et} |" for rel, et in grupos[k]]
            L.append("")
    if internas:
        L += ["## Tramos marcados dentro de los archivos", "",
              "Los archivos que atraviesan varias capas llevan un comentario `CAPA n · …` en cada tramo.", "",
              "| Archivo:línea | Capa | Tramo |", "|---|---|---|"]
        L += [f"| `{rel}:{n}` | {c} | {d} |" for rel, n, c, d in internas]
        L.append("")
    return "\n".join(L)


if __name__ == "__main__":
    texto = generar()
    (RAIZ / "docs" / "CAPAS.md").write_text(texto, encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"docs/CAPAS.md · {texto.count(chr(10))} líneas")
