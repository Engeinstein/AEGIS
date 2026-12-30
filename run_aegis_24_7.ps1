# AEGIS 24/7 Windows Daemon & Crash Recovery Loop
# This script runs the AEGIS terminal in an infinite background loop.
# It captures outputs into rolling log files and automatically recovers the server if it crashes.

# Ensure logs directory exists
$LogsDir = Join-Path $PSScriptRoot "logs"
if (-not (Test-Path $LogsDir)) {
    New-Item -ItemType Directory -Path $LogsDir | Out-Null
}

$LogFile = Join-Path $LogsDir "server_stdout.log"
$ErrFile = Join-Path $LogsDir "server_stderr.log"

Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "             AEGIS MULTI-AGENT TERMINAL BACKGROUND DAEMON" -ForegroundColor Cyan
Write-Host "======================================================================" -ForegroundColor Cyan
Write-Host "[*] Root Directory: $PSScriptRoot" -ForegroundColor Yellow
Write-Host "[*] Logging stdout to: $LogFile" -ForegroundColor Yellow
Write-Host "[*] Logging stderr to: $ErrFile" -ForegroundColor Yellow
Write-Host "[*] Starting server loop... Press Ctrl+C to terminate." -ForegroundColor Green

# How to Register as a permanent Windows Service:
# 1. Open PowerShell as Administrator.
# 2. Run the following command:
#    Register-ScheduledTask -TaskName "AEGIS_24_7_Service" -Trigger (New-ScheduledTaskTrigger -AtStartup) -Action (New-ScheduledTaskAction -Execute "PowerShell.exe" -Argument "-NoProfile -WindowStyle Hidden -File '$PSScriptRoot\run_aegis_24_7.ps1'") -User "NT AUTHORITY\SYSTEM" -Force
# 3. This registers AEGIS to boot automatically in the background as soon as your Windows machine boots, even before anyone logs in!

while ($true) {
    $Timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "[$Timestamp] [Service] Booting AEGIS Terminal Server..." | Out-File $LogFile -Append
    
    # Run uvicorn and pipe outputs to logs
    try {
        & python -m uvicorn aegis.api.app:app --host 0.0.0.0 --port 8000 2>> $ErrFile 1>> $LogFile
    }
    catch {
        $ExcTimestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        "[$ExcTimestamp] [Service] Failed to execute Python: $_" | Out-File $ErrFile -Append
    }

    $CrashTimestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    "[$CrashTimestamp] [Service] Server exited or crashed! Restarting in 5 seconds..." | Out-File $ErrFile -Append
    Write-Host "[$CrashTimestamp] Warning: Server exited! Restarting in 5 seconds..." -ForegroundColor Red
    Start-Sleep -Seconds 5
}
