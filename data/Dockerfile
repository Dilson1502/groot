FROM python:3.13-slim
# Install libgomp1 for LightGBM and libexpat1 for rasterio.
RUN apt-get update \
    && apt-get install -y --no-install-recommends libexpat1 libgomp1 \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
ENV PYTHONPATH=/app \
    PYTHONUTF8=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=0 \
    OMP_NUM_THREADS=1 \
    PYTEST_ADDOPTS="-p no:cacheprovider" \
    STORAGE_DIR=/app/storage \
    DELIVERY_DIR=/delivery
COPY run_pipeline.sh .
COPY src/ src/
COPY tests/ tests/
CMD ["bash", "run_pipeline.sh"]
