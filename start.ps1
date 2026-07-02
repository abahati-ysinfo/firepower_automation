# FTD FDM Stage Runner - PowerShell Launcher
# Usage: .\start.ps1
# Installs dependencies, builds frontend, starts backend, opens browser.

param(
    [switch]$DevMode,      # Run frontend dev server separately on port 3000
    [int]$Port = 8000      # Backend port
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "  FTD FDM Stage Runner" -ForegroundColor Cyan
Write-Host "  ====================" -ForegroundColor DarkCyan
Write-Host ""

# 1. Check Python
Write-Host "[1/6] Checking Python..." -ForegroundColor Yellow
try {
    $pyVersion = python --version 2>&1
    Write-Host "       Found: $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "       ERROR: Python 3.11+ is required but not found." -ForegroundColor Red
    Write-Host "       Install from https://www.python.org/downloads/" -ForegroundColor Red
    exit 1
}

# 2. Check Node.js
Write-Host "[2/6] Checking Node.js..." -ForegroundColor Yellow
try {
    $nodeVersion = node --version 2>&1
    Write-Host "       Found: Node.js $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "       ERROR: Node.js 18+ is required but not found." -ForegroundColor Red
    Write-Host "       Install from https://nodejs.org/" -ForegroundColor Red
    exit 1
}

# 3. Setup Python venv and install deps
Write-Host "[3/6] Setting up Python environment..." -ForegroundColor Yellow
$backendDir = Join-Path $PSScriptRoot "backend"
$venvDir = Join-Path $backendDir ".venv"

if (-not (Test-Path $venvDir)) {
    python -m venv $venvDir
    Write-Host "       Created virtual environment" -ForegroundColor Green
}

$scriptsDir = Join-Path $venvDir "Scripts"
$venvPython = Join-Path $scriptsDir "python.exe"
$venvPip = Join-Path $scriptsDir "pip.exe"

& $venvPip install -r (Join-Path $backendDir "requirements.txt") --quiet
Write-Host "       Python dependencies installed" -ForegroundColor Green

# 4. Install frontend deps and build
Write-Host "[4/6] Building frontend..." -ForegroundColor Yellow
$frontendDir = Join-Path $PSScriptRoot "frontend"

Push-Location $frontendDir
if (-not (Test-Path "node_modules")) {
    npm install --silent
}

if (-not $DevMode) {
    npm run build --silent
    Write-Host "       Frontend built" -ForegroundColor Green
}
Pop-Location

# 5. Create required directories
Write-Host "[5/6] Creating directories..." -ForegroundColor Yellow
$logsDir = Join-Path $backendDir "logs"
$respDir = Join-Path $backendDir "responses"
if (-not (Test-Path $logsDir)) { New-Item -ItemType Directory -Path $logsDir | Out-Null }
if (-not (Test-Path $respDir)) { New-Item -ItemType Directory -Path $respDir | Out-Null }

# 6. Start services
Write-Host "[6/6] Starting services..." -ForegroundColor Yellow

$venvUvicorn = Join-Path $scriptsDir "uvicorn.exe"

if ($DevMode) {
    # Dev mode: separate frontend dev server
    Write-Host ""
    Write-Host "  DEV MODE - Starting backend on :$Port, frontend on :3000" -ForegroundColor Cyan
    Write-Host ""

    # Start frontend dev server in background
    $frontendJob = Start-Job -ScriptBlock {
        param($dir)
        Set-Location $dir
        npm run dev
    } -ArgumentList $frontendDir

    # Start backend
    Push-Location $backendDir
    Start-Process "http://localhost:3000" # Open browser to frontend dev server
    & $venvUvicorn "app.main:app" --host 127.0.0.1 --port $Port --reload
    Pop-Location
} else {
    # Production mode: backend serves built frontend
    Write-Host ""
    Write-Host "  FTD FDM Stage Runner is running at http://localhost:$Port" -ForegroundColor Green
    Write-Host "  Press Ctrl+C to stop." -ForegroundColor DarkGray
    Write-Host ""

    Push-Location $backendDir
    Start-Process "http://localhost:$Port"
    & $venvUvicorn "app.main:app" --host 127.0.0.1 --port $Port
    Pop-Location
}
