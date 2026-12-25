# Runs the management panel (http://localhost:5173). Starts the backend (port 8001) if it is not running yet,
# runs "npm install" the first time and opens the browser. Closing this script stops what it started.
# Usage (from anywhere): .\scripts\management.ps1

$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent

# The local game always uses the local SQLite database and backend: clear the hosted settings that a shell used for
# the Render/Supabase deploy may still hold (e.g. DATABASE_URL set to run the production seed).
foreach ($name in "DATABASE_URL", "ADMIN_PASSWORD", "RCS_API_URL") {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$backendPort = 8001
$panelUrl = "http://localhost:5173"
$timeoutSeconds = 30

function Test-Port([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect("127.0.0.1", $port); return $true }
    catch { return $false }
    finally { $client.Close() }
}

$backend = $null
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }
$panelDir = Join-Path $root "management"

try {
    if (Test-Port $backendPort) {
        Write-Host "Backend already running on port $backendPort."
    } else {
        # The backend uses imports relative to its own folder, so it starts inside it.
        $backend = Start-Process $python -ArgumentList "main.py" -WorkingDirectory (Join-Path $root "backend") -PassThru
        Write-Host "Waiting for the backend on port $backendPort..."
        $ready = $false
        for ($i = 0; $i -lt $timeoutSeconds -and -not $ready; $i++) {
            if ($backend.HasExited) { throw "The backend stopped (exit code $($backend.ExitCode)). Check its window for the error." }
            if (Test-Port $backendPort) { $ready = $true } else { Start-Sleep -Seconds 1 }
        }
        if (-not $ready) { throw "The backend did not answer on port $backendPort within $timeoutSeconds seconds." }
    }

    Push-Location $panelDir
    try {
        if (-not (Test-Path "node_modules")) {
            Write-Host "First run: installing the panel dependencies..."
            npm install
            if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
        }
        Write-Host "Opening the panel at $panelUrl (Ctrl+C to stop)..."
        Start-Job { Start-Sleep -Seconds 3; Start-Process $using:panelUrl } | Out-Null
        npm run dev
    } finally {
        Pop-Location
    }
} finally {
    if ($backend -and -not $backend.HasExited) {
        Write-Host "Stopping the backend..."
        taskkill /PID $backend.Id /T /F | Out-Null
    }
}
