<#
.SYNOPSIS
    Non-destructive local development setup helper for Vinay (Windows Native).
.DESCRIPTION
    Prepares isolated Python virtualenv, installs backend & frontend dependencies using npm ci/install,
    creates out-of-tree private dev storage directory, and checks PostgreSQL 18 availability.
    Does NOT modify existing databases or change global PowerShell execution policies.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "=== Vinay Native Windows Dev Setup ===" -ForegroundColor Green
Write-Host "Repo Root: $RepoRoot"

if ($RepoRoot -match "OneDrive") {
    Write-Warning "Workspace is inside OneDrive. Consider pausing OneDrive sync during npm/venv operations to avoid file lock contention."
}

# 1. Check PostgreSQL 18 readiness
$PgBin = "C:\Program Files\PostgreSQL\18\bin"
$PgIsReady = Join-Path $PgBin "pg_isready.exe"
if (Test-Path $PgIsReady) {
    & $PgIsReady -h localhost -p 5432
    if ($LASTEXITCODE -ne 0) {
        Write-Warning "PostgreSQL 18 is installed but not accepting connections on localhost:5432."
    }
} else {
    Write-Warning "PostgreSQL 18 binary not found at $PgBin. Verify your PostgreSQL installation."
}

# 2. Ensure out-of-tree private local storage directory exists
$PrivateStorageDir = "C:\vinay_private_storage"
if (-not (Test-Path $PrivateStorageDir)) {
    New-Item -ItemType Directory -Path $PrivateStorageDir -Force | Out-Null
    Write-Host "Created out-of-tree private dev storage: $PrivateStorageDir"
}

# 3. Backend Python virtualenv
$BackendDir = Join-Path $RepoRoot "backend"
$VenvDir = Join-Path $BackendDir ".venv"
$VenvPython = Join-Path $VenvDir "Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    Write-Host "Creating Python virtual environment at $VenvDir..."
    python -m venv $VenvDir
}

Write-Host "Installing backend dependencies..."
& $VenvPython -m pip install --upgrade pip
& $VenvPython -m pip install -e "$BackendDir[dev]"

# 4. Frontend npm dependencies
$FrontendDir = Join-Path $RepoRoot "frontend"
if (Test-Path (Join-Path $FrontendDir "package.json")) {
    Push-Location $FrontendDir
    try {
        if (Test-Path "package-lock.json") {
            Write-Host "Installing frontend dependencies with npm ci..."
            npm ci
        } else {
            Write-Host "Installing frontend dependencies with npm install..."
            npm install
        }
    } finally {
        Pop-Location
    }
}

Write-Host "Setup complete. Ensure backend\.env and frontend\.env.local are configured from .env.example." -ForegroundColor Green
