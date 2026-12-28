# Phase 10 Deployment Architecture

Four Compose services are defined:

1. PostgreSQL 16.11 with a named volume.
2. One-shot Alembic migration service.
3. FastAPI backend using the existing model and configuration paths.
4. Nginx-served React frontend with same-origin API proxies.

The frontend binds to loopback port 8080. PostgreSQL is not published externally. Backend networking is internal to Compose.
