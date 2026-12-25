# Runs only the game: starts the backend (port 8001) and the game's dev server (port 5174), waits until they answer
# and opens the game in the browser. Ctrl+C stops what this script started.
# Usage (from anywhere): .\scripts\application.ps1

$ErrorActionPreference = "Stop"

$root = Split-Path $PSScriptRoot -Parent

# The local game always uses the local SQLite database and backend: clear the hosted settings that a shell used for
# the Render/Supabase deploy may still hold (e.g. DATABASE_URL set to run the production seed).
foreach ($name in "DATABASE_URL", "ADMIN_PASSWORD") {
    Remove-Item "Env:$name" -ErrorAction SilentlyContinue
}
$backendPort = 8001
$gamePort = 5174
$gameUrl = "http://localhost:$gamePort"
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
$gameDir = Join-Path $root "frontend"

$backend = $null
$game = $null
try {
    if (Test-Port $backendPort) {
        Write-Host "Backend already running on port $backendPort."
    } else {
        # The backend uses imports relative to its own folder, so it starts inside it.
        $backend = Start-Process $python -ArgumentList "main.py" -WorkingDirectory (Join-Path $root "backend") -PassThru
        Wait-Port $backendPort "The backend" $backend
    }

    if (Test-Port $gamePort) {
        Write-Host "Game already running on port $gamePort."
    } else {
        if (-not (Test-Path (Join-Path $gameDir "node_modules"))) {
            Write-Host "First run: installing the game's dependencies..."
            Push-Location $gameDir
            try {
                npm install
                if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
            } finally {
                Pop-Location
            }
        }
        $game = Start-Process "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory $gameDir -WindowStyle Hidden -PassThru
        Wait-Port $gamePort "The game" $game
    }

    Write-Host "Game at $gameUrl (Ctrl+C to stop)"
    Start-Process $gameUrl
    while ($true) {
        if ($game -and $game.HasExited) { break }
        if ($backend -and $backend.HasExited) { break }
        Start-Sleep -Seconds 1
    }
} finally {
    foreach ($p in @($game, $backend)) {
        if ($p -and -not $p.HasExited) {
            Write-Host "Stopping process $($p.Id)..."
            taskkill /PID $p.Id /T /F | Out-Null
        }
    }
}
