# CAPA: 1 · Captura (simula clientes que envían comprobantes)
"""Carga reclamos de demostración a través del portal público, como lo haría un cliente.

    .venv\\Scripts\\python scripts\\demo_reclamos.py                       # 12 reclamos al servidor local
    .venv\\Scripts\\python scripts\\demo_reclamos.py --url http://127.0.0.1:8090 -n 20

Usa las boletas sintéticas del sistema del equipo (demo/boletas: alteradas y auténticas, generadas por su
demo_tickets.py) y su registro de ventas simulado (demo/registro_emisor.json) para la consulta al emisor.
Clientes inventados con correos @example.com (dominio reservado para ejemplos: no llega a nadie).
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import urllib.request
import uuid
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
DEMO = RAIZ / "demo"

CLIENTES = ["María Quispe", "José Huamán", "Rosa Flores", "Luis Mamani", "Carmen Rojas", "Jorge Sánchez",
            "Ana Torres", "Pedro Castillo", "Lucía Ramírez", "Miguel Chávez", "Elena Vargas", "Raúl Mendoza"]
# qué diría el cliente según lo que se hizo con su boleta (mismo criterio que el demo del equipo)
MOTIVOS = {
    "total": ("DEVOLUCION", "Devolví todos los productos y quiero que me reembolsen el total que figura en mi boleta."),
    "copia_digito": ("PEDIDO_INCOMPLETO", "Pagué el total de mi boleta y el pedido llegó incompleto. Pido el reembolso total."),
    "empalme": ("PEDIDO_INCOMPLETO", "Me cobraron lo que dice la boleta y nunca me entregaron la compra. Quiero mi dinero."),
    "fecha": ("GARANTIA", "No me quieren cambiar el producto aunque, según la fecha de mi boleta, estoy dentro del plazo."),
    "precio": ("COBRO_INDEBIDO", "Me cobraron un precio mucho mayor que el de la góndola por uno de los productos. Pido la diferencia."),
    "cantidad": ("PEDIDO_INCOMPLETO", "En mi boleta figuran varias unidades de un producto pero en la bolsa solo venía una."),
    "linea_agregada": ("PEDIDO_INCOMPLETO", "Pagué un producto que figura en la boleta y no venía en mi pedido."),
    "minima": ("GARANTIA", "El producto salió defectuoso a la semana y quiero hacer válida la garantía con esta boleta."),
    "autentica": ("GARANTIA", "El producto vino defectuoso y quiero hacer válida la garantía con esta boleta."),
}


def _multipart(campos: dict, archivo: tuple[str, bytes]) -> tuple[bytes, str]:
    limite = uuid.uuid4().hex
    partes = []
    for k, v in campos.items():
        partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    nombre, datos = archivo
    partes.append(f'--{limite}\r\nContent-Disposition: form-data; name="comprobante"; filename="{nombre}"\r\n'
                  f"Content-Type: image/jpeg\r\n\r\n".encode() + datos + b"\r\n")
    partes.append(f"--{limite}--\r\n".encode())
    return b"".join(partes), f"multipart/form-data; boundary={limite}"


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--url", default="http://127.0.0.1:8090")
    ap.add_argument("-n", type=int, default=12)
    ap.add_argument("--semilla", type=int, default=7)
    a = ap.parse_args()
    rng = random.Random(a.semilla)
    verdad = json.loads((DEMO / "verdad.json").read_text(encoding="utf-8"))
    por_archivo = {v["archivo"]: v for v in verdad.values()}
    boletas = sorted((DEMO / "boletas").glob("*.jpg"))
    alteradas = [b for b in boletas if not b.name.startswith("good_")]
    autenticas = [b for b in boletas if b.name.startswith("good_")]
    rng.shuffle(alteradas); rng.shuffle(autenticas)
    # mezcla: dos alteradas por cada auténtica
    orden = []
    while (alteradas or autenticas) and len(orden) < a.n:
        orden += alteradas[:2] + autenticas[:1]
        alteradas, autenticas = alteradas[2:], autenticas[1:]
    for i, ruta in enumerate(orden[:a.n]):
        tipo = por_archivo.get(ruta.name, {}).get("tipo", "autentica")
        tipo_reclamo, motivo = MOTIVOS.get(tipo, MOTIVOS["autentica"])
        nombre = CLIENTES[i % len(CLIENTES)]
        usuario = nombre.lower().replace(" ", ".").translate(str.maketrans("áéíóúñ", "aeioun"))
        cuerpo, ctype = _multipart({"cliente_nombre": nombre, "cliente_correo": f"{usuario}@example.com",
                                    "cliente_documento": f"{rng.randint(10_000_000, 79_999_999)}",
                                    "tipo_reclamo": tipo_reclamo, "monto_reclamado": "", "motivo": motivo,
                                    "acepta": "1"}, (f"foto_{ruta.name}", ruta.read_bytes()))
        req = urllib.request.Request(f"{a.url}/api/portal/reclamos", data=cuerpo, method="POST",
                                     headers={"Content-Type": ctype})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                x = json.loads(r.read())
            print(f"{x['codigo']}  {nombre:<16} {ruta.name:<28} ({tipo})")
        except urllib.error.HTTPError as e:
            print("rechazado:", ruta.name, e.code, e.read()[:200])
        time.sleep(0.2)


if __name__ == "__main__":
    main()
