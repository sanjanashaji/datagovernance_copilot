#!/usr/bin/env pwsh
# Start AI Data Governance Copilot

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$ProjectRoot = Split-Path -Parent $ScriptDir

Set-Location $ProjectRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example - please set GEMINI_API_KEY before using chat."
}

Write-Host "Starting AI Data Governance Copilot..."
docker compose up --build -d

Write-Host ""
Write-Host "Services starting. Access points:"
Write-Host "  Dashboard:  http://localhost:3000"
Write-Host "  API:        http://localhost:8000/docs"
Write-Host "  Grafana:    http://localhost:3001"
Write-Host ""
Write-Host "Run 'docker compose logs -f backend' to monitor startup."
