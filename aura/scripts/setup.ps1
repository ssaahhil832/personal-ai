param(
    [switch]$InstallPlaywright,
    [switch]$InstallWhisper,
    [switch]$FullInstall
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AURA - AI Unified Response Assistant" -ForegroundColor Cyan
Write-Host "  Windows Setup Script" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

$BackendDir = Join-Path $PSScriptRoot "..\backend"
$EnvFile = Join-Path $BackendDir ".env"

# Check Python
try {
    $pyVersion = python --version
    Write-Host "✓ Python: $pyVersion" -ForegroundColor Green
} catch {
    Write-Host "✗ Python not found. Please install Python 3.10+" -ForegroundColor Red
    exit 1
}

# Create virtual environment
$VenvDir = Join-Path $BackendDir ".venv"
if (-not (Test-Path $VenvDir)) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv $VenvDir
    Write-Host "✓ Virtual environment created" -ForegroundColor Green
} else {
    Write-Host "✓ Virtual environment exists" -ForegroundColor Green
}

# Activate and install dependencies
$Pip = Join-Path $VenvDir "Scripts\pip.exe"
Write-Host "Installing Python dependencies..." -ForegroundColor Yellow
& $Pip install --upgrade pip
& $Pip install -r (Join-Path $BackendDir "requirements.txt")

if ($InstallWhisper -or $FullInstall) {
    Write-Host "Installing Whisper (faster-whisper)..." -ForegroundColor Yellow
    & $Pip install faster-whisper
}

if ($InstallPlaywright -or $FullInstall) {
    Write-Host "Installing Playwright..." -ForegroundColor Yellow
    & $Pip install playwright
    python -m playwright install chromium
}

# Create .env if not exists
if (-not (Test-Path $EnvFile)) {
    Copy-Item (Join-Path $BackendDir ".env.example") $EnvFile
    Write-Host "✓ Created .env from .env.example" -ForegroundColor Green
} else {
    Write-Host "✓ .env already exists" -ForegroundColor Green
}

# Create data directories
$DataDir = Join-Path $BackendDir "data"
@("logs", "db", "workflows", "profiles", "screenshots", "memory\vectors") | ForEach-Object {
    $dir = Join-Path $DataDir $_
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
Write-Host "✓ Data directories created" -ForegroundColor Green

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Setup Complete!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "To start AURA:" -ForegroundColor White
Write-Host "  cd backend" -ForegroundColor Yellow
Write-Host "  .venv\Scripts\activate" -ForegroundColor Yellow
Write-Host "  python -m app.main" -ForegroundColor Yellow
Write-Host ""
Write-Host "To start with auto-reload (dev):" -ForegroundColor White
Write-Host "  $env:AURA_DEBUG='true'; python -m app.main" -ForegroundColor Yellow
Write-Host ""
Write-Host "API will be available at:" -ForegroundColor White
Write-Host "  http://localhost:8742" -ForegroundColor Yellow
Write-Host "  http://localhost:8742/docs (Swagger UI)" -ForegroundColor Yellow
