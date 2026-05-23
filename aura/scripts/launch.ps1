param(
    [switch]$DevMode
)

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Launching AURA Desktop Assistant" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$BackendDir = Join-Path $PSScriptRoot "..\backend"
$FrontendDir = Join-Path $PSScriptRoot "..\frontend"
$VenvPython = Join-Path $BackendDir ".venv\Scripts\python.exe"

# Start Backend
Write-Host "[1/3] Starting backend..." -ForegroundColor Yellow
$backendJob = Start-Process -NoNewWindow -FilePath $VenvPython -ArgumentList "-m", "app.main" -WorkingDirectory $BackendDir -PassThru
Write-Host "[OK] Backend starting on http://127.0.0.1:8742" -ForegroundColor Green

# Start Frontend (Vite)
Write-Host "[2/3] Starting frontend..." -ForegroundColor Yellow
$frontendJob = Start-Process -NoNewWindow -FilePath "npx" -ArgumentList "vite" -WorkingDirectory $FrontendDir -PassThru
Start-Sleep 4
Write-Host "[OK] Frontend starting on http://127.0.0.1:5173" -ForegroundColor Green

# Wait for backend
Write-Host "[3/3] Waiting for backend..." -ForegroundColor Yellow
$maxWait = 15
$ready = $false
for ($i = 1; $i -le $maxWait; $i++) {
    try {
        $response = Invoke-WebRequest -Uri "http://127.0.0.1:8742/api/system/health" -TimeoutSec 2 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {}
    Start-Sleep 1
}

if ($ready) {
    Write-Host "[OK] Backend ready!" -ForegroundColor Green
} else {
    Write-Host "[WARN] Backend not reachable. Check the backend terminal." -ForegroundColor Yellow
}

# Launch Electron
Write-Host "Launching AURA desktop window..." -ForegroundColor Yellow
Start-Process -FilePath "npx" -ArgumentList "electron", "." -WorkingDirectory $FrontendDir

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AURA is running!" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Desktop window: should appear now" 
Write-Host "  Web UI:          http://localhost:5173"
Write-Host "  API Docs:        http://localhost:8742/docs"
Write-Host "  Backend API:     http://localhost:8742"
Write-Host ""
Write-Host "Press Ctrl+C in each terminal to stop."
Write-Host ""

# Keep script running so user sees output
if ($DevMode) {
    Read-Host "Press Enter to shut down..."
    $backendJob.Kill()
    $frontendJob.Kill()
}
