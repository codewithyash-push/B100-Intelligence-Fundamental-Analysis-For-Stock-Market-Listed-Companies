param(
  [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "Starting Nifty 100 dashboard setup..." -ForegroundColor Cyan

if (-not $SkipInstall) {
  Write-Host "Installing npm dependencies..."
  npm install
}

Write-Host ""
Write-Host "Dashboard: http://localhost:4000" -ForegroundColor Green
Write-Host "Press Ctrl+C to stop the dashboard."
Write-Host ""

npm start
