<#
.SYNOPSIS
    Starts the Vinay FastAPI backend server (single process, lightweight local mode).
#>
[CmdletBinding()]
param(
    [int]$Port = 8000,
    [switch]$NoReload
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $VenvPython)) {
    throw "Backend virtual environment not found. Run .\scripts\setup-dev.ps1 first."
}

Push-Location $BackendDir
try {
    $ArgsList = @("-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "$Port")
    if (-not $NoReload) {
        $ArgsList += "--reload"
    }
    Write-Host "Starting Vinay FastAPI backend on http://127.0.0.1:$Port ..." -ForegroundColor Green
    & $VenvPython @ArgsList
} finally {
    Pop-Location
}
