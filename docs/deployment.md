# Docker Deployment

## Prerequisites

- Docker Desktop with the Linux engine running.
- Docker Compose v2.
- A long random `POSTGRES_PASSWORD`.

## Prepare

Copy `.env.example` to `.env` and replace placeholder values. Do not copy real secrets into source control.

Set at least:

```text
POSTGRES_PASSWORD=<replace>
```

## Validate and build

```powershell
Set-Location C:\Users\Hemanth\Downloads\purnesh_aisys\FinGuard-AI
$env:POSTGRES_PASSWORD="<replace>"
docker compose -f compose.yaml config --quiet
docker compose -f compose.yaml build
```

## Start

```powershell
docker compose -f compose.yaml up -d
docker compose -f compose.yaml ps
docker compose -f compose.yaml logs --tail=100
```

The migration one-shot service applies Alembic migrations before normal backend startup.

## Verify

```powershell
curl.exe http://127.0.0.1:8080/health
curl.exe http://127.0.0.1:8080/ready
```

Open `http://127.0.0.1:8080`.

## Administrator provisioning

Use the container shell or a separately provisioned database workflow, and provide credentials interactively. Do not place a password in source or compose files.

## Stop

```powershell
docker compose -f compose.yaml stop
```

Retain the named `finguard_postgres` volume. Do not use destructive volume cleanup commands.
