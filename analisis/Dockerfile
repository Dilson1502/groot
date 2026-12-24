FROM python:3.12.8-slim-bookworm
# LightGBM necesita OpenMP y rasterio, expat
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libexpat1 && rm -rf /var/lib/apt/lists/*
WORKDIR /proyecto
COPY analisis/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt
ENV PYTHONPATH=/proyecto/src RAIZ_PROYECTO=/proyecto PYTHONUTF8=1 PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTEST_ADDOPTS="-p no:cacheprovider" PYTHONHASHSEED=0 OMP_NUM_THREADS=1
COPY src/ /proyecto/src/
COPY tests/ /proyecto/tests/
CMD ["python", "-m", "rendimiento"]
