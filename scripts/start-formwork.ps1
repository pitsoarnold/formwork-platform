# FormWork ? single-command dev launcher
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
Write-Host "FormWork launching from $root" -ForegroundColor Cyan

# 1. Docker check
try { docker info *> $null } catch {
    Write-Host "Docker Desktop is not running. Start it, then re-run." -ForegroundColor Red
    exit 1
}

# 2. Activate venv
$venv = Join-Path $root "venv\Scripts\Activate.ps1"
if (-not (Test-Path $venv)) {
    Write-Host "venv not found at $venv" -ForegroundColor Red
    exit 1
}
& $venv

# 3. Postgres
Write-Host "Starting Postgres..." -ForegroundColor Cyan
docker compose up -d db
if ($LASTEXITCODE -ne 0) { Write-Host "docker compose up failed." -ForegroundColor Red; exit 1 }

Write-Host "Waiting for Postgres..." -ForegroundColor Cyan
$ready = $false
for ($i = 0; $i -lt 30; $i++) {
    docker exec formwork-db-1 pg_isready -U formwork *> $null
    if ($LASTEXITCODE -eq 0) { $ready = $true; break }
    Start-Sleep -Seconds 1
}
if (-not $ready) { Write-Host "Postgres not ready in 30s." -ForegroundColor Red; exit 1 }

# 4. Migrations (idempotent)
Write-Host "Applying migrations..." -ForegroundColor Cyan
python -m alembic upgrade head

# 5. Backend (new window)
Write-Host "Launching backend on http://127.0.0.1:8103 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root'; .\venv\Scripts\Activate.ps1; python -m uvicorn app.main:app --reload --port 8103"

# 6. Frontend (new window)
Write-Host "Launching frontend on http://127.0.0.1:4183 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit","-Command","cd '$root\frontend'; npm run dev"

# 7. Open browser
Start-Sleep -Seconds 6
Write-Host "Opening http://127.0.0.1:4183 ..." -ForegroundColor Cyan
Start-Process "http://127.0.0.1:4183"

Write-Host ""
Write-Host "FormWork is up. Close the two terminal windows to stop." -ForegroundColor Green
