# CAPA: 4 · Análisis (enlace de la aplicación con el paquete capa4)
"""Enlace de la aplicación con la Capa 4: una instancia por proceso (la red queda residente en la GPU)
y la descarga de los pesos públicos en segundo plano.

ForenseDOC llama a Capa4.analizar dentro de su propio proceso, desde el consumidor de la cola
(capa2_ingesta.cola). El servicio HTTP independiente de la Capa 4 (capa4/api.py) es para integrarla
con otros sistemas.
"""
from __future__ import annotations

import threading

from .config import DISPOSITIVO, MODELOS

_capa4 = None
_lock = threading.Lock()
descarga_estado = {"activa": False, "bytes": 0, "total": 0, "error": None, "terminada": False}


def capa4():
    """Instancia perezosa (importa torch solo cuando hace falta)."""
    global _capa4
    with _lock:
        if _capa4 is None:
            from capa4 import Capa4, Config
            _capa4 = Capa4(Config(modelos_dir=MODELOS, dispositivo=DISPOSITIVO))
        return _capa4


def descargar_pesos_en_segundo_plano() -> None:
    if descarga_estado["activa"]:
        return

    def _run():
        from capa4.modulo3_detector import BASE_BYTES, descargar_base
        descarga_estado.update(activa=True, bytes=0, total=BASE_BYTES, error=None, terminada=False)
        try:
            c4 = capa4()
            descargar_base(c4.ruta_base, progreso=lambda n, t: descarga_estado.update(bytes=n, total=t))
            c4.descargar()  # el siguiente análisis carga el perfil nuevo
            descarga_estado["terminada"] = True
        except Exception as exc:
            descarga_estado["error"] = str(exc)
        finally:
            descarga_estado["activa"] = False

    threading.Thread(target=_run, name="forensedoc-descarga", daemon=True).start()
