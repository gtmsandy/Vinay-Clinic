<#
.SYNOPSIS
    Runs backend linting, static type checking, Bandit security scan, and Pytest sequentially.
#>
[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$BackendDir = Join-Path $RepoRoot "backend"
$VenvScripts = Join-Path $BackendDir ".venv\Scripts"

$Ruff = Join-Path $VenvScripts "ruff.exe"
$Pyright = Join-Path $VenvScripts "pyright.exe"
$Bandit = Join-Path $VenvScripts "bandit.exe"
$Pytest = Join-Path $VenvScripts "pytest.exe"

Push-Location $BackendDir
try {
    Write-Host "[1/4] Running Ruff lint & format check..." -ForegroundColor Cyan
    & $Ruff check app tests
    & $Ruff format --check app tests

    Write-Host "[2/4] Running Pyright type check..." -ForegroundColor Cyan
    & $Pyright

    Write-Host "[3/4] Running Bandit static security scan..." -ForegroundColor Cyan
    & $Bandit -r app -c pyproject.toml

    Write-Host "[4/4] Running Pytest..." -ForegroundColor Cyan
    & $Pytest -v --basetemp=.pytest_tmp
} finally {
    Pop-Location
}
