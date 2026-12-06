# Runs only the game: starts the backend (port 8001), waits until it answers, then opens the frontend.
# Closing the game window also stops the backend (if this script started it).
# Usage (from anywhere): .\scripts\application.ps1

$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent

# The local game always uses the local SQLite database and backend: clear the hosted settings that a shell used for
# the Render/Supabase deploy may still hold (e.g. DATABASE_URL set to run the production seed).
foreach ($name in "DATABASE_URL", "ADMIN_TOKEN", "RCS_API_URL") {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$backendPort = 8001
$timeoutSeconds = 30

function Test-Port([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect("127.0.0.1", $port); return $true }
    catch { return $false }
    finally { $client.Close() }
}

# Uses the project's .venv when it exists, otherwise python from PATH.
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }

$backend = $null
try {
    if (Test-Port $backendPort) {
        Write-Host "Backend already running on port $backendPort."
    } else {
        # The apps use imports relative to their own folder, so each one starts inside it.
        $backend = Start-Process $python -ArgumentList "main.py" -WorkingDirectory (Join-Path $root "backend") -PassThru
        Write-Host "Waiting for the backend on port $backendPort..."
        $ready = $false
        for ($i = 0; $i -lt $timeoutSeconds -and -not $ready; $i++) {
            if ($backend.HasExited) { throw "The backend stopped (exit code $($backend.ExitCode)). Check its window for the error." }
            if (Test-Port $backendPort) { $ready = $true } else { Start-Sleep -Seconds 1 }
        }
        if (-not $ready) { throw "The backend did not answer on port $backendPort within $timeoutSeconds seconds." }
    }

    Write-Host "Backend ready. Starting the frontend..."
    Push-Location (Join-Path $root "frontend")
    try {
        & $python main.py
    } finally {
        Pop-Location
    }
} finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Stopping the backend..."
        taskkill /PID $backend.Id /T /F | Out-Null
    }
}
