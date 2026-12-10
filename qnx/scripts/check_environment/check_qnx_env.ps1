$ErrorActionPreference = "Stop"
Write-Host "=== SurgiSim-RT QNX 8.0 Environment Check (Windows) ==="

$missing = $false
foreach ($var in @("QNX_HOST", "QNX_TARGET", "QNX_CONFIGURATION")) {
    $val = [Environment]::GetEnvironmentVariable($var)
    if ([string]::IsNullOrWhiteSpace($val)) {
        Write-Host "[MISSING] $var is not set" -ForegroundColor Red
        $missing = $true
    } elseif (-not (Test-Path -Path $val -PathType Container)) {
        Write-Host "[INVALID] $var directory does not exist: $val" -ForegroundColor Red
        $missing = $true
    } else {
        Write-Host "[OK]      $var=$val" -ForegroundColor Green
    }
}

Write-Host "--- Cross-Compilation Tools (Windows or WSL2) ---"
foreach ($cmd in @("qcc", "q++", "make")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "[OK]      $cmd -> $($found.Source)" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] $cmd not found on PATH" -ForegroundColor Red
        $missing = $true
    }
}

Write-Host "--- QEMU Quick Start Target Tools (Ubuntu 22.04/24.04 WSL2 recommended) ---"
foreach ($cmd in @("mkqnximage", "qemu-system-x86_64")) {
    $found = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($found) {
        Write-Host "[OK]      $cmd -> $($found.Source)" -ForegroundColor Green
    } else {
        Write-Host "[MISSING] $cmd not found on PATH" -ForegroundColor Red
        $missing = $true
    }
}

if ($missing) {
    Write-Host ""
    Write-Host "ERROR: QNX 8.0 toolchain or QEMU is not configured." -ForegroundColor Yellow
    Write-Host "See docs/environment/QNX_SETUP_GUIDE.md for installation instructions."
    exit 1
}

Write-Host "Environment check PASSED." -ForegroundColor Green
