#!/bin/bash
set -e

# Run from the backend folder so 'from models import ...' resolves.
# The database location comes from SMDR_DATA_DIR (see backend/config.py).
cd /app/backend

echo "Data directory: ${SMDR_DATA_DIR}"

# Create or update the schema on every start. create_all is idempotent,
# so an existing database is left intact and a missing table is created.
echo "Initializing database..."
python db_init.py

echo "Starting FastAPI backend on port 8000..."
uvicorn api:app --host 0.0.0.0 --port 8000 &

echo "Starting SMDR TCP server on port 5000..."
python smdr_server.py &

echo "Starting frontend on port 5173 (pre-built files)..."
python -m http.server 5173 --bind 0.0.0.0 --directory /app/web/dist &

wait
