# CAPA: 6 · Presentación (reglas de reclamos de clientes)
"""Capa 6 · reglas del módulo de reclamos de clientes (tickets): catálogos, plazo, prioridad de la bandeja y
texto de la respuesta al cliente. La API HTTP está en routers/reclamos.py.

Flujo (caso de uso):
  1. El cliente presenta su reclamo con la foto del comprobante: en el portal público (/#/portal) o en tienda,
     correo o WhatsApp, donde lo registra un usuario de Atención al cliente.
  2. La boleta se analiza como cualquier documento (Capas 3 a 5) y se prepara la ayuda al revisor (Capa 6).
  3. Un revisor dictamina sobre la boleta (validación humana), decide si el reclamo procede y responde al cliente.
     La respuesta queda registrada como correo SIMULADO: no se envía a nadie.
  4. Informe del reclamo en HTML y PDF; el cliente consulta el estado con su código y su correo.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone

from ..transversal.security import utc

PLAZO_DIAS = int(os.environ.get("FORENSEDOC_PLAZO_RECLAMO_DIAS", "15"))
PORTAL_ACTIVO = os.environ.get("FORENSEDOC_PORTAL", "1") != "0"
TIPOS = {
    "DEVOLUCION": "Devolución o reembolso",
    "GARANTIA": "Garantía por producto defectuoso",
    "COBRO_INDEBIDO": "Cobro indebido o doble cobro",
    "PEDIDO_INCOMPLETO": "Pedido incompleto o no entregado",
    "OTRO": "Otro",
}
CANALES = {"web": "Portal web", "tienda": "En tienda", "correo": "Correo", "whatsapp": "WhatsApp"}
RESOLUCIONES = {
    "PROCEDE": "Procede",
    "NO_PROCEDE": "No procede",
    "FALTA_INFO": "Falta información",
}
# resolución que se sugiere según el dictamen sobre la boleta (el revisor puede cambiarla)
SUGERIDA = {"FRAUDE_CONFIRMADO": "NO_PROCEDE", "ALTERACION_NO_FRAUDULENTA": "PROCEDE",
            "SIN_ALTERACION": "PROCEDE", "NO_CONCLUYENTE": "FALTA_INFO"}
ORDEN_PRIORIDAD = {"alta": 0, "media": 1, "baja": 2, "cerrado": 3}


def plantilla(resolucion: str, r, revisor: str) -> str:
    """Texto del correo al cliente. Nunca afirma que la boleta sea «auténtica»: solo si el reclamo procede o no."""
    cuerpo = {
        "PROCEDE": f"Revisamos el comprobante que adjuntó a su reclamo {r.codigo}. Su reclamo procede y lo atenderemos "
                   "en un plazo máximo de 5 días hábiles. Nos pondremos en contacto con usted para concretar la solución.",
        "NO_PROCEDE": f"Revisamos el comprobante que adjuntó a su reclamo {r.codigo}. La verificación encontró que el "
                      "comprobante presenta alteraciones en su contenido, por lo que su reclamo no procede.\n\n"
                      "Si considera que se trata de un error, puede acercarse a cualquiera de nuestras tiendas con el "
                      "comprobante original impreso.",
        "FALTA_INFO": f"No pudimos verificar el comprobante que adjuntó a su reclamo {r.codigo}. Para continuar, envíenos "
                      "el archivo original: el PDF o XML del comprobante electrónico que recibió del emisor o, si no lo "
                      "tiene, la foto tal como la tomó su teléfono (adjunta por correo o por el portal, no reenviada por "
                      "WhatsApp, que la recomprime). La foto debe mostrar el comprobante completo, de frente y sin "
                      "recortes ni filtros.",
    }.get(resolucion)
    if not cuerpo:
        return ""
    return f"Estimado(a) {r.cliente_nombre}:\n\n{cuerpo}\n\nAtentamente,\n{revisor}\nÁrea de atención al cliente"


def prioridad(r) -> str:
    """alta: vencido, indicios del modelo o cuentas que no cuadran; media: cambios sospechosos, captura o «no
    analizable»; baja: el resto."""
    a = r.analisis
    if r.estado != "ABIERTO":
        return "cerrado"
    interp = json.loads(a.interpretacion_json) if a.interpretacion_json else {}
    if utc(r.vence) < datetime.now(timezone.utc) or a.categoria == "INDICIOS_FRAUDE" or interp.get("hallazgos_lectura"):
        return "alta"
    if a.categoria in ("CAMBIOS_SOSPECHOSOS", "CONSIDERACIONES") or a.estado == "ERROR":
        return "media"
    return "baja"


def ordenar_cola(reclamos) -> list:
    """Orden de la bandeja por atender: vencidos, luego prioridad (indicios, cuentas), luego el más antiguo."""
    ahora = datetime.now(timezone.utc)
    return sorted(reclamos, key=lambda r: (utc(r.vence) >= ahora, ORDEN_PRIORIDAD[prioridad(r)], r.creado))
