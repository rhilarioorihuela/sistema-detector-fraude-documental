# CAPA: 4 · Análisis · paso 4 · módulo 3 (red FFDN)
"""Paso 4 · módulo 3 (detector): FFDN oficial (TDOC) y, si está, el checkpoint afinado en RTM.

* El código de la red es el oficial de TDOC (commit fijado) en vendor/p24_ffdn/; su integridad se
  comprueba al cargar contra los SHA-256 del contenido publicado.
* La jerarquía FFDNOnRTM -> FFDNOficial -> FFDNPortable replica la del paquete capa4, de modo que
  capa4_rtm_B_ffdn.pth carga con las mismas claves ('net.net.*'). El detector es un adaptador con
  la firma forward(img, dct, qtb) -> logits: cambiar de red (p. ej. ensamble con ASC-Former) cambia
  este archivo y la calibración, no la API ni el JSON.
* Inferencia por ventanas de 512 px con solape 64 si la imagen supera 768 px; si la GPU se queda sin
  memoria se reintenta con ventanas de 384 y un segundo fallo es ERROR_MODELO.
* Selección de dispositivo: se comprueba que el PyTorch instalado trae kernels para la GPU (p. ej.
  sm_120 de la RTX 50xx); si no, se usa CPU y se avisa.
"""
from __future__ import annotations

import hashlib
import logging
import os
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .errores import ErrorModelo

log = logging.getLogger("forensedoc.capa4")

VENDOR = Path(__file__).resolve().parent / "vendor"
if str(VENDOR) not in sys.path:  # p24_compat y p24_ffdn se importan con nombres planos (código oficial sin tocar)
    sys.path.insert(0, str(VENDOR))

MEAN = np.array([0.485, 0.456, 0.406], np.float32)
STD = np.array([0.229, 0.224, 0.225], np.float32)
TILE_REINTENTO = 384

TDOC_COMMIT = "c1597c96031786c7261f57bba113ace3010a3b54"
BASE_ID = "1NlBfM3HuTk2QGuFFw-gBPOWkUOyvu-bo"
BASE_SHA = "393e60d654244179cab7d4ae2012dac962ee4211076f73d8eac9fc4f5060d182"
BASE_BYTES = 562691229
# SHA-256 del contenido publicado en TDOC@commit con saltos de línea LF.
VENDOR_SHA = {
    "convnextv2.py": "443a74e6d55ee78d42d333047bcb4191cb2f71607d1bceade3286cfc21c12814",
    "fph.py": "c5a281a0daa216d4507ec539e39ee82d0ea87564b4d324830177cf076e3f2e29",
    "timm_backbone.py": "71aaab8224e36ee0719b6b7af4ce8401c491279f42a95963593401ddc0f93691",
    "dwt_fpn.py": "dd676f690f484ab3ec277e12ef67f8cce6b31efe72405f075bd7bf4a7f597fa5",
}
_PATCH_ORIG = "from mmseg.models.necks.fpn import FPN  # type: ignore[import]"
_PATCH_NEW = "from p24_compat import FPN  # misma configuracion, PyTorch portable"


def sha256_archivo(path, chunk=8 << 20) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(chunk):
            h.update(b)
    return h.hexdigest()


def verificar_codigo_oficial() -> dict:
    """Comprueba que vendor/p24_ffdn/ es el código oficial (solo se sustituye el import de MMSeg)."""
    out = {}
    for name, esperado in VENDOR_SHA.items():
        txt = (VENDOR / "p24_ffdn" / name).read_text(encoding="utf-8").replace("\r\n", "\n")
        if name == "dwt_fpn.py":
            if txt.count(_PATCH_NEW) != 1:
                raise ErrorModelo("dwt_fpn.py no contiene el único cambio permitido.")
            txt = txt.replace(_PATCH_NEW, _PATCH_ORIG)
        real = hashlib.sha256(txt.encode("utf-8")).hexdigest()
        if real != esperado:
            raise ErrorModelo(f"El código de la red {name} no coincide con TDOC@{TDOC_COMMIT[:8]}.")
        out[name] = real
    return out


# ---------------- dispositivo ----------------
def info_dispositivo(preferencia: str = "auto") -> dict:
    """Elige cuda/cpu y explica por qué. Detecta GPU sin soporte en el PyTorch instalado."""
    info = {"torch": torch.__version__, "cuda_compilado": torch.version.cuda, "cuda_disponible": torch.cuda.is_available(),
            "gpu": None, "capacidad": None, "arquitecturas_torch": [], "dispositivo": "cpu", "aviso": None}
    if preferencia == "cpu":
        info["aviso"] = "CPU forzada por configuración."
        return info
    if not torch.cuda.is_available():
        info["aviso"] = ("PyTorch no detecta CUDA. Instale la variante cu128 o superior (necesaria para RTX 50xx) "
                         "o use CPU.")
        return info
    major, minor = torch.cuda.get_device_capability(0)
    sm = f"sm_{major}{minor}"
    archs = torch.cuda.get_arch_list()
    info.update(gpu=torch.cuda.get_device_name(0), capacidad=sm, arquitecturas_torch=archs,
                vram_gib=round(torch.cuda.get_device_properties(0).total_memory / 2**30, 1))

    def _num(a):
        d = "".join(ch for ch in a.split("_", 1)[-1] if ch.isdigit())
        return int(d) if d else 10**6
    compatible = sm in archs or any(a.startswith("compute_") and _num(a) <= major * 10 + minor for a in archs)
    if not compatible:
        info["aviso"] = (f"La GPU {info['gpu']} ({sm}) no está soportada por este PyTorch ({torch.__version__}, "
                         f"CUDA {torch.version.cuda}). Instale torch con índice cu128 o superior. Se usa CPU.")
        return info
    try:  # prueba real de un kernel: detecta instalaciones incompletas
        torch.ones(8, device="cuda").mul_(2).sum().item()
    except Exception as exc:  # pragma: no cover
        info["aviso"] = f"Falló la prueba de kernel en GPU ({exc}). Se usa CPU."
        return info
    info["dispositivo"] = "cuda"
    return info


# ---------------- pesos ----------------
def descargar_base(destino: Path, progreso=None) -> Path:
    """Descarga los pesos públicos FFDN/TDOC (537 MiB) y verifica tamaño y SHA-256."""
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.is_file() and destino.stat().st_size == BASE_BYTES and sha256_archivo(destino) == BASE_SHA:
        return destino
    tmp = destino.with_suffix(".descarga")
    url = f"https://drive.usercontent.google.com/download?id={BASE_ID}&export=download&confirm=t"
    req = urllib.request.Request(url, headers={"User-Agent": "forensedoc-instalador"})
    n = 0
    try:
        with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
            if "text/html" in r.headers.get("Content-Type", ""):
                raise RuntimeError("Google Drive devolvió una página (cuota de descargas). Descargue el archivo "
                                   f"manualmente desde https://drive.google.com/uc?id={BASE_ID} y cópielo a {destino}.")
            while chunk := r.read(8 << 20):
                f.write(chunk); n += len(chunk)
                if progreso:
                    progreso(n, BASE_BYTES)
        if tmp.stat().st_size != BASE_BYTES or sha256_archivo(tmp) != BASE_SHA:
            raise RuntimeError("El archivo descargado no coincide con el SHA-256 publicado; se descarta.")
        os.replace(tmp, destino)
        return destino
    finally:
        if tmp.exists():
            tmp.unlink()


def _torch_load(path, device="cpu"):
    try:
        return torch.load(path, map_location=device, weights_only=True, mmap=True)
    except Exception:
        # Checkpoints de entrenamiento con metadatos (p. ej. escalares numpy en 'val'). Solo se usa
        # con archivos que el administrador colocó en la carpeta de modelos.
        log.warning("Carga con weights_only=False para %s (metadatos de entrenamiento).", path)
        return torch.load(path, map_location=device, weights_only=False)


class FFDNOficial(nn.Module):
    """FFDN publicada con la firma forward(img, dct, qtb) -> logits (B,2,H,W)."""

    def __init__(self, weights_path):
        super().__init__()
        from p24_compat import FFDNPortable, load_ffdn_weights
        self.net = FFDNPortable()
        info = load_ffdn_weights(self.net, weights_path)
        if info["missing"] or info["unexpected"]:
            raise ErrorModelo(f"Carga incompleta de los pesos base: {info}")
        self.carga_base = info

    def forward(self, img, dct, qtb):
        H, W = img.shape[-2:]
        Hp, Wp = -(-H // 64) * 64, -(-W // 64) * 64  # stride 32 del backbone x 2 de la DWT
        if (Hp, Wp) != (H, W):  # relleno solo a la derecha/abajo: la rejilla 8x8 no se mueve
            img = F.pad(img, (0, Wp - W, 0, Hp - H)); dct = F.pad(dct, (0, Wp - W, 0, Hp - H))
        if qtb.dim() == 3:
            qtb = qtb.unsqueeze(1)
        logits, _cls = self.net({"x": img, "dct": dct.clamp(0, 20).long(), "qtb": qtb.clamp(0, 63).long()})
        return logits[:, :, :H, :W]


class FFDNOnRTM(nn.Module):
    """Misma jerarquía que el adaptador de la Capa 4: claves 'net.net.*'."""

    def __init__(self, weights_path):
        super().__init__()
        self.net = FFDNOficial(weights_path)

    def forward(self, img, dct, qtb):
        return self.net(img, dct, qtb)


def construir_modelo(pesos_base: Path, checkpoint_afinado: Path | None, device: torch.device) -> tuple[nn.Module, dict]:
    t0 = time.time()
    procedencia = {"codigo_oficial": verificar_codigo_oficial(), "tdoc_commit": TDOC_COMMIT}
    if not pesos_base.is_file():
        raise ErrorModelo(f"Faltan los pesos base FFDN/TDOC en {pesos_base}.")
    if pesos_base.stat().st_size != BASE_BYTES or sha256_archivo(pesos_base) != BASE_SHA:
        raise ErrorModelo("Los pesos base no coinciden con el SHA-256 publicado; no se cargan.")
    procedencia["pesos_base_sha256"] = BASE_SHA
    model = FFDNOnRTM(str(pesos_base))
    procedencia["tensores_base"] = model.net.carga_base["tensors_loaded"]
    if checkpoint_afinado is not None:
        ck = _torch_load(str(checkpoint_afinado))
        sd = ck["model"] if isinstance(ck, dict) and "model" in ck else ck
        sd = {k: v for k, v in sd.items() if not k.startswith("tac.bank_")}
        res = model.load_state_dict(sd, strict=False)
        malas = [k for k in res.missing_keys if not k.startswith("tac.bank_")] + list(res.unexpected_keys)
        if malas:
            raise ErrorModelo(f"El checkpoint afinado no corresponde a FFDNOnRTM: {malas[:6]}")
        procedencia["checkpoint_afinado_sha256"] = sha256_archivo(checkpoint_afinado)
        if isinstance(ck, dict):
            procedencia["checkpoint_iter"] = ck.get("iter")
        del ck, sd
    model.eval().to(device)
    for p in model.parameters():
        p.requires_grad_(False)
    procedencia["segundos_carga"] = round(time.time() - t0, 1)
    return model, procedencia


# ---------------- inferencia ----------------
@torch.no_grad()
def ffdn_logits_tiled(model, x, dct, qtb, tile=512, overlap=64, max_side=768):
    """Ventanas tile x tile con solape y promedio de logits (core_torch.py de capa4).
    Todas las posiciones son múltiplos de 8 (stride y H-tile lo son porque H se rellena a 32),
    de modo que cada ventana conserva la rejilla JPEG del documento."""
    B, _, H, W = x.shape
    if max(H, W) <= max_side:
        return model(x, dct, qtb).float(), 1
    stride = tile - overlap
    ys = sorted(set(list(range(0, max(1, H - tile + 1), stride)) + [max(0, H - tile)]))
    xs = sorted(set(list(range(0, max(1, W - tile + 1), stride)) + [max(0, W - tile)]))
    assert all(v % 8 == 0 for v in ys + xs), "ventanas desalineadas de la rejilla 8x8"
    out = torch.zeros(B, 2, H, W, device=x.device)
    cnt = torch.zeros(1, 1, H, W, device=x.device)
    for y in ys:
        for xx in xs:
            y1, x1 = min(H, y + tile), min(W, xx + tile)
            out[:, :, y:y1, xx:x1] += model(x[:, :, y:y1, xx:x1], dct[:, y:y1, xx:x1], qtb).float()
            cnt[:, :, y:y1, xx:x1] += 1
    return out / cnt, len(ys) * len(xs)


def _probabilidad(model, device, rgb_pad, dq, qt, T, tile, overlap, max_side):
    x = torch.from_numpy(((rgb_pad.astype(np.float32) / 255.0 - MEAN) / STD).transpose(2, 0, 1).copy())[None].to(device)
    d = torch.from_numpy(dq)[None].to(device)
    q = torch.from_numpy(np.asarray(qt, np.int64).reshape(8, 8))[None].to(device)
    with torch.autocast(device_type=device.type, enabled=(device.type == "cuda")):
        logits, n = ffdn_logits_tiled(model, x, d, q, tile=tile, overlap=overlap, max_side=max_side)
    prob = torch.softmax(logits.float() / T, 1)[0, 1].cpu().numpy()
    del x, d, logits
    return prob, n


def inferir(model, device, rgb_pad, dq, qt, T, *, tile, overlap, max_side) -> dict:
    """Probabilidad por píxel calibrada por temperatura (Hp x Wp) y datos de la geometría usada."""
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats()
    tile_usado = tile
    try:
        prob, n = _probabilidad(model, device, rgb_pad, dq, qt, T, tile, overlap, max_side)
    except torch.cuda.OutOfMemoryError:
        torch.cuda.empty_cache()
        tile_usado = TILE_REINTENTO
        try:
            prob, n = _probabilidad(model, device, rgb_pad, dq, qt, T, tile_usado, overlap, max_side)
        except torch.cuda.OutOfMemoryError as exc:
            torch.cuda.empty_cache()
            raise ErrorModelo("La GPU se quedó sin memoria incluso con ventanas de 384 px.") from exc
    pico = (torch.cuda.max_memory_allocated() / 2**30) if device.type == "cuda" else None
    return {"prob": prob, "ventanas": n, "tile": tile_usado, "pico_gpu_gib": pico}
