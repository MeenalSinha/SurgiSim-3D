# Project-local QNX SDP 8.0 environment initializer (Windows PowerShell)
# Usage: $env:QNX_SDP_ROOT = "C:\qnx800"; . .\qnx\scripts\setup_environment\setup_qnx_env.ps1

if ([string]::IsNullOrWhiteSpace($env:QNX_SDP_ROOT)) {
    Write-Error "QNX_SDP_ROOT is not set. Set `$env:QNX_SDP_ROOT to your QNX SDP 8.0 directory."
    exit 1
}

$envBat = Join-Path $env:QNX_SDP_ROOT "qnxsdp-env.bat"
if (-not (Test-Path $envBat)) {
    Write-Error "Could not find $envBat."
    exit 1
}

cmd /c "`"$envBat`" && set" | ForEach-Object {
    if ($_ -match "^([^=]+)=(.*)$") {
        [Environment]::SetEnvironmentVariable($matches[1], $matches[2], "Process")
    }
}
Write-Host "Initialized QNX SDP 8.0 from $env:QNX_SDP_ROOT" -ForegroundColor Green
