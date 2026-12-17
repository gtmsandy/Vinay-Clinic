<#
.SYNOPSIS
    Starts the Vinay Next.js 16 frontend dev server.
#>
[CmdletBinding()]
param(
    [int]$Port = 3000
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$FrontendDir = Join-Path $RepoRoot "frontend"

if (-not (Test-Path (Join-Path $FrontendDir "node_modules"))) {
    throw "Frontend node_modules not found. Run .\scripts\setup-dev.ps1 first."
}

Push-Location $FrontendDir
try {
    Write-Host "Starting Vinay Next.js frontend on http://localhost:$Port ..." -ForegroundColor Green
    npm run dev -- --port $Port
} finally {
    Pop-Location
}
