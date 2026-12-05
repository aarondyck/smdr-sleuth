# Build context is the repository root (see docker-compose.yml).
# Source of truth: backend/ and web/ at the repo root.

# --- Stage 1: build the React frontend ---
FROM node:20-slim AS frontend
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# --- Stage 2: runtime (Python only; no Node, no npm, no network needed at launch) ---
FROM python:3.11-slim
WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend/ /app/backend/
COPY --from=frontend /app/web/dist /app/web/dist
COPY Docker/entrypoint.sh /app/entrypoint.sh
COPY Docker/serve_ui.py /app/serve_ui.py
RUN chmod +x /app/entrypoint.sh

# Run as an unprivileged user. Only the data directory is writable.
# The UID is fixed so host-side volume permissions can be set predictably.
RUN groupadd --system --gid 10001 smdr \
 && useradd --system --uid 10001 --gid smdr --home-dir /app --no-create-home smdr \
 && mkdir -p /app/data \
 && chown smdr:smdr /app/data

# Database and logs live here. Mount a volume on this path to keep data.
ENV SMDR_DATA_DIR=/app/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER smdr
EXPOSE 8000 5000 5173
ENTRYPOINT ["bash", "/app/entrypoint.sh"]
