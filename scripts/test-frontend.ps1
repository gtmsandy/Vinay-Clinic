<#
.SYNOPSIS
    Runs frontend ESLint, TypeScript check, Vitest unit tests, and optional Playwright tests sequentially.
#>
[CmdletBinding()]
param(
    [switch]$WithE2E
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RepoRoot "frontend"

Push-Location $FrontendDir
try {
    Write-Host "[1/3] Running ESLint..." -ForegroundColor Cyan
    npm run lint

    Write-Host "[2/3] Running TypeScript typecheck..." -ForegroundColor Cyan
    npm run typecheck

    Write-Host "[3/3] Running Vitest unit tests..." -ForegroundColor Cyan
    npm run test

    if ($WithE2E) {
        Write-Host "[4/4] Running Playwright E2E tests..." -ForegroundColor Cyan
        npm run test:e2e
    }
} finally {
    Pop-Location
}
