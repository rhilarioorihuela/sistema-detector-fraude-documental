# CAPA: 4 · Análisis
"""Capa 4 · núcleo de análisis de ForenseDOC (especificación operativa v1).

Recibe la imagen JPEG de un comprobante y devuelve un veredicto estructurado: REVISAR o
SIN_EVIDENCIA, puntuación documental calibrada, regiones sospechosas ordenadas y medidas de la
captura. No cierra casos: final_decision es siempre HUMANA.

Organización (un archivo por paso o módulo del proceso):
    paso1_entrada         1 · validar bytes, SHA-256, límites
    paso2_decodificacion  2 · RGB, DCT, tabla QT
    modulo1_captura       3 · módulo 1: nitidez, ruido, calidad -> captura_degradada
    modulo3_detector      4 · módulo 3: FFDN oficial afinada (adaptador intercambiable)
    paso5_regiones        5 · máscara y componentes conexas
    modulo2_contexto      6 · módulo 2: contexto tardío (rescore / filter / none)
    modulo4_veredicto     7 · módulo 4: doc_score, decisión, final_decision HUMANA
    pipeline              orquesta 1-7 (clase Capa4)
    config / contrato     parámetros (fijos, calibrados, configurables) y JSON de entrada/salida
    evidencia             extras del producto: figuras y métricas con máscara de referencia
    api                   servicio HTTP independiente (POST /analizar, GET /salud, GET /version)
"""
from .config import PERFIL_AFINADO, PERFIL_BASE, Config  # noqa: F401
from .errores import ErrorCapa4, ErrorEntrada, ErrorModelo  # noqa: F401
from .pipeline import Capa4  # noqa: F401
