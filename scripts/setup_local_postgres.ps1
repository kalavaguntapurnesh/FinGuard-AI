param()

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $projectRoot

$dataDirectory = Join-Path $projectRoot "database\volumes\phase6_pgdata"
$databaseDirectory = Split-Path -Parent $dataDirectory
$environmentFile = Join-Path $projectRoot ".env"
$logFile = Join-Path $databaseDirectory "phase6_postgres.log"
$port = 55432

$initdbCommand = Get-Command initdb -ErrorAction Stop
$pgCtlCommand = Get-Command pg_ctl -ErrorAction Stop
$psqlCommand = Get-Command psql -ErrorAction Stop

if ((Test-Path $dataDirectory) -and -not (Test-Path (Join-Path $dataDirectory "PG_VERSION"))) {
    throw "The PostgreSQL data directory exists but is not an initialized cluster; inspect it before proceeding."
}

if (-not (Test-Path $dataDirectory)) {
    if (Test-Path $environmentFile) {
        throw "A local .env already exists; refusing to overwrite it."
    }
    New-Item -ItemType Directory -Force -Path $databaseDirectory | Out-Null
    $random = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $bytes = New-Object byte[] 32
    $random.GetBytes($bytes)
    $applicationPassword = [System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
    $random.GetBytes($bytes)
    $bootstrapPassword = [System.BitConverter]::ToString($bytes).Replace("-", "").ToLowerInvariant()
    $random.Dispose()

    $bootstrapFile = Join-Path $env:TEMP ("finguard_pg_" + [guid]::NewGuid().ToString("N") + ".pass")
    $sqlFile = Join-Path $env:TEMP ("finguard_pg_" + [guid]::NewGuid().ToString("N") + ".sql")
    try {
        Set-Content -Path $bootstrapFile -Value $bootstrapPassword -Encoding ascii
        $initArguments = @(
            "-D", $dataDirectory,
            "-U", "finguard_bootstrap",
            "--auth-host=scram-sha-256",
            "--auth-local=scram-sha-256",
            "--pwfile=$bootstrapFile"
        )
        & $initdbCommand.Source @initArguments
        if ($LASTEXITCODE -ne 0) {
            throw "initdb failed with exit code $LASTEXITCODE."
        }

        & $pgCtlCommand.Source -D $dataDirectory -l $logFile -o "-h 127.0.0.1 -p $port" -w start
        if ($LASTEXITCODE -ne 0) {
            throw "pg_ctl could not start the isolated local PostgreSQL cluster."
        }

        $sql = @"
CREATE ROLE finguard_app LOGIN PASSWORD '$applicationPassword' NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE finguard_dev OWNER finguard_app;
CREATE DATABASE finguard_test OWNER finguard_app;
REVOKE ALL ON DATABASE finguard_dev FROM PUBLIC;
REVOKE ALL ON DATABASE finguard_test FROM PUBLIC;
GRANT CONNECT, TEMPORARY ON DATABASE finguard_dev TO finguard_app;
GRANT CONNECT, TEMPORARY ON DATABASE finguard_test TO finguard_app;
"@
        Set-Content -Path $sqlFile -Value $sql -Encoding ascii
        $previousPassword = $env:PGPASSWORD
        try {
            $env:PGPASSWORD = $bootstrapPassword
            & $psqlCommand.Source -h 127.0.0.1 -p $port -U finguard_bootstrap -d postgres -w -v ON_ERROR_STOP=1 -f $sqlFile
            if ($LASTEXITCODE -ne 0) {
                throw "Dedicated application role/database provisioning failed."
            }
        }
        finally {
            if ($null -eq $previousPassword) {
                Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
            }
            else {
                $env:PGPASSWORD = $previousPassword
            }
        }

        $encodedPassword = [uri]::EscapeDataString($applicationPassword)
        $developmentUrl = "postgresql+psycopg://finguard_app:$encodedPassword@127.0.0.1:$port/finguard_dev"
        $testUrl = "postgresql+psycopg://finguard_app:$encodedPassword@127.0.0.1:$port/finguard_test"
        $envContents = @(
            "DATABASE_ENABLED=true",
            "DATABASE_URL=$developmentUrl",
            "TEST_DATABASE_URL=$testUrl",
            "DATABASE_POOL_SIZE=5",
            "DATABASE_MAX_OVERFLOW=5",
            "DATABASE_CONNECTION_TIMEOUT_SECONDS=5",
            "DATABASE_STATEMENT_TIMEOUT_MS=5000",
            "ANALYSIS_PERSISTENCE_POLICY=best_effort",
            "DATA_RETENTION_DAYS=30",
            "ALLOW_RETENTION_DELETION=false"
        )
        Set-Content -Path $environmentFile -Value $envContents -Encoding ascii
    }
    finally {
        Remove-Item $bootstrapFile -Force -ErrorAction SilentlyContinue
        Remove-Item $sqlFile -Force -ErrorAction SilentlyContinue
        $applicationPassword = $null
        $bootstrapPassword = $null
    }
}
elseif (-not (Test-Path $environmentFile)) {
    throw "An initialized cluster exists without its ignored local .env; refusing to create replacement credentials."
}

& $pgCtlCommand.Source -D $dataDirectory status
if ($LASTEXITCODE -ne 0) {
    & $pgCtlCommand.Source -D $dataDirectory -l $logFile -o "-h 127.0.0.1 -p $port" -w start
    if ($LASTEXITCODE -ne 0) {
        throw "The local PostgreSQL cluster could not be started."
    }
}
Write-Output "Local PostgreSQL development and test databases are ready on loopback port $port."
Write-Output "Credentials are stored only in the ignored .env; no secret values were printed."
