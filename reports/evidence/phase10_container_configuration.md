# Phase 10 Container Configuration

Backend:

- Python 3.10.20 slim Bookworm image.
- Pinned backend/database dependencies.
- Unprivileged runtime user where supported.
- Healthcheck against `/health`.

Frontend:

- Node 24.14.0 Alpine build stage.
- Nginx 1.28.0 Alpine runtime stage.
- SPA fallback and `/api/v1`, `/health`, `/ready` proxy routes.

PostgreSQL:

- PostgreSQL 16.11.
- Named `finguard_postgres` volume.
- Loopback-only frontend publication.
- Real passwords supplied only through Compose environment variables.
