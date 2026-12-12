#!/bin/sh
# CAPA: Transversal · operación (Docker)
# Copia calibraciones y fichas por defecto al volumen de modelos sin pisar las existentes.
set -e
for f in /app/modelos_defecto/*.json; do
  [ -e "/modelos/$(basename "$f")" ] || cp "$f" /modelos/
done
exec "$@"
