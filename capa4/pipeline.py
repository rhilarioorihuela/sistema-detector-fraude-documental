# CAPA: 4 · Análisis (proceso de siete pasos)
"""Capa 4 · núcleo de análisis: un proceso de siete pasos fijos, sin entrenamiento en línea.

    1 entrada -> 2 decodificación -> 3 módulo 1 (captura) -> 4 módulo 3 (detector FFDN) ->
    5 regiones -> 6 módulo 2 (contexto, rescore) -> 7 módulo 4 (veredicto calibrado)

Todo documento recorre los siete pasos en el mismo orden; la única rama es la de error
(ERROR_ENTRADA / ERROR_MODELO). La red se carga una vez y queda residente; `analizar` es seguro
entre hilos (una petición a la vez sobre la GPU). Cada petición deja una línea de registro con
doc_id, sha256, model_version, decision, doc_score y tiempo_ms.

Extras del producto ForenseDOC (no cambian el veredicto): figuras de evidencia, métricas con
máscara de referencia y tiempos por paso.
"""
from __future__ import annotations

import logging
import threading
import time
from pathlib import Path

import torch

from . import evidencia, inspeccion, modulo1_captura, modulo2_contexto, modulo3_detector, modulo4_veredicto, paso2_decodificacion
from .config import (
    PERFIL_AFINADO,
    PERFIL_BASE,
    Config,
    leer_calibracion,
    leer_ficha,
    model_version,
    opciones_validas,
    umbral_aplicado,
)
from .errores import ErrorCapa4, ErrorModelo
from .paso1_entrada import validar_entrada
from .paso5_regiones import region_verdict

log = logging.getLogger("forensedoc.capa4")


class Capa4:
    """Una red residente por proceso."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self._lock = threading.Lock()
        self._model = None
        self.device = torch.device("cpu")
        self.dispositivo_info: dict = {}
        self.procedencia: dict = {}
        self.perfil: str | None = None
        self.calibracion: dict = {}
        self.ficha: dict = {}
        self.error_carga: str | None = None

    # ---------- estado ----------
    @property
    def ruta_base(self) -> Path:
        return self.cfg.modelos_dir / self.cfg.pesos_base

    @property
    def ruta_afinado(self) -> Path:
        return self.cfg.modelos_dir / self.cfg.checkpoint_afinado

    def perfil_disponible(self) -> str | None:
        if not self.ruta_base.is_file():
            return None
        return PERFIL_AFINADO if self.ruta_afinado.is_file() else PERFIL_BASE

    def model_version(self) -> str:
        perfil = self.perfil or self.perfil_disponible()
        return model_version(self.calibracion or leer_calibracion(self.cfg.modelos_dir, perfil), perfil, self.cfg)

    def version(self) -> dict:
        """Lo que sirve GET /version: qué red y qué calibración están cargadas (o se cargarán)."""
        perfil = self.perfil or self.perfil_disponible()
        if perfil is None:
            return {"model_version": None, "perfil": None, "calibracion": {}}
        return {"model_version": self.model_version(), "perfil": perfil,
                "calibracion": self.calibracion or leer_calibracion(self.cfg.modelos_dir, perfil)}

    def estado(self) -> dict:
        perfil = self.perfil or self.perfil_disponible()
        return {
            "cargado": self._model is not None, "perfil": perfil,
            "pesos_base_presentes": self.ruta_base.is_file(),
            "checkpoint_afinado_presente": self.ruta_afinado.is_file(),
            "dispositivo": self.dispositivo_info or modulo3_detector.info_dispositivo(self.cfg.dispositivo),
            "model_version": self.model_version() if perfil else None,
            "calibracion": self.calibracion or (leer_calibracion(self.cfg.modelos_dir, perfil) if perfil else {}),
            "ficha": self.ficha or (leer_ficha(self.cfg.modelos_dir, perfil) if perfil else {}),
            "error_carga": self.error_carga, "jpegio": paso2_decodificacion.LECTOR_DCT is not None,
            "lector_dct": paso2_decodificacion.LECTOR_DCT,
        }

    # ---------- carga ----------
    def cargar(self):
        with self._lock:
            if self._model is not None:
                return
            perfil = self.perfil_disponible()
            if perfil is None:
                raise ErrorModelo("No hay pesos del modelo. Un administrador debe descargarlos en Sistema.")
            self.dispositivo_info = modulo3_detector.info_dispositivo(self.cfg.dispositivo)
            self.device = torch.device(self.dispositivo_info["dispositivo"])
            cal = leer_calibracion(self.cfg.modelos_dir, perfil)
            if perfil == PERFIL_AFINADO and cal.get("checkpoint_sha256"):
                if modulo3_detector.sha256_archivo(self.ruta_afinado) != cal["checkpoint_sha256"]:
                    raise ErrorModelo("El checkpoint afinado no coincide con calibracion_capa4.json: "
                                      "calibración y pesos deben desplegarse juntos.")
            try:
                self._model, self.procedencia = modulo3_detector.construir_modelo(
                    self.ruta_base, self.ruta_afinado if perfil == PERFIL_AFINADO else None, self.device)
            except Exception as exc:
                self.error_carga = f"{type(exc).__name__}: {exc}"
                raise
            self.perfil, self.calibracion, self.ficha = perfil, cal, leer_ficha(self.cfg.modelos_dir, perfil)
            self.error_carga = None
            log.info("Modelo %s cargado en %s", perfil, self.device)

    def descargar(self):
        with self._lock:
            self._model = None
            self.perfil = None
            self.calibracion = {}
            if torch.cuda.is_available():
                torch.cuda.empty_cache()

    # ---------- proceso completo ----------
    def analizar(self, jpeg: bytes, *, doc_id: str | None = None, preproceso: dict | None = None,
                 opciones: dict | None = None, mascara: bytes | None = None,
                 sha256_esperado: str | None = None) -> dict:
        """Pasos 1-7. Devuelve {"resultado": JSON del veredicto, "imagenes": figuras} o lanza ErrorCapa4."""
        t0 = time.perf_counter()
        try:
            out = self._analizar(jpeg, doc_id, preproceso, opciones, mascara, sha256_esperado)
        except ErrorCapa4 as exc:
            log.warning("capa4 doc_id=%s decision=ERROR codigo=%s tiempo_ms=%d mensaje=%s", doc_id, exc.codigo,
                        round((time.perf_counter() - t0) * 1000), exc)
            raise
        r = out["resultado"]
        log.info("capa4 doc_id=%s sha256=%s model_version=%s decision=%s doc_score=%.4f tiempo_ms=%d",
                 doc_id, r["sha256_analizado"][:16], r["model_version"], r["decision"], r["doc_score"], r["tiempo_ms"])
        return out

    def _analizar(self, jpeg, doc_id, preproceso, opciones, mascara, sha256_esperado) -> dict:
        t0 = time.perf_counter()
        cfg = self.cfg
        # 1 · entrada (antes de tocar la red: una entrada inválida no ocupa la GPU)
        ent = validar_entrada(jpeg, cfg, sha256_esperado)
        self.cargar()
        cal = self.calibracion
        op = opciones_validas(opciones, cfg)
        T, thr_pix = float(cal["temperature"]), float(cal["pixel_threshold"])
        thr_doc, fpr, origen_umbral = umbral_aplicado(cal, op)
        tiempos = {}

        with self._lock:
            pre = dict(preproceso) if preproceso else {
                "formato_original": "JPEG", "ancho_original": ent["ancho"], "alto_original": ent["alto"],
                "bytes_original": len(jpeg), "sha256_original": ent["sha256"],
                "convertido_a_jpeg95": False, "reescalado": None}
            # 2 · decodificación
            dec = paso2_decodificacion.decodificar(jpeg)
            H, W = dec.alto, dec.ancho
            gt = evidencia.leer_mascara(mascara, (H, W), pre.get("reescalado")) if mascara else None
            tiempos["entrada_y_decodificacion"] = time.perf_counter() - t0; t = time.perf_counter()
            # 3 · módulo 1
            cap = modulo1_captura.caracterizar(dec.rgb, dec.qt, cal.get("modulo1"))
            tiempos["modulo1_captura"] = time.perf_counter() - t; t = time.perf_counter()
            # 4 · módulo 3
            red = modulo3_detector.inferir(self._model, self.device, dec.rgb_pad, dec.dq, dec.qt, T,
                                           tile=cfg.tile, overlap=cfg.overlap, max_side=cfg.max_side)
            prob = red["prob"][:H, :W]
            dq = dec.dq[:H, :W]
            tiempos["modulo3_ffdn"] = time.perf_counter() - t; t = time.perf_counter()

        # 5 · regiones
        pred, regiones_red, _ = region_verdict(prob, thr_pix, min_area=cfg.min_area)
        # 6 · módulo 2
        final, regiones, ctx = modulo2_contexto.aplicar_contexto(dec.rgb, dq, prob, pred, regiones_red, op,
                                                                 min_area=cfg.min_area, k_context=cfg.k_context)
        tiempos["regiones_y_contexto"] = time.perf_counter() - t; t = time.perf_counter()
        # 7 · módulo 4
        doc_score, decision, regiones = modulo4_veredicto.veredicto(regiones, thr_doc, max_regiones=cfg.max_regiones,
                                                                    alto=H, ancho=W)
        metricas = evidencia.metricas_con_referencia(final, gt, regiones) if gt is not None else None
        imagenes = evidencia.figuras(dec.img_bgr, prob, final, regiones, gt)
        tiempos["figuras"] = time.perf_counter() - t; t = time.perf_counter()
        # extra para el informe de auditoría: niveles internos con lo ya calculado (no cambia el veredicto)
        try:
            insp, figs_n = inspeccion.inspeccionar(jpeg, dec, cap, prob, pred, final, regiones, gt, thr_pix=thr_pix,
                                                   op=op, cfg=cfg, tile_usado=red["tile"])
            imagenes.update(figs_n)
            insp["ms"] = round((time.perf_counter() - t) * 1000)
        except Exception as exc:  # la inspección es una ayuda: un fallo aquí no tumba el análisis
            log.warning("inspección no disponible para doc_id=%s: %s: %s", doc_id, type(exc).__name__, exc)
            insp = {"error": f"{type(exc).__name__}: {exc}"}
        tiempos = {k: round(v * 1000) for k, v in tiempos.items()}
        return {
            "resultado": {
                "doc_id": doc_id,
                "model_version": self.model_version(), "perfil_modelo": self.perfil,
                "sha256_original": pre.get("sha256_original", ent["sha256"]), "sha256_analizado": ent["sha256"],
                "preproceso": pre, "ancho": W, "alto": H,
                "calibracion": {"temperature": T, "pixel_threshold": thr_pix, "doc_threshold_fpr5": float(cal["doc_threshold_fpr5"]),
                                "doc_threshold_aplicado": thr_doc, "umbral_origen": origen_umbral, "fpr_objetivo": fpr,
                                "calibrada": bool(cal.get("calibrada", True)),
                                "etiqueta": cal.get("etiqueta"), "fecha": cal.get("fecha")},
                "capture": cap, "doc_score": doc_score, "decision": decision,
                "n_regions": len(regiones), "regions": regiones,
                "area_marcada_pct": 100.0 * float(final.mean()),
                "prob_max": float(prob.max()), "prob_media": float(prob.mean()),
                "context_module": ctx,
                "metricas_referencia_imagen": metricas,
                "dct_real_jpeg": dec.dct_real,
                "geometria": {"ventanas": red["ventanas"], "tile": red["tile"], "overlap": cfg.overlap,
                              "max_side": cfg.max_side, "relleno": dec.relleno},
                "dispositivo": str(self.device),
                "pico_gpu_gib": round(red["pico_gpu_gib"], 2) if red["pico_gpu_gib"] else None,
                "tiempos_ms": tiempos, "tiempo_ms": sum(tiempos.values()),
                "final_decision": modulo4_veredicto.FINAL_DECISION,
                "inspeccion": insp,
            },
            "imagenes": imagenes,
        }
