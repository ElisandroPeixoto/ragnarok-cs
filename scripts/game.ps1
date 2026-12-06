# Runs the game and leaves the management panel (http://localhost:5173) running too.
# Starts the backend (port 8001) if needed, the panel in the background, opens the panel in the browser
# and then opens the game. Closing the game window stops everything this script started.
# Usage (from anywhere): .\scripts\game.ps1

$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent

# The local game always uses the local SQLite database and backend: clear the hosted settings that a shell used for
# the Render/Supabase deploy may still hold (e.g. DATABASE_URL set to run the production seed).
foreach ($name in "DATABASE_URL", "ADMIN_TOKEN", "RCS_API_URL") {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$backendPort = 8001
$panelPort = 5173
$panelUrl = "http://localhost:$panelPort"
$timeoutSeconds = 30

function Test-Port([int]$port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect("127.0.0.1", $port); return $true }
    catch { return $false }
    finally { $client.Close() }
}

function Wait-Port([int]$port, [string]$name, $process) {
    Write-Host "Waiting for $name on port $port..."
    for ($i = 0; $i -lt $timeoutSeconds; $i++) {
        if ($process -and $process.HasExited) { throw "$name stopped (exit code $($process.ExitCode))." }
        if (Test-Port $port) { return }
        Start-Sleep -Seconds 1
    }
    throw "$name did not answer on port $port within $timeoutSeconds seconds."
}

# Uses the project's .venv when it exists, otherwise python from PATH.
$venvPython = Join-Path $root ".venv\Scripts\python.exe"
$python = if (Test-Path $venvPython) { $venvPython } else { "python" }
$panelDir = Join-Path $root "management"

$backend = $null
$panel = $null
try {
    if (Test-Port $backendPort) {
        Write-Host "Backend already running on port $backendPort."
    } else {
        # The apps use imports relative to their own folder, so each one starts inside it.
        $backend = Start-Process $python -ArgumentList "main.py" -WorkingDirectory (Join-Path $root "backend") -PassThru
        Wait-Port $backendPort "The backend" $backend
    }

    if (Test-Port $panelPort) {
        Write-Host "Management panel already running on port $panelPort."
    } else {
        if (-not (Test-Path (Join-Path $panelDir "node_modules"))) {
            Write-Host "First run: installing the panel dependencies..."
            Push-Location $panelDir
            try {
                npm install
                if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
            } finally {
                Pop-Location
            }
        }
        $panel = Start-Process "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory $panelDir -WindowStyle Hidden -PassThru
        Wait-Port $panelPort "The management panel" $panel
    }
    Write-Host "Management panel at $panelUrl"
    Start-Process $panelUrl

    Write-Host "Starting the game..."
    Push-Location (Join-Path $root "frontend")
    try {
        & $python main.py
    } finally {
        Pop-Location
    }
} finally {
    foreach ($p in @($panel, $backend)) {
        if ($p -and -not $p.HasExited) {
            Write-Host "Stopping process $($p.Id)..."
            taskkill /PID $p.Id /T /F | Out-Null
        }
    }
}
