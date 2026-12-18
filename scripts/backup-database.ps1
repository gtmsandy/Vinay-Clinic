<#
.SYNOPSIS
    Creates a native PostgreSQL backup dump using pg_dump without embedding passwords.
.DESCRIPTION
    Set PGPASSWORD in your current shell session (never commit it) or use a .pgpass file.
    Store backups outside the OneDrive-synced repository directory.
#>
[CmdletBinding()]
param(
    [string]$DatabaseName = "vinay_clinic_dev",
    [string]$DbUser = "",
    [string]$DbHost = "localhost",
    [int]$DbPort = 5432,
    [string]$OutputDir = "C:\vinay_backups"
)

$ErrorActionPreference = "Stop"
$PgDump = "C:\Program Files\PostgreSQL\18\bin\pg_dump.exe"

if (-not (Test-Path $PgDump)) {
    throw "pg_dump.exe not found at $PgDump"
}
if ([string]::IsNullOrWhiteSpace($DbUser) -or $DbUser -eq "vinay_app") {
    throw "Specify an approved administrative backup role with -DbUser; vinay_app is never permitted."
}

if (-not (Test-Path $OutputDir)) {
    New-Item -ItemType Directory -Path $OutputDir -Force | Out-Null
}

$Timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$BackupFile = Join-Path $OutputDir "${DatabaseName}_${Timestamp}.dump"

Write-Host "Backing up database '$DatabaseName' to '$BackupFile'..." -ForegroundColor Cyan
& $PgDump -h $DbHost -p $DbPort -U $DbUser -F c -b -v -f $BackupFile $DatabaseName

if ($LASTEXITCODE -ne 0) {
    throw "pg_dump failed with exit code $LASTEXITCODE"
}

$Hash = (Get-FileHash -LiteralPath $BackupFile -Algorithm SHA256).Hash
$Metadata = [ordered]@{
    database = $DatabaseName
    host = $DbHost
    port = $DbPort
    backup_role = $DbUser
    created_at_utc = (Get-Date).ToUniversalTime().ToString("o")
    file = $BackupFile
    sha256 = $Hash
}
$Metadata | ConvertTo-Json | Set-Content -LiteralPath "$BackupFile.json" -Encoding UTF8
Write-Host "Backup completed: $BackupFile" -ForegroundColor Green
Write-Host "SHA-256: $Hash" -ForegroundColor Green
