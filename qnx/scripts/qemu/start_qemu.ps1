# SurgiSim-RT QNX 8.0 QEMU Launch Script (Windows PowerShell)
param(
    [string]$ImageDir = $env:QNX_QEMU_IMAGE_DIR,
    [string]$TargetHost = $(if ($env:QNX_GATEWAY_HOST) { $env:QNX_GATEWAY_HOST } else { "127.0.0.1" }),
    [int]$TargetPort = $(if ($env:QNX_GATEWAY_PORT) { [int]$env:QNX_GATEWAY_PORT } else { 9400 }),
    [int]$WaitSeconds = 45
)

$ErrorActionPreference = "Stop"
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

Write-Error "QEMU running (PID $($proc.Id)), but ${TargetHost}:${TargetPort} did not respond within ${WaitSeconds}s."
exit 1
