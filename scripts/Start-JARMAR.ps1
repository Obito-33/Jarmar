[CmdletBinding()]
param(
    [switch]$SkipInstall
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root ".jarmar-runtime"
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$DesktopDir = Join-Path $Root "apps\desktop"

New-Item -ItemType Directory -Force -Path $Runtime | Out-Null
Set-Location $Root

if (-not (Get-Command py -ErrorAction SilentlyContinue) -and -not (Test-Path $VenvPython)) {
    throw "Python 3.11+ is required. Install Python and enable the 'py' launcher."
}
if (-not (Get-Command npm -ErrorAction SilentlyContinue)) {
    throw "Node.js 20+ (including npm) is required for the desktop dashboard."
}

if (-not (Test-Path $VenvPython)) {
    if ($SkipInstall) { throw "Virtual environment is missing. Run without -SkipInstall once." }
    py -3 -m venv (Join-Path $Root ".venv")
}
if (-not $SkipInstall) {
    & $VenvPython -m pip install --upgrade pip
    & $VenvPython -m pip install -e .
    if (-not (Test-Path (Join-Path $DesktopDir "node_modules"))) {
        Push-Location $DesktopDir
        try { npm install } finally { Pop-Location }
    }
}

$BackendLog = Join-Path $Runtime "backend.log"
$DesktopLog = Join-Path $Runtime "desktop.log"
$BackendPid = Join-Path $Runtime "backend.pid"
$DesktopPid = Join-Path $Runtime "desktop.pid"

try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/health" -TimeoutSec 2
    Write-Host "JARMAR backend already responds at http://127.0.0.1:8765"
} catch {
    $backend = Start-Process -FilePath $VenvPython -ArgumentList @("-m","uvicorn","backend.api.main:app","--host","127.0.0.1","--port","8765") -WorkingDirectory $Root -PassThru -WindowStyle Hidden -RedirectStandardOutput $BackendLog -RedirectStandardError (Join-Path $Runtime "backend-error.log")
    Set-Content -Path $BackendPid -Value $backend.Id
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8765/api/health" -TimeoutSec 2
            $ready = $true
            break
        } catch {}
        if ($backend.HasExited) { throw "Backend exited during startup. Check $BackendLog" }
    }
    if (-not $ready) { throw "Backend did not become ready. Check $BackendLog" }
}

try {
    $desktopResponse = Invoke-WebRequest -Uri "http://127.0.0.1:5173" -TimeoutSec 2
    Write-Host "Desktop dev server already responds at http://127.0.0.1:5173"
} catch {
    $npm = (Get-Command npm).Source
    $desktop = Start-Process -FilePath $npm -ArgumentList @("run","dev","--","--host","127.0.0.1") -WorkingDirectory $DesktopDir -PassThru -WindowStyle Hidden -RedirectStandardOutput $DesktopLog -RedirectStandardError (Join-Path $Runtime "desktop-error.log")
    Set-Content -Path $DesktopPid -Value $desktop.Id
    $ready = $false
    for ($i = 0; $i -lt 30; $i++) {
        Start-Sleep -Seconds 1
        try {
            Invoke-WebRequest -Uri "http://127.0.0.1:5173" -TimeoutSec 2 | Out-Null
            $ready = $true
            break
        } catch {}
        if ($desktop.HasExited) { throw "Desktop server exited during startup. Check $DesktopLog" }
    }
    if (-not $ready) { throw "Desktop server did not become ready. Check $DesktopLog" }
}

Write-Host ""
Write-Host "JARMAR is running on this PC."
Write-Host "Dashboard: http://127.0.0.1:5173"
Write-Host "API docs:  http://127.0.0.1:8765/docs"
Write-Host "Stop with: .\scripts\Stop-JARMAR.ps1"
Write-Host "Logs:      $Runtime"
