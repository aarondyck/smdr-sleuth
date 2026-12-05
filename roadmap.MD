# SMDR Sleuth: Roadmap

## Goal

Make SMDR Sleuth a reliable, easy-to-deploy tool for ingesting Avaya IP Office SMDR call records and browsing them in a web interface.

Concretely:

1. **Fix the known install failure** (GitHub issue #1, "no such table: smdr_records") so a fresh Docker Compose install records calls.
2. **Make the Docker deployment durable and secure enough** for a production network: data survives container restarts, and the web and API are not open to anyone on the LAN by default.
3. **Remove the duplicated code** so there is one backend and one frontend to maintain.
4. **Add the operational features proven in smdr-pro**: configurable port, rotating log files, and a non-Docker install path for Linux hosts.
5. **Add tests and automated releases** so a published Docker image is known to work.

---

## Current state

| Area | Current state | Impact |
|------|---------------|--------|
| Backend | FastAPI + SQLAlchemy + SQLite, TCP ingestion on port 5000 | Works, but see the path bug below |
| Frontend | React + Vite, identical to smdr-pro's frontend | No changes needed beyond config |
| Docker | `Docker/` folder with Dockerfile, entrypoint, compose file, and 6 reverse-proxy samples | Packaging exists, but the database path is broken |
| Code layout | Two backend copies (`backend/` and `Docker/backend/`) and two frontend copies (`web/` and `Docker/web/`) | `api.py` and `db_init.py` have already drifted |
| Database path | `db_init.py` in `Docker/backend/` writes to `backend/smdr.db`; the server and API use `smdr.db` relative to the working directory (`/app`) | Causes issue #1: the server opens an empty `/app/smdr.db` with no tables |
| Port | `smdr_server.py` hardcodes port 5000 | Cannot change without editing code |
| Logging | `print()` only | Nothing persists after a restart |
| Persistence | Compose sample has no volume for the database | Data is lost when the container is recreated |
| Security | No authentication on the API or web UI; ports 5173 and 5000 open on all interfaces | Anyone on the network can read call records |
| `.gitignore` | Contains about 3,477 specific `web/node_modules/...` file paths instead of `node_modules/`; also ignores `PROJECT.md` and `REQUIREMENTS.md` | New `node_modules` files can be committed; the file is unmaintainable |
| Tests | `backend/smdr_test.py` is a manual parsing utility; no test suite, no CI | Regressions are not caught |
| License | README states CC BY-NC 4.0; there is no `LICENSE` file | Unclear legal status for reuse |
| Issues | Issue #1 open, no response, 0 comments | Reporter is blocked |

---

## Notes from smdr-pro

smdr-pro (private, single branch) is being abandoned. It is the same application with a different deployment model. The items below are what it did better and what to carry over. Items that were problems in pro are listed too, so they are not repeated here.

### Carry over

- **Configurable listening port.** pro reads the port from the `app_port` environment variable and defaults to 5000. Sleuth should do the same so Docker users can change the port in compose without editing code.
- **Rotating log files.** pro configures Python `logging` with both a console handler and a `TimedRotatingFileHandler` (daily, 7 backups). Sleuth should replace its `print()` calls with the same setup, writing to a log file in the data volume.
- **Error handling in `db_init`.** pro wraps database creation in a `try/except` and logs the error. Sleuth should fail loudly and clearly if the schema cannot be created, rather than starting a server with no tables.
- **Non-Docker install for Linux.** pro includes systemd unit files (`smdr-backend.service`, `smdr-web.service`) and install scripts in `extras/` (`setup.sh`, `smdr_install.sh`, `tz_select.sh`, `nginx_proxy_setup.sh`). Sleuth should offer the same path for hosts where Docker is not wanted. The scripts need their hardcoded `/opt/smdr` paths parameterized.
- **Install documentation.** pro's `SETUP.md` lists exact package requirements per distribution. Sleuth needs an equivalent for its bare-metal path.

### Do not carry over

- **Committed `node_modules`.** pro tracks about 3,475 `web/node_modules` files in git. Sleuth must not do the same. Fix `.gitignore` with `node_modules/` instead.
- **Root-only deployment.** pro's setup assumes all files are owned by root under `/opt/smdr`. Sleuth should run as a dedicated non-root user.

---

## Decisions from discovery

| # | Topic | Decision |
|---|-------|----------|
| 1 | Review priority | Issue #1 and install failures first, then code tooling |
| 2 | Fix approach | Consolidate the duplicate code first, then fix the database path |
| 3 | Source of truth | Root `backend/` and `web/`. Delete `Docker/backend/` and `Docker/web/` after the consolidation. |
| 4 | Persistence | The named data volume ships in the same change as the path fix |
| 5 | Issue #1 reply | Not now. Reply when the fix ships. |
| 6 | `.gitignore` | Replace the 3,477-line file with a standard one |
| 7 | Tests and CI | pytest for the backend, plus a GitHub Actions workflow that lints, builds the frontend, and builds the Docker image |
| 8 | License | Add the full CC BY-NC 4.0 text as `LICENSE` at the repo root |
| 9 | Next area after issue #1 | Code tooling (items 6 and 7 above, and the LICENSE file) |

Differences found between the root and Docker copies, for the consolidation:
- `api.py`: the Docker copy imports `backend.models`; the root copy imports `models`. Keep the root import.
- `db_init.py`: the Docker copy uses `backend/smdr.db`; the root copy uses `smdr.db`. Neither matches the server's path, which is the cause of issue #1. Use one configurable data path (Phase 2).
- `__init__.py`: the Docker copy contains a placeholder comment ("...existing code..."). The root copy is empty. Keep the root version.
- `web/vite.config.js`: the Docker copy adds `allowedHosts: 'all'`. This setting is for the Vite dev server only. The production container serves the built files with `serve`, so move the setting only if the dev server is used behind a proxy.

## Verified against the Avaya SMDR documentation

- **Field count is 37.** Newer fields are appended at the end, so older records can be shorter. Missing trailing fields are stored as NULL, and the listener accepts them.
- **Line ending is CR LF (0x0D 0x0A).** The listener strips the CR. The simulator sends CR LF.
- **Call ID** starts at 1,000,000 and resets after each system restart. Records for one call share the Call ID, and `/calls` groups them on that basis.
- **Output order is not call-start order.** Records are written when each call leg ends. `/calls` sorts by call start time, so this is handled.
- **Cost fields use scaled units.** `cost_per_unit` is in 1/10,000 of a currency unit, and `mark_up` is in 1/100. The data is stored as sent. Scaling belongs in the display layer and is not done yet.
- **Field 35 (SMDR Record Time)** is documented as system time without DST. The documentation's intro also mentions UTC. The source is inconsistent here, so check it against a real system before relying on it.

## Phase 0: Triage and decisions

**Goal:** Unblock the user in issue #1 and make the decisions the later phases depend on.

### 0.1 Reply to issue #1

**Decided:** do not reply yet. Post the reply when the fix ships.

Post a short reply on issue #1 asking the reporter to confirm the Docker image version and whether `smdr.db` exists inside the container (`docker exec smdr-sleuth ls -l /app`). Tell them a fix is in progress and that a workaround is to start the container with an updated `docker-compose.yml` after Phase 1 ships.

### 0.2 Decisions (discovery)

1. **Port configuration:** Environment variable only, or also a config file? *Recommendation: environment variable (`SMDR_PORT`, `WEB_PORT`), matching the pattern from pro.*
2. **Authentication:** Is the tool used only on an isolated management VLAN, or on a shared network? *Recommendation: add at least HTTP basic auth or a login page before recommending it on a shared network.*
3. **Data retention:** How long should call records be kept? *Recommendation: configurable, default unlimited, with an optional purge command.*
4. **Primary deployment:** Docker, bare-metal Linux, or both? *Recommendation: Docker as the primary path, bare-metal as a supported alternative.*
5. **License:** Keep CC BY-NC 4.0 and add a `LICENSE` file, or change the license? *The license must be decided before accepting outside contributions.*

**Done when:** Issue #1 has a reply, and the decisions above are recorded in this file.

---

## Phase 1: Fix the install failure and consolidate the code

**Goal:** A fresh `docker compose up` records calls, and there is only one copy of each source file.

**Status:** Done on branch `fix/issue-1-db-path`, not yet pushed. Shared parser in `backend/smdr_parser.py`; duplicate root and `Docker/` sources removed.

### 1.1 Fix the database path

Use one absolute database path everywhere, set by a single constant or environment variable. For example, `/app/data/smdr.db`. Then:

- `db_init.py`, `smdr_server.py`, `api.py`, `ingest.py`, and `smdr_debug_server.py` all read the same path.
- The entrypoint no longer checks for `backend/smdr.db`.
- The Dockerfile creates the schema at container start (not only at build time), so a volume mounted over `/app/data` still gets a schema.

### 1.2 Remove duplicate code

- Keep `backend/` and `web/` at the repository root as the single source.
- Delete `Docker/backend/` and `Docker/web/` after confirming the root copies are the intended versions. The root `api.py` and `db_init.py` have the correct import (`from models import ...`).
- Update `Docker/Dockerfile` so it builds from the root copies. The Docker build context should be the repository root, so the Dockerfile paths change accordingly.

### 1.3 Fix `.gitignore`

Replace the 3,477 lines with a short standard file:

```
node_modules/
web/dist/
__pycache__/
*.pyc
.venv/
*.db
*.log
PROJECT.md
REQUIREMENTS.md
```

Remove any `node_modules` files already tracked, if any: `git rm -r --cached web/node_modules` if the path exists.

**Done when:** A clean clone runs `docker compose up`, a test record sent to port 5000 appears in the web UI, and `git status` shows no build artifacts.

---

## Phase 2: Configuration and logging

**Goal:** Ports and paths are configurable, and logs persist.

### 2.1 Environment-based configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `SMDR_PORT` | `5000` | TCP port for IP Office SMDR input |
| `API_PORT` | `8000` | FastAPI port |
| `WEB_PORT` | `5173` | Frontend port |
| `SMDR_DATA_DIR` | `/app/data` | Database and logs location |
| `LOG_LEVEL` | `INFO` | Logging verbosity |

Read these in one place (for example, `backend/config.py`) and use them everywhere.

### 2.2 Logging

Adopt pro's logging setup:

- Console handler plus a `TimedRotatingFileHandler` (daily, 7 backups) writing to `${SMDR_DATA_DIR}/smdr_server.log`.
- Replace every `print()` in `smdr_server.py` and `db_init.py` with `logging` calls.
- Log a clear line on startup showing the port and database path. This would have made issue #1 obvious.

### 2.3 Fail fast

If the database cannot be opened or the schema cannot be created, log the error and exit with a non-zero status. The entrypoint should stop the container rather than continue with the servers running.

**Done when:** Changing `SMDR_PORT` in compose moves the listener, and the log file survives a container restart.

---

## Phase 3: Data persistence

**Goal:** Call records survive container recreation and upgrades.

- Add a named volume or bind mount for `/app/data` in the sample `docker-compose.yml`.
- Document the volume in the README, including how to back up `smdr.db` (stop the container or use `sqlite3 smdr.db ".backup backup.db"`).
- Add a schema version check on startup so future model changes can be migrated. Alembic is the usual tool, but a simple `PRAGMA user_version` check is enough to start.

**Done when:** `docker compose down && docker compose up -d` keeps all records, and a documented backup restores cleanly.

---

## Phase 4: Security

**Goal:** The default deployment is not open to every device on the network.

### 4.1 Minimum

- Bind the published ports to the host's LAN interface only, or document the change: `"192.168.x.x:5173:5173"` in compose.
- Document that the SMDR port (5000) should be reachable only from the IP Office, and restricted with a firewall rule.
- Add a note that the API has no authentication and the sample reverse-proxy configs do not enable HTTPS by default.

### 4.2 Recommended

- Add authentication to the API and web UI (HTTP basic auth at the reverse proxy is the lowest-effort option; app-level login is the long-term option).
- Make the sample nginx or Caddy config enable HTTPS with a clear path for certificates. Caddy handles certificates automatically and is the simplest choice for a LAN.
- Run the container as a non-root user. **Done:** the image runs as `smdr` (UID 10001); only `/app/data` is writable by it.

**Done when:** A default install is reachable only from the LAN, and the README explains how to add authentication and HTTPS.

---

## Phase 5: Bare-metal Linux install (from smdr-pro)

**Goal:** Sleuth can run on a Linux host without Docker, using the approach proven in pro.

- Port the systemd unit files and install scripts from pro, replacing `/opt/smdr` with a configurable install directory.
- Create a dedicated `smdr` system user. Only the data directory is writable by that user.
- Port the `SETUP.md` package lists for Rocky/RHEL and Debian/Ubuntu.
- Use the same environment variables from Phase 2 in the systemd units (`Environment=SMDR_PORT=...`), instead of the `sed` edits pro uses to patch the unit files.
- Test on Rocky 9 and Ubuntu 24.04. Check SELinux: the data directory needs the correct context, for example under `/var/lib/smdr-sleuth`.

**Done when:** A fresh Rocky 9 VM can install and run sleuth as a service that starts at boot.

---

## Phase 6: Tests and CI

**Goal:** Changes are checked automatically before a Docker image is published.

**Status:** In place on `fix/issue-1-db-path`: 25 pytest tests, a GitHub Actions workflow (backend tests, frontend lint and build, container smoke test), and `scripts/smoke_test.sh`. Not yet run on GitHub.

### 6.1 Tests

- Convert `backend/smdr_test.py` into a `pytest` suite. **Done differently:** the field list and conversions moved to `backend/smdr_parser.py`, which the listener, the importer and `smdr_test.py` now share. The suite lives in `backend/tests/`. `smdr_test.py` stays as a manual paste-a-line tool.
- Add tests for: parsing a sample SMDR record, skipping malformed lines, writing a record to a temporary database, and the API `/records` and `/calls` endpoints with filters.
- Add a small simulator script that sends sample SMDR records to the TCP port. Use it in the end-to-end test. **Done:** `scripts/smdr_simulator.py`.

### 6.2 CI with GitHub Actions

Create `.github/workflows/ci.yml` that runs on every push and pull request:

1. Install Python dependencies and run `pytest`.
2. Install Node dependencies and run `npm run lint` and `npm run build` in `web/`.
3. Build the Docker image (no push).
4. Start the container and run `scripts/smoke_test.sh`, which sends simulated records and checks that `/calls` returns them.

**Done when:** CI is green on `main`, and a deliberately broken parser change fails the build.

---

## Phase 7: Publish and release

**Goal:** `aarondyck/smdr-sleuth:latest` on Docker Hub matches the tested code, and each release is traceable.

- Add a release workflow that builds and pushes the image on version tags (`v1.2.0`), using Docker Hub credentials stored as GitHub secrets.
- Tag images with both the version and `latest`.
- Keep the Docker Hub README in sync with the repository README.
- Add a `CHANGELOG.md` and record every change that affects deployment (new environment variables, volume paths, port changes).

**Done when:** Pushing `v1.x.y` publishes a matching image and the changelog entry is in the release.

---

## Phase 8: Documentation

- **README.md:** Keep the Docker quick start. Add the environment variable table and the volume and backup section.
- **docs/BARE_METAL.md:** The Phase 5 install guide.
- **docs/SECURITY.md:** The LAN, authentication, and HTTPS guidance from Phase 4.
- **docs/TROUBLESHOOTING.md:** Include issue #1's symptom, cause, and fix, plus how to check `/app/data` and the log file.
- **Remove** the duplicated `Docker/` copies of code from the documentation so readers are not sent to the wrong files.

---

## Open questions

1. Is the reporter in issue #1 running an image from before or after Phase 1? Their answer decides whether a hotfix image is needed before the full roadmap.
2. Will the tool be used on a shared network, or only an isolated management VLAN? (Drives the urgency of Phase 4.)
3. Should authentication be HTTP basic auth at the proxy, or built into the app?
4. How long must call records be kept, for compliance or billing?
5. Is CC BY-NC 4.0 still the intended license?
