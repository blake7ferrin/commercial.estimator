# Run from repo root after Postgres is up (Docker: docker compose -f infra/docker-compose.yml up -d)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot\..

Write-Host "Starting Postgres (if Docker is installed)..."
$compose = "infra/docker-compose.yml"
if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker compose -f $compose up -d
} else {
    Write-Host "Docker not found — start Postgres yourself on port 5432 (see apps/api/.env)."
}

Set-Location apps/api
Write-Host "Installing API package..."
pip install -e . -q
Write-Host "Running migrations..."
python -m alembic upgrade head
Write-Host "Done. Next:"
Write-Host "  Terminal 1: cd apps/api; uvicorn app.main:app --reload --port 8000"
Write-Host "  Terminal 2: cd apps/web; npm run dev"
