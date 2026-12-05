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
RUN chmod +x /app/entrypoint.sh

# Database and logs live here. Mount a volume on this path to keep data.
ENV SMDR_DATA_DIR=/app/data \
    PYTHONUNBUFFERED=1
RUN mkdir -p /app/data

EXPOSE 8000 5000 5173
ENTRYPOINT ["bash", "/app/entrypoint.sh"]
