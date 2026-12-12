# CAPA: Transversal · prueba de que todo archivo fuente declara su capa
"""Cada archivo fuente lleva su marca CAPA y docs/CAPAS.md está al día (scripts/mapa_capas.py)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def _mapa():
    spec = importlib.util.spec_from_file_location("mapa_capas", RAIZ / "scripts" / "mapa_capas.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_todo_archivo_fuente_declara_su_capa():
    m = _mapa()
    sin = [p.relative_to(RAIZ).as_posix() for p in m.archivos() if m.marca(p) is None]
    assert not sin, f"archivos sin marca CAPA: {sin}"


def test_mapa_de_capas_actualizado():
    m = _mapa()
    assert (RAIZ / "docs" / "CAPAS.md").read_text(encoding="utf-8") == m.generar(), \
        "docs/CAPAS.md no está al día: ejecute scripts/mapa_capas.py"
