<#
.SYNOPSIS
    Starts the optional PostgreSQL-backed Python background worker (Phase 2+).
.DESCRIPTION
    In Phase 1, no background worker is required. This script launches the lightweight
    SELECT FOR UPDATE SKIP LOCKED worker when Phase 2+ reminder/PDF jobs are enabled.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Backend virtual environment not found. Run .\scripts\setup-dev.ps1 first."
}

Push-Location $BackendDir
try {
    Write-Host "Starting Vinay PostgreSQL background job worker..." -ForegroundColor Green
    & $VenvPython -m app.jobs.worker
} finally {
    Pop-Location
}
