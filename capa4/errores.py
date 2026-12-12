# CAPA: 4 · Análisis (códigos de error del contrato)
"""Errores de la Capa 4 con el código que fija el contrato de salida.

Un error no es un veredicto: la Capa 6 lo muestra como «no analizable», nunca como «sin evidencia».
"""
from __future__ import annotations


class ErrorCapa4(Exception):
    """Base: el documento no pudo analizarse. `codigo` es el que viaja en el JSON de salida."""
    codigo = "ERROR_MODELO"


class ErrorEntrada(ErrorCapa4, ValueError):
    """Paso 1: la entrada no cumple el contrato (formato, tamaño, SHA-256)."""
    codigo = "ERROR_ENTRADA"


class ErrorModelo(ErrorCapa4, RuntimeError):
    """Pasos 4 a 7: la red no pudo correr (pesos ausentes o alterados, sin memoria tras el reintento)."""
    codigo = "ERROR_MODELO"
