# CAPA: 2 · Ingesta (cola) · orquesta las capas 3 → 4 → 6 → 5
"""Capa 2 · cola de análisis y su consumidor: un hilo, una red residente, sin bloquear la API.

Por cada documento encolado el consumidor recorre las capas en orden:

    Capa 3  preparar la imagen (formato, tamaño) y declarar lo hecho
    Capa 4  analizar: pasos 1-7, veredicto REVISAR / SIN_EVIDENCIA (final_decision HUMANA)
    Capa 6  apoyo al revisor: lectura del comprobante (OCR, cuentas, emisor) e interpretación
    Capa 5  guardar el JSON completo, las figuras y las columnas de búsqueda
    Capa 6  si el OCR no leyó los datos clave, lectura automática con Claude (en otro hilo)

Un error de entrada o de modelo deja el análisis en ERROR («no analizable»).
"""
from __future__ import annotations

import logging
import queue
import threading
import traceback

from sqlalchemy import select

from ..capa3_preproceso import ErrorPreproceso, preparar
from ..capa4_enlace import capa4
from ..capa5_persistencia import almacen, veredictos
from ..capa5_persistencia.db import SessionLocal
from ..capa5_persistencia.models import Analisis
from ..capa6_presentacion import asistente_ia
from ..capa6_presentacion.interpretacion import interpretar
from ..capa6_presentacion.lectura import analizar_comprobante
from ..config import MAX_SUBIDA_MB, UMBRAL_DOCUMENTAL

log = logging.getLogger("forensedoc.cola")

_cola: queue.Queue[int] = queue.Queue()
_hilo: threading.Thread | None = None


def encolar(analisis_id: int) -> None:
    _cola.put(analisis_id)


def pendientes() -> int:
    return _cola.qsize()


def _mensaje_error(exc: Exception) -> str:
    from capa4 import ErrorCapa4
    if isinstance(exc, (ErrorCapa4, ErrorPreproceso, FileNotFoundError)):
        return str(exc)   # mensajes escritos para el usuario
    return f"{type(exc).__name__}: {exc}"


def _procesar(aid: int) -> None:
    db = SessionLocal()
    try:
        a = db.get(Analisis, aid)
        if a is None or a.estado not in ("EN_COLA", "PROCESANDO"):
            return
        a.estado = "PROCESANDO"; db.commit()
        original = almacen.archivo_entrada(a.codigo).read_bytes()
        ref = almacen.archivo_referencia(a.codigo)
        # CAPA 3 · Preprocesamiento: JPEG intacto o convertido, hash de lo enviado y revisión de origen
        jpeg, pre = preparar(original, MAX_SUBIDA_MB * 1024 * 1024)
        if pre["sha256_original"] != a.sha256_original:   # el archivo guardado ya no es el que registró la Capa 2
            raise ErrorPreproceso("El archivo almacenado no coincide con el SHA-256 registrado al recibirlo: "
                                  "no se analiza (posible alteración del almacén).")
        # CAPA 4 · Análisis: pasos 1-7 (exige el SHA-256 enviado)
        c4 = capa4()
        opciones = {"umbral_documental": UMBRAL_DOCUMENTAL} if UMBRAL_DOCUMENTAL is not None else None
        out = c4.analizar(jpeg, doc_id=a.codigo, preproceso=pre, opciones=opciones,
                          mascara=ref.read_bytes() if ref else None, sha256_esperado=pre["sha256_enviado"])
        res = out["resultado"]
        # CAPA 6 · Presentación: apoyo al revisor (no cambia el veredicto del modelo)
        lectura, figuras_lectura = analizar_comprobante(original, res)
        interp = interpretar(res, c4.ficha, lectura)
        # CAPA 5 · Persistencia: JSON completo, figuras y veredicto
        almacen.guardar_resultado(a.codigo, res, {**out["imagenes"], **figuras_lectura})
        veredictos.registrar(a, res, interp, lectura)
        auto = None
        try:  # si el OCR no leyó los datos clave, Claude los lee (en su propio hilo: no frena la cola)
            auto = asistente_ia.preparar_automatico(db, a, lectura)
        except Exception:  # noqa: BLE001
            log.exception("no se pudo preparar la lectura automática con IA (análisis %s)", aid)
        db.commit()
        if auto:
            asistente_ia.lanzar(auto["aid"], auto["usuario"], auto["tipo_reclamo"], automatico=True, base=auto["base"])
    except Exception as exc:
        db.rollback()
        asistente_ia.liberar(aid)   # por si se reservó la lectura automática y el commit falló
        a = db.get(Analisis, aid)
        if a is not None:
            veredictos.registrar_error(a, _mensaje_error(exc))
            db.commit()
        log.error("Análisis %s falló: %s", aid, traceback.format_exc())
    finally:
        db.close()


def _bucle():
    while True:
        aid = _cola.get()
        try:
            _procesar(aid)
        finally:
            _cola.task_done()


def iniciar() -> None:
    """Arranca el consumidor y reencola lo que quedó pendiente si el servidor se reinició."""
    global _hilo
    if _hilo is not None:
        return
    db = SessionLocal()
    try:
        for a in db.scalars(select(Analisis).where(Analisis.estado.in_(("EN_COLA", "PROCESANDO"))).order_by(Analisis.id)):
            a.estado = "EN_COLA"; _cola.put(a.id)
        db.commit()
    finally:
        db.close()
    _hilo = threading.Thread(target=_bucle, name="forensedoc-analisis", daemon=True)
    _hilo.start()
