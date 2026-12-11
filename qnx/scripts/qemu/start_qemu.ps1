# SurgiSim-RT QNX 8.0 QEMU Launch Script (Windows PowerShell)
param(
    [string]$ImageDir = $env:QNX_QEMU_IMAGE_DIR,
    [string]$TargetHost = $(if ($env:QNX_GATEWAY_HOST) { $env:QNX_GATEWAY_HOST } else { "127.0.0.1" }),
    [int]$TargetPort = $(if ($env:QNX_GATEWAY_PORT) { [int]$env:QNX_GATEWAY_PORT } else { 9400 }),
    [int]$WaitSeconds = 45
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

if (-not $ImageDir -or -not (Test-Path $ImageDir)) {
    Write-Error "QNX_QEMU_IMAGE_DIR is missing or does not exist."
    exit 1
}
if (-not (Get-Command mkqnximage -ErrorAction SilentlyContinue)) {
    Write-Error "mkqnximage not found on PATH. Configure QNX SDP 8.0 environment first."
    exit 1
}

$pidFile = Join-Path $ImageDir "surgisim_qemu.pid"
$logFile = Join-Path $ImageDir "surgisim_qemu.log"
$proc = Start-Process -FilePath "mkqnximage" -ArgumentList "--run" -WorkingDirectory $ImageDir -RedirectStandardOutput $logFile -PassThru
$proc.Id | Out-File -FilePath $pidFile -Encoding ascii

for ($i = 0; $i -lt $WaitSeconds; $i++) {
    if ($proc.HasExited) {
        Remove-Item -Force -ErrorAction SilentlyContinue $pidFile
        Write-Error "QEMU exited prematurely with code $($proc.ExitCode)."
        exit 1
    }
    try {
        $client = New-Object System.Net.Sockets.TcpClient
        $client.Connect($TargetHost, $TargetPort)
        $client.Close()
        Write-Output "QNX QEMU target reachable at ${TargetHost}:${TargetPort} (PID $($proc.Id))."
        exit 0
    } catch {
        Start-Sleep -Seconds 1
    }
}

Stop-ProcessTree -RootPid $proc.Id
Remove-Item -Force -ErrorAction SilentlyContinue $pidFile
Write-Error "QEMU did not respond within ${WaitSeconds}s; terminated launched process tree ($($proc.Id)) and cleaned PID file."
exit 1
