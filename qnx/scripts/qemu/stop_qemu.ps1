# SurgiSim-RT QNX 8.0 QEMU Stop Script (Windows PowerShell)
param(
    [string]$PidFile = $(if ($env:QNX_QEMU_PID_FILE) { $env:QNX_QEMU_PID_FILE } elseif ($env:QNX_QEMU_IMAGE_DIR) { Join-Path $env:QNX_QEMU_IMAGE_DIR "surgisim_qemu.pid" } else { "" })
)

$ErrorActionPreference = "Stop"

function Stop-ProcessTree {
    param([int]$RootPid)
    $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$RootPid" -ErrorAction SilentlyContinue
    foreach ($c in $children) {
        Stop-ProcessTree -RootPid ([int]$c.ProcessId)
    }
    Stop-Process -Id $RootPid -Force -ErrorAction SilentlyContinue
}

if (-not $PidFile -or -not (Test-Path $PidFile)) {
    Write-Error "QEMU PID file not found."
    exit 1
}

$pidVal = [int](Get-Content $PidFile -Raw).Trim()
Stop-ProcessTree -RootPid $pidVal
Remove-Item -Force -ErrorAction SilentlyContinue $pidFile
Write-Output "Stopped QEMU process tree rooted at PID $pidVal."
