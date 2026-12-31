# Phase 10 End-to-End Deployment

Live deployment URL: <http://127.0.0.1:8080> (loopback only).

## Verified workflow

1. Docker Compose started PostgreSQL and waited for its healthy check.
2. The migration service applied the schema through Alembic revision `20261228_0003` and exited successfully.
3. The backend started healthy and readiness returned `ready`; the frontend served successfully through Nginx.
4. A fictional customer message was analysed through the live UI/API. The result was shown in the browser and derived metadata persisted in PostgreSQL.
5. Consented structured feedback was submitted and then reviewed by an administrator as `reviewed` / `inconclusive`.
6. Login, protected dashboard/API routes, logout and post-logout token rejection were verified during the live administrator workflow. On the final image, unauthenticated protected-route access and invalid login were also verified to return HTTP 401.
7. PostgreSQL, backend and frontend were normally restarted. Analysis, feedback and administrator row counts remained unchanged across restart.

The customer analysis and administrator sign-in screenshots are in `reports/phase10/screenshots/`. No password or session token is in the screenshots or evidence. The validation-only administrator was deactivated after testing. Provision an administrator for ongoing use with `docker compose -f compose.yaml exec backend python scripts/provision_admin.py`; see `docs/deployment.md`.

Measured normal-restart-to-healthy-and-ready duration was 16.65 seconds. Warm `GET /ready` median/P95 was 22.90/41.00 ms over 30 requests; warm analysis median/P95 was 46.74/67.02 ms over 10 fictional requests. A single resource snapshot, image sizes and the limitations of these measurements are recorded in `phase10_validation.md`.

The corrected Compose configuration loads the frozen Phase 7.2 risk and indicator configurations and the Phase 7.3 category mapping. All 60 controlled development fixtures matched between the selected-configuration local service and container within `1e-12` numeric tolerance. See `phase10_deployment_equivalence.md`.

This is a live functional deployment check, not a load/scalability or fraud-effectiveness evaluation. No Phase 10.1 or Phase 10.2 testing was performed.
