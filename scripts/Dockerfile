# Install the tools that check the whole repository. The context is the root.
FROM node:24-slim AS node
WORKDIR /node
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund

FROM python:3.13-slim
RUN apt-get update \
    && apt-get install -y --no-install-recommends git libexpat1 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && git config --system --add safe.directory /repo
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY data/requirements.txt /requirements/data.txt
COPY backend/requirements.txt /requirements/backend.txt
COPY database/requirements.txt /requirements/database.txt
COPY scripts/requirements.txt /requirements/scripts.txt
RUN pip install --no-cache-dir \
    -r /requirements/data.txt \
    -r /requirements/backend.txt \
    -r /requirements/database.txt \
    -r /requirements/scripts.txt
COPY --from=node /node/node_modules /repo/frontend/node_modules
ENV PYTHONUTF8=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    RUFF_NO_CACHE=true \
    PYTEST_ADDOPTS="-p no:cacheprovider"
WORKDIR /repo
ENTRYPOINT ["bash", "scripts/check.sh"]
