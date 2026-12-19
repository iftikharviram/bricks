$ErrorActionPreference = "Stop"

if (-not $env:TEST_DATABASE_URL) {
    Write-Host "TEST_DATABASE_URL is not set." -ForegroundColor Yellow
    Write-Host "Example:" -ForegroundColor Yellow
    Write-Host '$env:TEST_DATABASE_URL="postgresql+psycopg://postgres:PASSWORD@localhost:5432/bricks_test_db"'
    exit 1
}

Write-Host "Running ERP backend integration tests..." -ForegroundColor Cyan
python -m pytest -q tests test_api.py
