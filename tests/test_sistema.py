# CAPA: Transversal · pruebas del sistema (capas 2, 3, 5 y 6 con la Capa 4 simulada)
"""Pruebas sin GPU ni pesos: geometría de ventanas, interpretación y API completa (Capas 2, 3, 5 y 6) con una Capa 4 simulada.

    .venv\\Scripts\\python -m pip install pytest httpx
    .venv\\Scripts\\python -m pytest -q tests
"""
from __future__ import annotations

import io
import json
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
_tmp = tempfile.mkdtemp(prefix="forensedoc_test_")
os.environ.update(FORENSEDOC_DATOS=_tmp, FORENSEDOC_DB_URL=f"sqlite:///{Path(_tmp, 't.db').as_posix()}",
                  FORENSEDOC_ADMIN_USUARIO="admin", FORENSEDOC_ADMIN_CLAVE="Admin12345x",
                  FORENSEDOC_SECRETO="secreto-de-pruebas", FORENSEDOC_OCR="0")


# ---------------------------------------------------------------- geometría
def test_ventanas_alineadas_a_rejilla_jpeg():
    torch = pytest.importorskip("torch")
    from capa4.modulo3_detector import ffdn_logits_tiled

    vistas = []

    def modelo(x, d, q):
        vistas.append(x.shape[-2:])
        return torch.zeros(x.shape[0], 2, *x.shape[-2:])

    for H, W in [(1024, 800), (2016, 1504), (320, 2048), (4000, 3008)]:
        H32, W32 = -(-H // 32) * 32, -(-W // 32) * 32
        x = torch.zeros(1, 3, H32, W32); d = torch.zeros(1, H32, W32, dtype=torch.long)
        out, n = ffdn_logits_tiled(modelo, x, d, torch.zeros(1, 8, 8, dtype=torch.long))
        assert out.shape[-2:] == (H32, W32) and n >= 1


def test_dct_real_coincide_con_la_calculada():
    """jpegio/jpeglib deben dar los mismos coeficientes cuantizados que la DCT 8x8 calculada a mano (sin transponer)."""
    pytest.importorskip("cv2")
    from PIL import Image

    from capa4 import paso2_decodificacion as j
    if j.LECTOR_DCT is None:
        pytest.skip("sin jpegio ni jpeglib")
    rng = np.random.default_rng(0)
    arr = (rng.random((96, 136, 3)) * 255).astype(np.uint8)
    arr[20:60, 30:90] = (30, 30, 30)  # bordes nítidos: coeficientes altos asimétricos
    b = io.BytesIO(); Image.fromarray(arr).save(b, "JPEG", quality=90); b = b.getvalue()
    coef, qt, real = j.dct_coefs_from_jpeg_bytes(b)
    assert real
    q2 = j.leer_qtable_luma(b)
    assert (qt == q2).all()
    m = j.dct_bloques(j.decode_jpeg(b, gray=True))
    H, W = min(coef.shape[0], m.shape[0]), min(coef.shape[1], m.shape[1])
    aprox = np.round(m[:H, :W] / np.tile(q2, (H // 8, W // 8)))
    assert (np.abs(coef[:H, :W] - aprox) <= 1).mean() > 0.99


def test_metricas_por_imagen():
    pytest.importorskip("cv2")
    from capa4.evidencia import metricas_con_referencia
    g = np.zeros((40, 40), bool); g[10:20, 10:20] = True
    p = np.zeros_like(g); p[10:20, 10:25] = True
    m = metricas_con_referencia(p, g, [{"bbox": [10, 10, 15, 10]}])
    assert m["TP"] == 100 and m["FP"] == 50 and m["FN"] == 0
    assert abs(m["IoU"] - 100 / 150) < 1e-9 and abs(m["F1"] - 200 / 250) < 1e-9
    assert m["region_principal_acierta"] is True
    vacio = metricas_con_referencia(np.zeros_like(g), np.zeros_like(g), [])
    assert vacio["IoU"] == 1.0 and vacio["F1"] == 1.0


# ---------------------------------------------------------------- motor simulado
def _jpg(color=(240, 236, 228), w=320, h=200) -> bytes:
    from PIL import Image
    b = io.BytesIO(); Image.new("RGB", (w, h), color).save(b, "JPEG", quality=92); return b.getvalue()


def _png_mascara(w=320, h=200) -> bytes:
    from PIL import Image
    im = Image.new("L", (w, h), 0); im.paste(255, (40, 40, 120, 90))
    b = io.BytesIO(); im.save(b, "PNG"); return b.getvalue()


class Capa4Falsa:
    ficha = json.loads((RAIZ / "modelos" / "ficha_capa4.json").read_text(encoding="utf-8"))

    def perfil_disponible(self):
        return "capa4_afinado"

    def estado(self):
        return {"cargado": True, "perfil": "capa4_afinado", "pesos_base_presentes": True, "checkpoint_afinado_presente": True,
                "dispositivo": {"dispositivo": "cpu", "gpu": None, "aviso": "simulado"}, "model_version": "falso",
                "calibracion": {"temperature": 0.9, "pixel_threshold": 0.65, "doc_threshold_fpr5": 0.895},
                "ficha": self.ficha, "error_carga": None, "jpegio": False}

    def cargar(self): ...
    def descargar(self): ...

    def analizar(self, data, *, doc_id=None, preproceso=None, opciones=None, mascara=None, sha256_esperado=None):
        import hashlib
        assert sha256_esperado == hashlib.sha256(data).hexdigest(), "la Capa 3 debe enviar el hash de lo que entrega"
        alto = data.startswith(b"\xff\xd8") and len(data) % 2 == 0
        regiones = [{"bbox": [40, 40, 80, 50], "area": 4000, "score": 0.93, "ffdn": 0.93, "ctx": 0.7, "n": 1,
                     "area_pct": 6.25}]
        metr = None
        if mascara:
            metr = {"TP": 3500, "FP": 500, "FN": 500, "TN": 59500, "pixeles_referencia": 4000, "IoU": 0.7778,
                    "F1": 0.875, "precision": 0.875, "recall": 0.875, "region_principal_acierta": True, "referencia_vacia": False}
        res = {"model_version": "falso", "perfil_modelo": "capa4_afinado", "sha256_original": "a" * 64,
               "sha256_analizado": "b" * 64, "preproceso": {"formato_original": "JPEG", "convertido_a_jpeg95": False,
                                                             "reescalado": None, "sha256_original": "a" * 64,
                                                             "origen": (preproceso or {}).get("origen")},
               "ancho": 320, "alto": 200,
               "calibracion": {"temperature": 0.9, "pixel_threshold": 0.65, "doc_threshold_fpr5": 0.895, "calibrada": True},
               "capture": {"sharpness_lapvar": 420.0, "noise_std": 2.1, "jpeg_quality_est": 92, "bag_residual": 0.1,
                           "captura_degradada": False},
               "doc_score": 0.93 if alto else 0.2, "decision": "REVISAR" if alto else "SIN_EVIDENCIA",
               "n_regions": 1 if alto else 0, "regions": regiones if alto else [],
               "context_module": {"mode": "rescore", "alpha": 0.5, "regiones_de_texto": True},
               "metricas_referencia_imagen": metr, "dct_real_jpeg": False,
               "geometria": {"ventanas": 1, "tile": 512, "overlap": 64, "max_side": 768, "relleno": [24, 0]},
               "dispositivo": "cpu", "pico_gpu_gib": None, "tiempos_ms": {"total": 5}, "tiempo_ms": 5, "final_decision": "HUMANA"}
        imgs = {"original.jpg": _jpg(), "superposicion.jpg": _jpg((250, 220, 210)), "mapa_calor.jpg": _jpg((30, 10, 60))}
        if alto:
            imgs["region_01.jpg"] = _jpg(w=80, h=50)
        if mascara:
            from PIL import Image
            b = io.BytesIO(); Image.new("RGB", (320, 200), (20, 160, 60)).save(b, "PNG"); imgs["comparacion_referencia.png"] = b.getvalue()
        return {"resultado": res, "imagenes": imgs}


def _consulta_prohibida(*a, **k):
    raise AssertionError("una prueba intentó llamar a la API real de Anthropic")


LECTURA_IA = {"ruc": "20523456782", "serie": "B008-26805", "fecha": "21/9/2026", "gravada": "76.27", "igv": "13,73",
              "total": "S/ 90.00", "productos": [{"cantidad": "1", "descripcion": "TORNILLOS X50", "importe": "6.20"},
                                                 {"cantidad": "", "descripcion": "CINTA", "importe": "83.80"},
                                                 {"cantidad": "2", "descripcion": "ilegible", "importe": ""}]}


def _respuesta_ia(**extra):
    return {"resumen": "El total parece pegado: otra tipografía.", "nivel_atencion": "alto", "lectura": LECTURA_IA,
            "zonas": [{"zona": 1, "dato_debajo": "el TOTAL (90.00)"}],
            "datos_verificados": [{"campo": "Total", "lectura_ocr": "", "en_imagen": "90.00", "coincide": False}],
            "observaciones": [{"zona": "Zona 1", "observacion": "Dígitos más gruesos."}],
            "que_revisar": ["Pedir el original."], "limitaciones": "Foto comprimida.", **extra}


@pytest.fixture(scope="module")
def cliente():
    pytest.importorskip("fastapi"); pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    from backend.app import capa4_enlace
    from backend.app.capa6_presentacion import asistente_ia
    capa4_enlace._capa4 = Capa4Falsa()
    # las pruebas nunca llaman a la API real de Anthropic, aunque el equipo tenga credenciales
    asistente_ia.AUTOMATICO = False
    asistente_ia.consultar = _consulta_prohibida
    from backend.app.main import app
    with TestClient(app) as c:
        yield c


def _login(c, u, k):
    r = c.post("/api/auth/login", json={"usuario": u, "clave": k})
    assert r.status_code == 200, r.text
    return {"Authorization": "Bearer " + r.json()["token"]}, r.json()["usuario"]


def _esperar(c, h, aid):
    for _ in range(100):
        d = c.get(f"/api/analisis/{aid}", headers=h).json()
        if d["estado"] in ("COMPLETADO", "ERROR"):
            return d
        time.sleep(0.05)
    raise AssertionError("el análisis no terminó")


def test_flujo_completo(cliente):
    c = cliente
    assert c.post("/api/auth/login", json={"usuario": "admin", "clave": "mala"}).status_code == 401
    h, yo = _login(c, "admin", "Admin12345x")
    # contraseña inicial: debe cambiarse antes de operar
    if yo["debe_cambiar_clave"]:
        assert c.get("/api/panel", headers=h).status_code == 403
        r = c.post("/api/auth/cambiar-clave", headers=h, json={"actual": "Admin12345x", "nueva": "NuevaClave2026"})
        assert r.status_code == 200, r.text
        assert c.get("/api/panel", headers=h).status_code == 401  # token anterior revocado
        h = {"Authorization": "Bearer " + r.json()["token"]}
    assert c.get("/api/panel", headers=h).status_code == 200

    # perfiles y usuarios
    roles = {r["nombre"]: r["id"] for r in c.get("/api/roles", headers=h).json()}
    assert {"Administrador", "Analista forense", "Revisor", "Auditor"} <= set(roles)
    r = c.post("/api/usuarios", headers=h, json={"usuario": "ana", "nombre": "Ana Analista", "rol_id": roles["Analista forense"]})
    assert r.status_code == 201, r.text
    clave_ana = r.json()["clave_temporal"]
    r = c.post("/api/usuarios", headers=h, json={"usuario": "rev", "nombre": "Rita Revisora", "rol_id": roles["Revisor"]})
    clave_rev = r.json()["clave_temporal"]

    ha, _ = _login(c, "ana", clave_ana)
    ha = {"Authorization": "Bearer " + c.post("/api/auth/cambiar-clave", headers=ha, json={"actual": clave_ana, "nueva": "AnaClave2026"}).json()["token"]}
    hr, _ = _login(c, "rev", clave_rev)
    hr = {"Authorization": "Bearer " + c.post("/api/auth/cambiar-clave", headers=hr, json={"actual": clave_rev, "nueva": "RevClave2026"}).json()["token"]}

    # el analista no administra usuarios
    assert c.get("/api/usuarios", headers=ha).status_code == 403

    # análisis con indicios + máscara
    img = _jpg()
    if len(img) % 2:
        img += b"\x00"
    r = c.post("/api/analisis", headers=ha, files={"imagen": ("boleta.jpg", img, "image/jpeg"),
                                                   "mascara": ("m.png", _png_mascara(), "image/png")},
               data={"tipo_documento": "Boleta de venta", "referencia_caso": "CASO-1"})
    assert r.status_code == 201, r.text
    aid = r.json()["id"]
    d = _esperar(c, ha, aid)
    assert d["estado"] == "COMPLETADO", d
    assert d["categoria"] == "INDICIOS_FRAUDE"
    assert d["interpretacion"]["certeza"]["fuente"] == "IMAGEN"
    assert d["interpretacion"]["certeza"]["certeza_pct"] == 87.5
    assert d["interpretacion"]["requiere_validacion_humana"] is True
    assert d["puede_validar"] is False  # no puede validar su propio análisis (ni tiene permiso)

    assert c.get(f"/api/analisis/{aid}/imagen/superposicion.jpg", headers=ha).status_code == 200
    assert c.get(f"/api/analisis/{aid}/imagen/..%2F..%2Fx.jpg", headers=ha).status_code == 404

    # reportes
    rh = c.get(f"/api/analisis/{aid}/reporte.html", headers=ha)
    assert rh.status_code == 200 and "Indicios de fraude documental" in rh.text and "Pendiente de validación humana" in rh.text
    assert "Revisión de origen (metadatos)" in rh.text and "Entrega a la Capa 4" not in rh.text   # el simulado no declara sha256_enviado
    assert c.get(f"/api/analisis/{aid}", headers=ha).json()["revision_origen"]["formato"] == "JPEG"
    rp = c.get(f"/api/analisis/{aid}/reporte.pdf", headers=ha)
    assert rp.status_code == 200 and rp.content[:5] == b"%PDF-"

    # validación humana por otra persona
    assert c.post(f"/api/analisis/{aid}/validacion", headers=hr, json={"dictamen": "FRAUDE_CONFIRMADO", "comentario": "corto"}).status_code == 400
    r = c.post(f"/api/analisis/{aid}/validacion", headers=hr, json={"dictamen": "FRAUDE_CONFIRMADO", "comentario": "Total alterado; el emisor confirmó otro monto."})
    assert r.status_code == 200, r.text
    assert c.post(f"/api/analisis/{aid}/validacion", headers=hr, json={"dictamen": "SIN_ALTERACION"}).status_code == 409
    assert "Fraude confirmado" in c.get(f"/api/analisis/{aid}/reporte.html", headers=hr).text

    # historial y filtros
    lst = c.get("/api/analisis?validacion=VALIDADO", headers=hr).json()
    assert lst["total"] == 1 and lst["items"][0]["codigo"].startswith("FD-")
    assert c.get("/api/analisis?q=CASO-1", headers=h).json()["total"] == 1

    # auditoría
    acciones = {x["accion"] for x in c.get("/api/auditoria?por_pagina=100", headers=h).json()["items"]}
    assert {"LOGIN", "LOGIN_FALLIDO", "USUARIO_CREADO", "ANALISIS_SOLICITADO", "ANALISIS_VALIDADO", "REPORTE_DESCARGADO"} <= acciones


def test_lectura_campos_y_cuentas():
    """Campos de una boleta leída por OCR, sus cuentas y la región sobre el total (sin OCR real)."""
    from backend.app.capa6_presentacion import lectura as L
    lin = lambda t, x, y, w=120: {"texto": t, "caja": [x, y, w, 20], "conf": 0.99}  # noqa: E731
    lineas = [lin("RUC 20545678904", 100, 40), lin("B003-00013336", 120, 80), lin("FECHA: 15/10/2026", 40, 120),
              lin("CANT DESCRIPCION", 40, 180), lin("IMPORTE", 500, 180),
              lin("1", 40, 220, 10), lin("CUADERNO A4", 70, 220), lin("12.50", 520, 220, 60),
              lin("2", 40, 260, 10), lin("LAPICERO AZUL", 70, 260), lin("7.80", 520, 260, 60),
              lin("OP. GRAVADA", 40, 320), lin("17.20", 520, 320, 60), lin("IGV 18%", 40, 350), lin("3.10", 520, 350, 60),
              lin("TOTAL S/", 40, 390), lin("45.30", 520, 390, 60)]
    c = L.campos(lineas)
    assert c["ruc"]["valor"] == "20545678904" and c["serie"]["valor"] == "B003-00013336" and c["fecha"]["valor"] == "15/10/2026"
    assert c["total"]["valor"] == 45.30 and len(c["items"]) == 2
    reglas = {x["regla"]: x["ok"] for x in L.cuentas(c)}
    assert reglas["suma_items"] is False          # 12.50 + 7.80 = 20.30, el total dice 45.30
    assert reglas["gravada_mas_igv"] is False
    assert L.campos_en([515, 385, 70, 30], c)[0].startswith("el TOTAL")
    assert L.alertas({"cuentas": L.cuentas(c)})


def test_reclamos_flujo_completo(cliente):
    c = cliente
    h, _ = _login(c, "admin", "NuevaClave2026")
    roles = {r["nombre"]: r["id"] for r in c.get("/api/roles", headers=h).json()}
    assert "Atención al cliente" in roles
    # la cuenta técnica del portal no aparece ni inicia sesión
    assert all(u["usuario"] != "portal.clientes" for u in c.get("/api/usuarios", headers=h).json())
    k = c.post("/api/usuarios", headers=h, json={"usuario": "caja", "nombre": "Carla Caja", "rol_id": roles["Atención al cliente"]}).json()["clave_temporal"]
    hc, _ = _login(c, "caja", k)
    hc = {"Authorization": "Bearer " + c.post("/api/auth/cambiar-clave", headers=hc, json={"actual": k, "nueva": "CajaClave2026"}).json()["token"]}
    hr, yo_r = _login(c, "rev", "RevClave2026")
    assert "reclamos.atender" in yo_r["permisos"]  # el perfil Revisor ya existente recibió el permiso nuevo

    # 1. el cliente presenta su reclamo en el portal (sin sesión)
    assert c.get("/api/portal/info").json()["activo"] is True
    img = _jpg()
    if len(img) % 2:
        img += b"\x00"   # el motor simulado marca «REVISAR» cuando el tamaño es par
    datos = {"cliente_nombre": "María Quispe", "cliente_correo": "maria.quispe@example.com", "tipo_reclamo": "DEVOLUCION",
             "monto_reclamado": "95.50", "motivo": "Devolví todo y quiero el reembolso de los S/ 95.50 de la boleta."}
    assert c.post("/api/portal/reclamos", files={"comprobante": ("boleta.jpg", img)}, data=datos).status_code == 400  # sin aceptar
    r = c.post("/api/portal/reclamos", files={"comprobante": ("boleta.jpg", img)}, data={**datos, "acepta": "1"})
    assert r.status_code == 201, r.text
    codigo = r.json()["codigo"]
    assert codigo.startswith("TK-")

    # 2. aparece en la bandeja; el análisis corre solo
    lst = c.get("/api/reclamos?estado=ABIERTO", headers=hr).json()
    rec = next(x for x in lst["items"] if x["codigo"] == codigo)
    for _ in range(100):
        d = c.get(f"/api/reclamos/{rec['id']}", headers=hr).json()
        if d["analisis"]["estado"] == "COMPLETADO":
            break
        time.sleep(0.05)
    assert d["analisis"]["categoria"] == "INDICIOS_FRAUDE" and d["prioridad"] == "alta"
    assert d["puede_atender"] is True and "PROCEDE" in d["plantillas"]
    assert c.get(f"/api/reclamos/{rec['id']}/imagen/superposicion.jpg", headers=hr).status_code == 200
    # ayuda al revisor: resumen en palabras, zonas, auditoría paso a paso
    assert d["revision"]["tono"] == "rojo" and codigo in d["revision"]["texto"] and "zona" in d["revision"]["texto"]
    assert d["zonas"][0]["n"] == 1 and d["auditoria"][-1]["titulo"] == "Dictamen humano"
    assert d["auditoria"][-1]["estado"] == "pendiente"
    # segunda lectura con IA: sin credenciales no se envía nada
    from backend.app.capa6_presentacion import asistente_ia
    if not asistente_ia.estado()["disponible"]:
        assert c.post(f"/api/reclamos/{rec['id']}/asistente", headers=hr).status_code == 503
    assert c.post(f"/api/reclamos/{rec['id']}/asistente", headers=hc).status_code == 403   # atención al cliente no la pide
    # con la API simulada: queda guardada, en la bitácora y en el informe
    falso = _respuesta_ia()
    estado0, consultar0 = asistente_ia.estado, asistente_ia.consultar
    asistente_ia.estado = lambda: {"disponible": True, "modelo": "claude-opus-5-5", "motivo": None}
    asistente_ia.consultar = lambda *a, **k: {"resultado": falso, "modelo_respondio": "claude-opus-5-5", "tokens": {}}
    try:
        assert c.post(f"/api/reclamos/{rec['id']}/asistente", headers=hr).status_code == 200
        for _ in range(100):
            d = c.get(f"/api/reclamos/{rec['id']}", headers=hr).json()
            if d["asistente"]["estado"] != "PENDIENTE":
                break
            time.sleep(0.05)
    finally:
        asistente_ia.estado, asistente_ia.consultar = estado0, consultar0
    assert d["asistente"]["estado"] == "LISTO" and d["asistente"]["resultado"]["nivel_atencion"] == "alto"
    assert "ASISTENTE_IA_SOLICITADO" in {x["accion"] for x in d["historial"]}
    # el análisis de un reclamo no se puede borrar
    assert c.delete(f"/api/analisis/{d['analisis']['id']}", headers=h).status_code == 409

    # 3. atención al cliente no atiende; el revisor sí, con dictamen obligatorio
    assert c.post(f"/api/reclamos/{rec['id']}/atender", headers=hc, json={"resolucion": "PROCEDE", "respuesta": "x" * 30}).status_code == 403
    sin_dictamen = c.post(f"/api/reclamos/{rec['id']}/atender", headers=hr, json={"resolucion": "NO_PROCEDE", "respuesta": d["plantillas"]["NO_PROCEDE"]})
    assert sin_dictamen.status_code == 400
    r = c.post(f"/api/reclamos/{rec['id']}/atender", headers=hr, json={
        "dictamen": "FRAUDE_CONFIRMADO", "comentario": "El total fue reescrito; no coincide con el emisor.",
        "resolucion": "NO_PROCEDE", "respuesta": d["plantillas"]["NO_PROCEDE"]})
    assert r.status_code == 200, r.text
    assert c.post(f"/api/reclamos/{rec['id']}/atender", headers=hr, json={"resolucion": "PROCEDE", "respuesta": "x" * 30}).status_code == 409
    d = c.get(f"/api/reclamos/{rec['id']}", headers=hc).json()
    assert d["estado"] == "RESPONDIDO" and d["correos"][0]["modo"] == "SIMULADO" and d["validacion"]["dictamen"] == "FRAUDE_CONFIRMADO"
    assert {"RECLAMO_RECIBIDO", "ANALISIS_VALIDADO", "RECLAMO_ATENDIDO"} <= {x["accion"] for x in d["historial"]}

    # 4. el cliente consulta el estado con su código y su correo
    assert c.post("/api/portal/consulta", json={"codigo": codigo, "correo": "otra@example.com"}).status_code == 404
    q = c.post("/api/portal/consulta", json={"codigo": codigo.lower(), "correo": "MARIA.QUISPE@example.com"}).json()
    assert q["estado"] == "Respondido" and q["resolucion"] == "No procede"

    # 5. informe del reclamo
    rh = c.get(f"/api/reclamos/{rec['id']}/reporte.html", headers=hc)
    assert rh.status_code == 200 and "Informe de atención del reclamo" in rh.text and "No procede" in rh.text and "correo simulado" in rh.text
    assert "Resumen para el revisor" in rh.text and "Segunda lectura con IA" in rh.text and "Auditoría técnica" in rh.text
    assert "El total parece pegado" in rh.text
    rp = c.get(f"/api/reclamos/{rec['id']}/reporte.pdf", headers=hc)
    assert rp.status_code == 200 and rp.content[:5] == b"%PDF-"

    # 6. reclamo registrado en tienda: quien lo registró no puede dictaminar su propio comprobante
    r = c.post("/api/reclamos", headers=hc, files={"comprobante": ("ticket.jpg", _jpg((250, 250, 250)))},
               data={**datos, "canal": "tienda", "cliente_correo": "jose@example.com"})
    assert r.status_code == 201, r.text
    assert c.post("/api/reclamos", headers=hr, files={"comprobante": ("t.jpg", img)}, data=datos).status_code == 403
    res = c.get("/api/reclamos-resumen", headers=hc).json()
    assert res["abiertos"] >= 1
    # el reclamo ya respondido ofrece el siguiente ticket pendiente de la cola
    assert c.get(f"/api/reclamos/{rec['id']}", headers=hr).json()["siguiente_id"] == r.json()["id"]


def test_lectura_de_claude_completa_lo_que_no_leyo_el_ocr():
    """La lectura de Claude llena solo los huecos del OCR, marcada «ia», y con ella se rehacen las cuentas."""
    from backend.app.capa6_presentacion import asistente_ia as A
    from backend.app.capa6_presentacion import revision as R
    c = A.campos_de_ia(LECTURA_IA)
    assert c["serie"]["valor"] == "B008-00026805" and c["fecha"]["valor"] == "21/09/2026"
    assert c["igv"]["valor"] == 13.73 and c["total"]["valor"] == 90.0
    assert [it["importe"] for it in c["items"]] == [6.2, 83.8] and "cantidad" not in c["items"][1]
    assert A.campos_de_ia({k: "" for k in LECTURA_IA}) == {}
    # qué cuenta como «el OCR falló»
    assert A.faltan_en_ocr({"error": "sin OCR"}) and A.faltan_en_ocr({"campos": {}})
    completo = {"campos": {"ruc": {}, "serie": {}, "fecha": {}, "total": {}, "items": [{}]}}
    assert A.faltan_en_ocr(completo) == [] and A.faltan_en_ocr(None) == []
    # el OCR leyó el total (261.33) pero nada más: Claude no lo pisa, completa el resto
    ocr = {"campos": {"total": {"valor": 261.33, "caja": [0, 0, 1, 1]}}, "cuentas": [], "regiones": [{"n": 1, "datos": []}]}
    v = R.lectura_con_ia(ocr, {"estado": "LISTO", "resultado": _respuesta_ia()})
    assert v["campos"]["total"]["valor"] == 261.33 and not v["campos"]["total"].get("ia")
    assert v["campos"]["ruc"]["ia"] and "total" not in v["ia_sugerido"] and "items" in v["ia_sugerido"]
    assert v["cuentas"] and all(x["ia"] for x in v["cuentas"]) and not v["cuentas"][0]["ok"]   # 90.00 ≠ 261.33
    assert v["regiones"][0]["dato_ia"] == "el TOTAL (90.00)"
    s = R.resumen_revisor({"calibracion": {"doc_threshold_fpr5": 0.9}, "ancho": 10, "alto": 10, "decision": "REVISAR",
                           "doc_score": 0.98, "regions": [{"n": 1, "bbox": [1, 1, 2, 2], "score": 0.5, "ffdn": 0.98}]}, v)
    assert "Según Claude (IA), debajo hay el TOTAL (90.00)" in s["texto"]
    assert any("los leyó Claude" in x for x in s["avisos"]) and "con los datos que leyó Claude" in s["pruebas"][0]["texto"]
    # sin lectura de Claude (pendiente o versión anterior) no cambia nada
    assert R.lectura_con_ia(ocr, {"estado": "PENDIENTE"}) is ocr
    assert R.lectura_con_ia(ocr, {"estado": "LISTO", "resultado": {"resumen": "x"}}) is ocr


def test_lectura_automatica_si_el_ocr_falla(cliente):
    """Una boleta que el OCR no puede leer dispara sola la lectura con Claude (simulada aquí) y queda en la bitácora."""
    from backend.app.capa6_presentacion import asistente_ia
    c = cliente
    h, _ = _login(c, "admin", "NuevaClave2026")
    ha, _ = _login(c, "ana", "AnaClave2026")
    estado0, consultar0 = asistente_ia.estado, asistente_ia.consultar
    asistente_ia.AUTOMATICO = True
    asistente_ia.estado = lambda: {"disponible": True, "modelo": "claude-opus-5-5", "motivo": None}
    asistente_ia.consultar = lambda *a, **k: {"resultado": _respuesta_ia(), "modelo_respondio": "claude-opus-5-5", "tokens": {}}
    try:
        img = _jpg((252, 252, 252))
        if len(img) % 2 == 0:
            img += b"\x00"   # que el motor simulado no marque regiones
        r = c.post("/api/analisis", headers=ha, files={"imagen": ("blanca.jpg", img, "image/jpeg")},
                   data={"tipo_documento": "Boleta de venta"})
        assert r.status_code in (200, 201), r.text
        aid = r.json()["id"]
        for _ in range(200):
            d = c.get(f"/api/analisis/{aid}", headers=ha).json()
            if d["estado"] == "COMPLETADO" and (d.get("asistente") or {}).get("estado") not in (None, "PENDIENTE"):
                break
            time.sleep(0.05)
    finally:
        asistente_ia.AUTOMATICO = False
        asistente_ia.estado, asistente_ia.consultar = estado0, consultar0
    x = d["asistente"]
    assert x["estado"] == "LISTO" and x["automatico"] is True
    lv = d["lectura_vista"]
    assert lv["campos"]["ruc"]["valor"] == "20523456782" and lv["campos"]["ruc"]["ia"]
    assert {"ruc", "serie", "total", "items"} <= set(lv["ia_sugerido"])
    assert all(k["ia"] for k in lv["cuentas"]) and lv["emisor"]["ia"]
    assert any(p["titulo"] == "Segunda lectura con IA" and "Automática" in p["detalle"][0] for p in d["auditoria"])
    bit = c.get("/api/auditoria?accion=ASISTENTE_IA_AUTOMATICO", headers=h).json()
    filas = bit["items"] if isinstance(bit, dict) else bit
    assert any(f["accion"] == "ASISTENTE_IA_AUTOMATICO" and d["codigo"] in f["detalle"] for f in filas)


def test_resumen_para_el_revisor():
    """El resumen dice qué dato mirar, marca las zonas débiles y el papel en blanco, y avisa de WhatsApp."""
    from backend.app.capa6_presentacion import revision as R
    base = {"calibracion": {"doc_threshold_fpr5": 0.895}, "ancho": 600, "alto": 900, "capture": {"jpeg_quality_est": 72},
            "decision": "REVISAR", "doc_score": 0.96,
            "regions": [{"n": 1, "bbox": [500, 800, 60, 20], "score": 0.8, "ffdn": 0.96},
                        {"n": 2, "bbox": [100, 400, 40, 20], "score": 0.6, "ffdn": 0.7}]}
    lec = {"lineas": [{"caja": [495, 798, 70, 24]}], "cuentas": [{"ok": False, "texto": "No suman."}],
           "regiones": [{"n": 1, "datos": ["el TOTAL (261.33)"]}, {"n": 2, "datos": []}]}
    s = R.resumen_revisor(base, lec, canal="whatsapp")
    assert s["tono"] == "rojo" and "el TOTAL (261.33)" in s["texto"] and "La zona 2 es débil" in s["texto"]
    assert any("WhatsApp" in a for a in s["avisos"]) and s["pruebas"][0]["ok"] is False
    assert "papel en blanco" in s["puntos"][1]
    # sin zonas y con cuentas que cuadran: no hay evidencia, pero no se afirma que sea auténtica
    s = R.resumen_revisor({**base, "decision": "SIN_EVIDENCIA", "doc_score": 0, "regions": []},
                          {"cuentas": [{"ok": True, "texto": "ok"}]})
    assert s["tono"] == "neutro" and "no prueba que sea auténtico" in s["texto"]


def test_bloqueo_por_intentos(cliente):
    for _ in range(5):
        cliente.post("/api/auth/login", json={"usuario": "rev", "clave": "incorrecta"})
    assert cliente.post("/api/auth/login", json={"usuario": "rev", "clave": "RevClave2026"}).status_code == 423


# ---------------------------------------------------------------- Capa 3 (ajustes del 11-dic)
def _jpeg_bytes(w, h, q=95, exif=None) -> bytes:
    from PIL import Image
    rng = np.random.default_rng(1)
    im = Image.fromarray(rng.integers(0, 255, (h, w, 3), dtype=np.uint8))
    b = io.BytesIO(); im.save(b, "JPEG", quality=q, **({"exif": exif} if exif else {})); return b.getvalue()


def test_capa3_entrega_el_jpeg_byte_a_byte():
    import hashlib

    from backend.app.capa3_preproceso import preparar
    for q in (95, 85, 75):
        data = _jpeg_bytes(700, 900, q)
        jpeg, pre = preparar(data, 25 * 1024 * 1024)
        assert jpeg is data or jpeg == data
        assert pre["jpeg_intacto"] and pre["sha256_enviado"] == pre["sha256_original"] == hashlib.sha256(data).hexdigest()


def test_capa3_reduce_mas_de_4000_px_y_recalcula_el_hash():
    import hashlib

    from backend.app.capa3_preproceso import preparar
    data = _jpeg_bytes(5000, 300)
    jpeg, pre = preparar(data, 25 * 1024 * 1024)
    assert pre["reescalado"] and pre["convertido_a_jpeg95"] and not pre["jpeg_intacto"]
    assert pre["sha256_enviado"] == hashlib.sha256(jpeg).hexdigest() != pre["sha256_original"]


def test_revision_de_origen_por_metadatos():
    from PIL import Image

    from backend.app.capa3_preproceso.origen import revisar_origen
    ex = Image.Exif(); ex[271] = "Canon"; ex[272] = "EOS"; ex[305] = "Adobe Photoshop 25.0"
    o = revisar_origen(_jpeg_bytes(700, 900, 95, exif=ex.tobytes()))
    codigos = {i["codigo"] for i in o["indicios"]}
    assert o["estado"] == "aviso" and "EDITOR_DECLARADO" in codigos and not o["canal_mensajeria"]
    o = revisar_origen(_jpeg_bytes(500, 400, 75))     # patrón de WhatsApp: calidad 75 y lado < 600
    assert o["canal_mensajeria"] and {"REGRABADO_O_MENSAJERIA", "SIN_DATOS_DE_CAMARA"} <= {i["codigo"] for i in o["indicios"]}
    o = revisar_origen(_jpeg_bytes(700, 900, 95))
    assert o["estado"] == "ok" and not o["canal_mensajeria"]


def test_mensajeria_nunca_se_muestra_como_sin_evidencia():
    from backend.app.capa6_presentacion.interpretacion import interpretar
    res = {"decision": "SIN_EVIDENCIA", "doc_score": 0.1, "n_regions": 0, "regions": [],
           "calibracion": {"doc_threshold_fpr5": 0.895, "pixel_threshold": 0.65},
           "capture": {"jpeg_quality_est": 75, "sharpness_lapvar": 900, "height": 767, "width": 500,
                       "canal_mensajeria": True, "captura_degradada": True}, "preproceso": {}, "context_module": {}}
    i = interpretar(res, {})
    assert i["categoria"] == "CONSIDERACIONES" and i["termino"].startswith("Sin hallazgos concluyentes")
    assert "regrabado" in i["motivos_consideracion"]
    assert any("archivo original" in r for r in i["recomendaciones"])
