# CAPA: 4 · Análisis (prueba de regresión)
"""Prueba de regresión de la Capa 4 (especificación operativa v1, §7).

Cinco boletas de demostración (3 alteradas, 2 auténticas) con el JSON de referencia guardado en
regresion/referencia.json. Criterio de paso: misma decisión, doc_score igual ±0,01, mismas regiones
(IoU de cajas > 0,9). Corre en cada cambio de código; necesita los pesos del modelo (si faltan, se omite).

    .venv\\Scripts\\python -m pytest -q tests\\capa4
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))
REFERENCIA = Path(__file__).parent / "regresion" / "referencia.json"


def _iou(a, b) -> float:
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx)); iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    inter = ix * iy
    return inter / float(aw * ah + bw * bh - inter)


@pytest.fixture(scope="module")
def capa4():
    pytest.importorskip("torch")
    from capa4 import Capa4, Config
    c = Capa4(Config(modelos_dir=RAIZ / "modelos"))
    if c.perfil_disponible() is None:
        pytest.skip("sin pesos del modelo en modelos/")
    return c


@pytest.mark.parametrize("doc", list(json.loads(REFERENCIA.read_text(encoding="utf-8"))))
def test_reproduce_la_referencia(capa4, doc):
    ref = json.loads(REFERENCIA.read_text(encoding="utf-8"))[doc]
    if ref["model_version"] != capa4.model_version():
        pytest.skip(f"la referencia es de {ref['model_version']}: regenerarla para {capa4.model_version()}")
    b = (RAIZ / "demo" / "boletas" / f"{doc}.jpg").read_bytes()
    r = capa4.analizar(b, doc_id=doc, sha256_esperado=hashlib.sha256(b).hexdigest())["resultado"]
    assert r["decision"] == ref["decision"]
    assert abs(r["doc_score"] - ref["doc_score"]) <= 0.01
    assert r["n_regions"] == ref["n_regions"]
    for a, b in zip(r["regions"], ref["regions"], strict=True):
        assert _iou(a["bbox"], b["bbox"]) > 0.9
    assert r["capture"]["captura_degradada"] == ref["captura_degradada"]
    assert r["capture"]["canal_mensajeria"] == ref["canal_mensajeria"]   # 11-dic: calidad < 90 o lado < 600 px
    assert r["final_decision"] == "HUMANA"
