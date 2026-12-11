# SurgiSim-RT QNX 8.0 QEMU Stop Script (Windows PowerShell)
param(
    [string]$PidFile = $(if ($env:QNX_QEMU_PID_FILE) { $env:QNX_QEMU_PID_FILE } elseif ($env:QNX_QEMU_IMAGE_DIR) { Join-Path $env:QNX_QEMU_IMAGE_DIR "surgisim_qemu.pid" } else { "" })
)

$ErrorActionPreference = "Stop"
if (-not $PidFile -or -not (Test-Path $PidFile)) {
    Write-Error "QEMU PID file not found."
    exit 1
}

$pidVal = [int](Get-Content $PidFile -Raw).Trim()
Stop-Process -Id $pidVal -Force -ErrorAction SilentlyContinue
Remove-Item -Force -ErrorAction SilentlyContinue $PidFile
Write-Output "Stopped QEMU PID $pidVal."
