# Docker Deployment

## Prerequisites

- Docker Desktop with the Linux engine running.
- Docker Compose v2 or later.
- A long, random `POSTGRES_PASSWORD` stored only in the ignored `.env` file.

## Prepare credentials

From the project root, create `.env` from `.env.example` if needed. Replace its `POSTGRES_PASSWORD` placeholder with a randomly generated secret; do not put the value in source control, a command argument, a report, or a screenshot. `.env` is ignored by Git.

For example, generate and write a 32-byte URL-safe value without printing it:

```powershell
Set-Location C:\Users\Hemanth\Downloads\purnesh_aisys\FinGuard-AI
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$bytes = New-Object byte[] 32
[System.Security.Cryptography.RandomNumberGenerator]::Create().GetBytes($bytes)
$secret = [Convert]::ToBase64String($bytes).TrimEnd('=').Replace('+', '-').Replace('/', '_')
$lines = [System.IO.File]::ReadAllLines('.env')
$updated = $lines | ForEach-Object {
    if ($_ -match '^POSTGRES_PASSWORD=') { "POSTGRES_PASSWORD=$secret" } else { $_ }
}
[System.IO.File]::WriteAllLines('.env', $updated, [System.Text.UTF8Encoding]::new($false))
Remove-Variable secret, bytes, lines, updated
```

Do not print or copy the secret. If the database volume already exists, changing this value alone does not rotate the database user's password; use a coordinated PostgreSQL password rotation before changing credentials on an existing deployment.

## Validate, build, and start

Compose reads `.env` automatically. Use `--quiet` when validating configuration so resolved credentials are not printed:

```powershell
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml build backend frontend
docker compose -f compose.yaml up -d
docker compose -f compose.yaml ps
```

The one-shot `migrate` service applies Alembic migrations before the backend starts. Confirm its exit code is 0 and the `postgres`, `backend`, and `frontend` services are healthy. The migration and backend accept the Compose-only `postgres` service hostname for the primary database URL; test database URLs remain restricted to loopback hosts.

The PostgreSQL data is held in the named `finguard_postgres` volume. A normal container restart preserves it. Do not use `docker compose down -v` or remove the named volume.

The Compose file loads the frozen `configs/phase7_2_refined_risk_v1.yaml` risk configuration and `configs/financial_indicators_phase7_2_candidate.yaml` indicator catalogue. The Phase 7.3 financial threat category mapping is loaded from `configs/financial_threat_categories.yaml`. Startup verifies their frozen checksums and versions; alternative paths or modified content are rejected. The selected risk/catalogue configuration versions are reported by the live API.

## Application URL and health

The frontend is published on loopback only:

- Application: <http://127.0.0.1:8080>
- Liveness: <http://127.0.0.1:8080/health>
- Readiness: <http://127.0.0.1:8080/ready>

The frontend uses `http://127.0.0.1:8080` as its API base; Nginx proxies API, health, and readiness requests to the backend.

## Provision an administrator

Provision an administrator interactively inside the running backend container; the script prompts for username, password, confirmation, and role, and stores a PBKDF2 password hash. Run this exact command from the project root:

```powershell
docker compose -f compose.yaml exec backend python scripts/provision_admin.py
```

Use a unique username and a strong password of at least 12 characters. Select `administrator` for full dashboard/review access or `reviewer` for review access. Do not pass credentials as command-line arguments or save them in Compose files. No active administrator is currently provisioned. Sign in at <http://127.0.0.1:8080/admin/login>.

## Stop without deleting data

```powershell
docker compose -f compose.yaml stop
```

This stops the services but retains the named database volume. Start them again with `docker compose -f compose.yaml up -d`.

## Live Phase 10 verification

The live deployment, migration, protected workflows, restart persistence, timing/resource observations, checksum verification, and screenshots are recorded in `reports/evidence/phase10_validation.md`, `reports/evidence/phase10_deployment_equivalence.md` and `reports/evidence/phase10_end_to_end_deployment.md`. Earlier Phase 4 measurements are retained and labeled separately from selected Phase 7.2 results. Screenshots are in `reports/phase10/screenshots/`. Phase 10.1 has not started.
