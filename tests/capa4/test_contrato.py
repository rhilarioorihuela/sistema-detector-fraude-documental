"""Prueba de contrato de la Capa 4 (especificación operativa v1, §7).

Entradas inválidas -> decision ERROR con el código correcto y el mismo esquema que un éxito; opciones
fuera de rango se acotan; la salida válida cumple el esquema publicado. Las entradas inválidas no
necesitan pesos ni GPU (el paso 1 va antes de cargar la red).
"""
from __future__ import annotations

import base64
import hashlib
import io
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ))


def _jpg(w=400, h=400) -> bytes:
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (w, h), (240, 236, 228)).save(b, "JPEG", quality=92); return b.getvalue()


def _png() -> bytes:
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (400, 400), "white").save(b, "PNG"); return b.getvalue()


@pytest.fixture(scope="module")
def api():
    pytest.importorskip("fastapi"); pytest.importorskip("httpx"); pytest.importorskip("torch")
    from fastapi.testclient import TestClient

    from capa4 import Capa4, Config
    from capa4 import api as modulo
    modulo._capa4 = Capa4(Config(modelos_dir=Path(__file__).parent / "sin_pesos"))  # sin pesos: solo el paso 1
    return TestClient(modulo.app)


@pytest.mark.parametrize("cuerpo, codigo", [
    ({"doc_id": "no-jpeg", "image_jpeg_b64": base64.b64encode(b"%PDF-1.7 hola").decode()}, "ERROR_ENTRADA"),
    ({"doc_id": "png", "image_jpeg_b64": base64.b64encode(_png()).decode()}, "ERROR_ENTRADA"),
    ({"doc_id": "sha", "image_jpeg_b64": base64.b64encode(_jpg()).decode(), "sha256_original": "0" * 64}, "ERROR_ENTRADA"),
    ({"doc_id": "vacio", "image_jpeg_b64": ""}, "ERROR_ENTRADA"),
    ({"doc_id": "b64", "image_jpeg_b64": "esto no es base64!"}, "ERROR_ENTRADA"),
    ({"doc_id": "chica", "image_jpeg_b64": base64.b64encode(_jpg(300, 600)).decode()}, "ERROR_ENTRADA"),
    ({"doc_id": "sin-pesos", "image_jpeg_b64": base64.b64encode(_jpg()).decode()}, "ERROR_MODELO"),
])
def test_errores_con_codigo_y_mismo_esquema(api, cuerpo, codigo):
    from capa4.contrato import CAMPOS_SALIDA
    r = api.post("/analizar", json=cuerpo)
    assert r.status_code == (422 if codigo == "ERROR_ENTRADA" else 500)
    j = r.json()
    assert j["decision"] == "ERROR" and j["error"]["codigo"] == codigo and j["error"]["mensaje"]
    assert j["final_decision"] == "HUMANA" and j["doc_id"] == cuerpo["doc_id"]
    assert set(CAMPOS_SALIDA) <= set(j)


def test_sha_correcto_pasa_el_paso_1():
    from capa4 import Config
    from capa4.paso1_entrada import validar_entrada
    b = _jpg()
    assert validar_entrada(b, Config(modelos_dir=Path(".")), hashlib.sha256(b).hexdigest())["ancho"] == 400


def test_opciones_acotadas_y_umbral_solo_calibrado():
    from capa4.config import Config, opciones_validas, umbral_documental
    op = opciones_validas({"modo_contexto": "expand", "alpha": 0.95, "otra": 1}, Config(modelos_dir=Path(".")))
    assert op.modo_contexto == "rescore" and op.alpha == 0.7
    cal = {"doc_threshold_fpr5": 0.895, "doc_threshold_fpr3": None}
    assert umbral_documental(cal, 0.03) == (0.895, 0.05)   # fpr3 sin calibrar: se aplica el de 5 %
    assert umbral_documental(cal, 0.05) == (0.895, 0.05)


def test_umbral_operativo_de_la_capa6():
    from capa4.config import Config, opciones_validas, umbral_aplicado
    cfg = Config(modelos_dir=Path("."))
    cal = {"doc_threshold_fpr5": 0.895}
    assert umbral_aplicado(cal, opciones_validas(None, cfg)) == (0.895, 0.05, "calibrado")
    assert umbral_aplicado(cal, opciones_validas({"umbral_documental": 0.849}, cfg)) == (0.849, None, "operativo")
    assert opciones_validas({"umbral_documental": 0.2}, cfg).umbral_operativo == 0.5     # acotado a [0,50; 0,99]
    assert opciones_validas({"umbral_documental": 1.5}, cfg).umbral_operativo == 0.99


def test_umbral_operativo_cambia_la_decision_sin_tocar_la_calibracion():
    """005_precio tiene doc_score 0,887: SIN_EVIDENCIA con el calibrado 0,895 y REVISAR con el operativo 0,849."""
    pytest.importorskip("torch")
    from capa4 import Capa4, Config
    c = Capa4(Config(modelos_dir=RAIZ / "modelos"))
    if c.perfil_disponible() is None:
        pytest.skip("sin pesos del modelo")
    jpeg = (RAIZ / "demo" / "boletas" / "005_precio.jpg").read_bytes()
    r = c.analizar(jpeg, doc_id="op", opciones={"umbral_documental": 0.849})["resultado"]
    assert r["decision"] == "REVISAR" and r["calibracion"]["doc_threshold_aplicado"] == 0.849
    assert r["calibracion"]["doc_threshold_fpr5"] == 0.895 and r["calibracion"]["umbral_origen"] == "operativo"


def test_salida_valida_cumple_el_esquema():
    """Con pesos instalados: una boleta real produce exactamente los campos del contrato."""
    pytest.importorskip("torch")
    from capa4 import Capa4, Config
    from capa4.contrato import CAMPOS_SALIDA, salida_contrato
    c = Capa4(Config(modelos_dir=RAIZ / "modelos"))
    if c.perfil_disponible() is None:
        pytest.skip("sin pesos del modelo")
    out = c.analizar((RAIZ / "demo" / "boletas" / "001_total.jpg").read_bytes(), doc_id="CP-1")
    j = salida_contrato(out["resultado"], out["imagenes"]["mascara.png"])
    assert set(j) == set(CAMPOS_SALIDA) | {"mascara_png_b64"}
    assert j["decision"] in ("REVISAR", "SIN_EVIDENCIA") and 0 <= j["doc_score"] <= 1
    assert j["calibration"]["doc_threshold_aplicado"] == j["calibration"]["doc_threshold_fpr5"]
    assert all(set(r) == {"bbox", "area", "score", "ffdn", "ctx"} for r in j["regions"])
