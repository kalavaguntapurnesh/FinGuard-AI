param()

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
$dataDirectory = Join-Path $projectRoot "database\volumes\phase6_pgdata"
$pgCtlCommand = Get-Command pg_ctl -ErrorAction Stop

if (-not (Test-Path (Join-Path $dataDirectory "PG_VERSION"))) {
    throw "No FinGuard AI local PostgreSQL cluster was found at the configured data path."
}

& $pgCtlCommand.Source -D $dataDirectory -m fast -w stop
if ($LASTEXITCODE -ne 0) {
    throw "PostgreSQL shutdown failed with exit code $LASTEXITCODE."
}
