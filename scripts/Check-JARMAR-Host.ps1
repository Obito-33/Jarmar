[CmdletBinding()]
param()

$ErrorActionPreference = "Continue"
$Root = Split-Path -Parent $PSScriptRoot

function Write-Check([string]$Name, [string]$Value, [string]$Status = "INFO") {
    $color = switch ($Status) {
        "OK" { "Green" }
        "WARN" { "Yellow" }
        "FAIL" { "Red" }
        default { "Cyan" }
    }
    Write-Host ("[{0}] {1}: {2}" -f $Status, $Name, $Value) -ForegroundColor $color
}

Write-Host ""
Write-Host "JARMAR - Local PC readiness check" -ForegroundColor Cyan
Write-Host "This check is read-only. It does not install software or send device information anywhere."
Write-Host ""

try {
    $os = Get-CimInstance Win32_OperatingSystem
    Write-Check "Windows" ("{0} ({1})" -f $os.Caption, $os.Version)
    $ramGB = [math]::Round($os.TotalVisibleMemorySize / 1MB, 1)
    Write-Check "System RAM" ("{0} GB" -f $ramGB) $(if ($ramGB -ge 16) { "OK" } elseif ($ramGB -ge 8) { "WARN" } else { "FAIL" })
} catch {
    Write-Check "Windows details" "Could not read OS information" "WARN"
}

$python = Get-Command py -ErrorAction SilentlyContinue
if ($python) {
    $pyVersion = & py -3 --version 2>&1
    if ($LASTEXITCODE -eq 0) { Write-Check "Python" $pyVersion "OK" } else { Write-Check "Python" "Python 3 launcher found, but Python 3 could not be started" "WARN" }
} else {
    Write-Check "Python" "Python launcher not found; JARMAR requires Python 3.11+" "FAIL"
}

$node = Get-Command node -ErrorAction SilentlyContinue
if ($node) {
    $nodeVersion = & node --version 2>&1
    $major = 0
    if ("$nodeVersion" -match "^v(\d+)") { $major = [int]$Matches[1] }
    Write-Check "Node.js" $nodeVersion $(if ($major -ge 20) { "OK" } else { "FAIL" })
} else {
    Write-Check "Node.js" "Node.js 20+ and npm are required" "FAIL"
}

$npm = Get-Command npm -ErrorAction SilentlyContinue
if ($npm) { Write-Check "npm" (& npm --version 2>&1) "OK" } else { Write-Check "npm" "Not found" "FAIL" }

try {
    $gpus = @(Get-CimInstance Win32_VideoController | Where-Object { $_.Name })
    if ($gpus.Count -eq 0) {
        Write-Check "GPU" "No display adapter information returned" "WARN"
    } else {
        foreach ($gpu in $gpus) {
            $vram = if ($gpu.AdapterRAM -and $gpu.AdapterRAM -gt 0) { "{0} GB reported" -f [math]::Round($gpu.AdapterRAM / 1GB, 1) } else { "Dedicated memory not reported by Windows" }
            Write-Check "GPU" ("{0}; {1}" -f $gpu.Name, $vram)
        }
    }
} catch {
    Write-Check "GPU" "Could not read display adapter information" "WARN"
}

try {
    $drive = Get-PSDrive -Name ([IO.Path]::GetPathRoot($Root).Substring(0,1)) -ErrorAction Stop
    $freeGB = [math]::Round($drive.Free / 1GB, 1)
    Write-Check "Free disk space" ("{0} GB on repository drive" -f $freeGB) $(if ($freeGB -ge 10) { "OK" } else { "WARN" })
} catch {
    Write-Check "Free disk space" "Could not determine free space" "WARN"
}

Write-Host ""
Write-Host "Next step: from the JARMAR repository folder, run:"
Write-Host "  .\scripts\start-jarmar.bat" -ForegroundColor Green
Write-Host "Then open http://127.0.0.1:5173"
Write-Host ""
Write-Host "GPU information is only an inventory check. Local AI model compatibility depends on the model's memory requirements and available VRAM."
