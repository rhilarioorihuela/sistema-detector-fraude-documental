# ForenseDOC · imagen con PyTorch CUDA 12.8 (compatible con RTX 50xx / Blackwell sm_120 y GPU anteriores).
# Para CPU: docker build --build-arg TORCH_INDEX=https://download.pytorch.org/whl/cpu .
FROM python:3.11-slim

ARG TORCH_INDEX=https://download.pytorch.org/whl/cu128
ARG TORCH_VERSION=2.7.1
ARG TORCHVISION_VERSION=0.22.1

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    FORENSEDOC_DATOS=/datos FORENSEDOC_MODELOS=/modelos

RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN pip install torch==${TORCH_VERSION} torchvision==${TORCHVISION_VERSION} --index-url ${TORCH_INDEX}
COPY requirements.txt .
RUN pip install -r requirements.txt && pip install --no-deps "rapidocr_onnxruntime==1.4.4" \
    && (pip install "jpegio>=0.4" || echo "jpegio no disponible: se usa jpeglib")

COPY capa4 ./capa4
COPY backend ./backend
COPY frontend ./frontend
COPY modelos/*.json /app/modelos_defecto/
COPY LICENCIA_*.txt ./
COPY scripts/entrypoint.sh /entrypoint.sh

RUN useradd -m -u 1000 forense && mkdir -p /datos /modelos && chown -R forense /datos /modelos /app \
    && sed -i 's/\r$//' /entrypoint.sh && chmod +x /entrypoint.sh
USER forense

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=40s CMD curl -fs http://localhost:8000/api/salud || exit 1
ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "backend.app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
