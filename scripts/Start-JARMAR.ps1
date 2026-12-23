[CmdletBinding()]
param([switch]$NoBrowser)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root ".jarmar-runtime"
New-Item -ItemType Directory -Path $Runtime -Force | Out-Null
$BackendLog = Join-Path $Runtime "backend.log"
$BackendErrorLog = Join-Path $Runtime "backend-error.log"
$DesktopLog = Join-Path $Runtime "desktop.log"
$DesktopErrorLog = Join-Path $Runtime "desktop-error.log"
$BackendPid = Join-Path $Runtime "backend.pid"
$DesktopPid = Join-Path $Runtime "desktop.pid"

function Test-Endpoint([string]$Url) {
    try { Invoke-WebRequest -Uri $Url -UseBasicParsing -TimeoutSec 2 | Out-Null; return $true }
    catch { return $false }
}
function Wait-Endpoint([string]$Url, [System.Diagnostics.Process]$Process, [string]$Name) {
    for ($i = 0; $i -lt 45; $i++) {
        if (Test-Endpoint $Url) { return }
        if ($Process.HasExited) { throw "$Name stopped during startup. Check its log in .jarmar-runtime." }
        Start-Sleep -Seconds 1
    }
    throw "$Name did not become ready. Check its log in .jarmar-runtime."
}

Write-Host "JARMAR startup" -ForegroundColor Cyan
Write-Host "Repository: $Root"
$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    $pyLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($pyLauncher) { & py -3 -m venv (Join-Path $Root ".venv") }
    else {
        $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
        if (-not $pythonCommand) { throw "Python 3.11+ is required. Install Python and retry." }
        & python -m venv (Join-Path $Root ".venv")
    }
    if ($LASTEXITCODE -ne 0) { throw "Could not create the Python virtual environment." }
}
$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path (Join-Path $Root ".venv\Lib\site-packages\fastapi"))) {
    Write-Host "Installing JARMAR backend dependencies..." -ForegroundColor Yellow
    & $python -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) { throw "Could not update pip." }
    & $python -m pip install -e $Root
    if ($LASTEXITCODE -ne 0) { throw "Backend dependency installation failed." }
}
$node = Get-Command node -ErrorAction SilentlyContinue
if (-not $node) { throw "Node.js 20+ and npm are required." }
$nodeVersion = & node --version
if ($nodeVersion -notmatch "^v(\d+)" -or [int]$Matches[1] -lt 20) { throw "Node.js 20 or newer is required. Detected: $nodeVersion" }
$npm = Get-Command npm.cmd -ErrorAction SilentlyContinue
if (-not $npm) { throw "npm was not found. Reinstall Node.js with npm included." }
$Desktop = Join-Path $Root "apps\desktop"
if (-not (Test-Path (Join-Path $Desktop "node_modules"))) {
    Write-Host "Installing desktop dependencies..." -ForegroundColor Yellow
    Push-Location $Desktop
    try {
        if (Test-Path (Join-Path $Desktop "package-lock.json")) { & npm.cmd ci }
        else { & npm.cmd install }
        if ($LASTEXITCODE -ne 0) { throw "Desktop dependency installation failed." }
    } finally { Pop-Location }
}
if (-not (Test-Endpoint "http://127.0.0.1:8765/api/health")) {
    $backendProcess = Start-Process -FilePath $python -ArgumentList @("-m","uvicorn","backend.api.main:app","--host","127.0.0.1","--port","8765") -WorkingDirectory $Root -WindowStyle Hidden -PassThru -RedirectStandardOutput $BackendLog -RedirectStandardError $BackendErrorLog
    Set-Content -Path $BackendPid -Value $backendProcess.Id -Encoding ASCII
    Wait-Endpoint "http://127.0.0.1:8765/api/health" $backendProcess "JARMAR backend"
    Write-Host "Backend ready: http://127.0.0.1:8765" -ForegroundColor Green
} else { Write-Host "Backend already responds on port 8765; leaving its process untouched." -ForegroundColor Yellow }
if (-not (Test-Endpoint "http://127.0.0.1:5173")) {
    $desktopProcess = Start-Process -FilePath "cmd.exe" -ArgumentList @("/c","npm.cmd run dev -- --host 127.0.0.1") -WorkingDirectory $Desktop -WindowStyle Hidden -PassThru -RedirectStandardOutput $DesktopLog -RedirectStandardError $DesktopErrorLog
    Set-Content -Path $DesktopPid -Value $desktopProcess.Id -Encoding ASCII
    Wait-Endpoint "http://127.0.0.1:5173" $desktopProcess "JARMAR desktop"
    Write-Host "Desktop ready: http://127.0.0.1:5173" -ForegroundColor Green
} else { Write-Host "Desktop already responds on port 5173; leaving its process untouched." -ForegroundColor Yellow }
Write-Host "JARMAR is ready. Stop launcher-owned processes with scripts\Stop-JARMAR.ps1." -ForegroundColor Green
if (-not $NoBrowser) { Start-Process "http://127.0.0.1:5173" }
