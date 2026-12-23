$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot
$Runtime = Join-Path $Root ".jarmar-runtime"

function Stop-OwnedProcess([string]$PidFile, [string]$ExpectedFragment) {
    if (-not (Test-Path $PidFile)) { return }
    $raw = (Get-Content $PidFile -Raw).Trim()
    Remove-Item $PidFile -Force
    $processId = 0
    if (-not [int]::TryParse($raw, [ref]$processId)) { return }
    $proc = Get-CimInstance Win32_Process -Filter "ProcessId = $processId" -ErrorAction SilentlyContinue
    if ($null -ne $proc -and $proc.CommandLine -like "*$ExpectedFragment*") {
        & taskkill.exe /PID $processId /T /F | Out-Null
        Write-Host "Stopped JARMAR process tree $processId"
    }
}

Stop-OwnedProcess (Join-Path $Runtime "desktop.pid") "npm.cmd run dev"
Stop-OwnedProcess (Join-Path $Runtime "backend.pid") "uvicorn backend.api.main:app"
Write-Host "JARMAR stop request completed. Any process not started by this launcher was left untouched."
