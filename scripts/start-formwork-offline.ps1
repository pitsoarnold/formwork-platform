# FormWork - offline-capable dev launcher (Postgres with automatic SQLite fallback)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "FormWork offline launcher starting from $root" -ForegroundColor Cyan

# --- Pre-flight checks ---
$venvActivate = Join-Path $root "venv\Scripts\Activate.ps1"
$venvPython = Join-Path $root "venv\Scripts\python.exe"
if (-not (Test-Path $venvActivate) -or -not (Test-Path $venvPython)) {
    Write-Host "ERROR: Python virtual environment not found at '$root\venv'." -ForegroundColor Red
    Write-Host "Create it with Python 3.12 and install requirements.txt before running." -ForegroundColor Red
    exit 1
}

$nodeModules = Join-Path $root "frontend\node_modules"
if (-not (Test-Path $nodeModules)) {
    Write-Host "ERROR: frontend\node_modules not found." -ForegroundColor Red
    Write-Host "Run 'cd frontend; npm install' before launching." -ForegroundColor Red
    exit 1
}

function Test-PortFree {
    param([int]$Port)
    $listeners = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if ($listeners) {
        $procIds = ($listeners | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
        Write-Host "ERROR: Port $Port is already in use (PID: $procIds). Stop the existing process and retry." -ForegroundColor Red
        return $false
    }
    return $true
}

if (-not (Test-PortFree -Port 8103)) { exit 1 }
if (-not (Test-PortFree -Port 4183)) { exit 1 }

# Activate venv for pre-launch migrations/seeding
& $venvActivate

# Ensure JWT_SECRET exists if .env is absent
$envFile = Join-Path $root ".env"
$jwtFallbackCmd = ""
if (-not (Test-Path $envFile) -and -not $env:JWT_SECRET) {
    $fallbackSecret = "formwork-local-offline-dev-secret-change-in-production"
    $env:JWT_SECRET = $fallbackSecret
    $jwtFallbackCmd = "`$env:JWT_SECRET='$fallbackSecret'; "
}

# --- Database mode detection (Postgres -> SQLite fallback) ---
$useSqlite = $false
$sqliteReason = ""

$dockerCmd = Get-Command docker -ErrorAction SilentlyContinue
if (-not $dockerCmd) {
    $useSqlite = $true
    $sqliteReason = "Docker CLI not found"
} else {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    docker info *> $null
    $dockerExit = $LASTEXITCODE
    $ErrorActionPreference = $prevPref

    if ($dockerExit -ne 0) {
        $useSqlite = $true
        $sqliteReason = "Docker Desktop is not running"
    }
}

if (-not $useSqlite) {
    $prevPref = $ErrorActionPreference
    $ErrorActionPreference = "Continue"
    $runningContainer = (docker ps --filter "name=^formwork-db-1$" --filter "status=running" --format "{{.Names}}" 2>$null)
    $ErrorActionPreference = $prevPref

    if ($runningContainer -match "formwork-db-1") {
        Write-Host "Postgres container formwork-db-1 is already running (skipping docker compose up)." -ForegroundColor DarkCyan
    } else {
        Write-Host "Starting Postgres via docker compose up -d db..." -ForegroundColor Cyan
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        docker compose up -d db
        $composeExit = $LASTEXITCODE
        $ErrorActionPreference = $prevPref
        if ($composeExit -ne 0) {
            Write-Host "WARNING: docker compose up failed; falling back to SQLite." -ForegroundColor Yellow
            $useSqlite = $true
            $sqliteReason = "docker compose up failed"
        }
    }

    if (-not $useSqlite) {
        Write-Host "Waiting up to 30s for Postgres (formwork-db-1)..." -ForegroundColor Cyan
        $ready = $false
        $prevPref = $ErrorActionPreference
        $ErrorActionPreference = "Continue"
        for ($i = 0; $i -lt 30; $i++) {
            docker exec formwork-db-1 pg_isready -U formwork -d formwork_db *> $null
            if ($LASTEXITCODE -eq 0) { $ready = $true; break }
            Start-Sleep -Seconds 1
        }
        $ErrorActionPreference = $prevPref

        if (-not $ready) {
            Write-Host "WARNING: formwork-db-1 not ready after 30s; falling back to SQLite." -ForegroundColor Yellow
            $useSqlite = $true
            $sqliteReason = "formwork-db-1 not ready after 30s"
        }
    }
}

$backendDbEnvCmd = ""
if ($useSqlite) {
    $sqlitePath = Join-Path $root "demo_offline.sqlite"
    $sqliteAbsUrl = "sqlite+aiosqlite:///" + ($sqlitePath -replace '\\', '/')
    Write-Host "SQLite offline mode active ($sqliteReason)." -ForegroundColor Yellow
    Write-Host "Database: $sqliteAbsUrl" -ForegroundColor Yellow

    $env:DATABASE_URL = $sqliteAbsUrl
    $backendDbEnvCmd = "`$env:DATABASE_URL='$sqliteAbsUrl'; "

    $sqliteMissing = -not (Test-Path $sqlitePath)
    if ($sqliteMissing) {
        Write-Host "Initializing fresh demo_offline.sqlite (migrations + seed data)..." -ForegroundColor Cyan
        & $venvPython -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERROR: Alembic migration failed on SQLite." -ForegroundColor Red
            exit 1
        }
        & $venvPython -m scripts.seed_data
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERROR: Seeding failed on SQLite." -ForegroundColor Red
            exit 1
        }
    } else {
        Write-Host "Using existing demo_offline.sqlite (ensuring migrations are at head)..." -ForegroundColor Cyan
        & $venvPython -m alembic upgrade head
        if ($LASTEXITCODE -ne 0) {
            Write-Host "ERROR: Alembic migration failed on existing demo_offline.sqlite." -ForegroundColor Red
            exit 1
        }
    }
} else {
    Write-Host "Postgres mode active. Applying migrations..." -ForegroundColor Cyan
    & $venvPython -m alembic upgrade head
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Alembic migration failed on Postgres." -ForegroundColor Red
        exit 1
    }
}

# --- Launch backend (:8103) and frontend (:4183) ---
Write-Host "Launching backend on http://127.0.0.1:8103 ..." -ForegroundColor Cyan
$backendCmd = "cd '$root'; .\venv\Scripts\Activate.ps1; ${jwtFallbackCmd}${backendDbEnvCmd}python -m uvicorn app.main:app --reload --port 8103"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $backendCmd

Write-Host "Launching frontend on http://127.0.0.1:4183 ..." -ForegroundColor Cyan
$frontendCmd = "cd '$root\frontend'; npm run dev"
Start-Process powershell -ArgumentList "-NoExit", "-Command", $frontendCmd

# --- Wait briefly and open browser ---
Start-Sleep -Seconds 5
Write-Host "Opening http://127.0.0.1:4183 ..." -ForegroundColor Cyan
Start-Process "http://127.0.0.1:4183"

Write-Host ""
Write-Host "FormWork is up. Close the two spawned terminal windows to stop." -ForegroundColor Green
