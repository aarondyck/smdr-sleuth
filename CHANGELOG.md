# Changelog

All notable changes to SMDR Sleuth are recorded here. The newest version is listed first.

## 1.01 - 2026-12-05

First versioned release with a changelog.

### Fixed
- Fixed "no such table: smdr_records" (issue #1). The schema was created in one database file while the listener and web API read another. All components now use one database path, set by `SMDR_DATA_DIR` (default `/app/data`).
- Fixed the listener and the CSV importer storing the text "None" for missing trailing fields. Missing and empty fields are now stored as NULL.
- Fixed `ingest.py` failing on rows with boolean and numeric fields. It now uses the same parser as the listener.
- Fixed the web UI in the container not loading data. Port 5173 now forwards `/calls` and `/records` to the API.
- Fixed the nginx and HAProxy sample configs. Both are now verified against the running container.

### Changed
- The schema is created on every container start. Startup fails if this cannot be done.
- The container runs as a non-root user, `smdr` (UID 10001). Only `/app/data` is writable.
- Data is stored in a named volume, so it survives restarts and rebuilds.
- Reverse-proxy samples route `/calls` and `/records` to the API, instead of `/api/`.
- Duplicate source folders (`Docker/backend`, `Docker/web`) were removed. `backend/` and `web/` are the only sources.

### Added
- Test suite (`backend/tests`, 27 tests), run with `pytest`.
- `scripts/smdr_simulator.py` sends simulated IP Office records to the TCP port.
- `scripts/smoke_test.sh` checks a running instance end to end.
- GitHub Actions workflow: backend tests, frontend lint and build, and a container smoke test.
- `LICENSE` (CC BY-NC 4.0).

### Upgrading from an earlier image
Pull the new image and restart. If the container exits with a permission error on `smdr.db`, the data volume was created by an older image and is owned by root. Give it to the new user once. Data is kept:

```bash
docker run --rm -v docker_smdr-data:/app/data alpine chown -R 10001:10001 /app/data
docker compose -f Docker/docker-compose.yml up -d
```
