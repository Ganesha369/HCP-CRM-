param(
    [int]$BackendPort = 8000,
    [int]$FrontendPort = 5173
)

$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
$Backend = Join-Path $Root "backend"
$Frontend = Join-Path $Root "frontend"
$BackendLogDir = Join-Path $Backend "logs"
$FrontendLogDir = Join-Path $Frontend "logs"

New-Item -ItemType Directory -Force -Path $BackendLogDir, $FrontendLogDir | Out-Null

function Stop-Port {
    param([int]$Port)

    $connections = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    if (-not $connections) {
        Write-Host "Port $Port is free"
        return
    }

    $processIds = $connections | Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($processId in $processIds) {
        Write-Host "Stopping PID $processId on port $Port"
        Stop-Process -Id $processId -Force -ErrorAction SilentlyContinue
    }
}

function Test-Env {
    $backendEnv = Join-Path $Backend ".env"
    $frontendEnv = Join-Path $Frontend ".env"

    if (-not (Test-Path $backendEnv)) {
        throw "Missing backend/.env"
    }
    if (-not (Select-String -Path $backendEnv -Pattern "^\s*GROQ_API_KEY\s*=\s*.+" -Quiet)) {
        throw "Missing or empty GROQ_API_KEY in backend/.env"
    }
    if (-not (Test-Path $frontendEnv)) {
        throw "Missing frontend/.env"
    }

    Write-Host "Environment audit passed"
}

function Test-Dependencies {
    Push-Location $Frontend
    try {
        node -e "JSON.parse(require('fs').readFileSync('package.json','utf8')); console.log('package.json OK')"
        npm ls --depth=0 | Out-Host
    }
    finally {
        Pop-Location
    }

    Push-Location $Backend
    try {
        $python = if (Test-Path ".venv\Scripts\python.exe") { ".venv\Scripts\python.exe" } else { "python" }
        & $python -m pip check
        & $python -c "import fastapi, uvicorn, sqlalchemy, pydantic, dotenv, groq, langgraph, langchain_core, langchain_groq; print('backend imports OK')"
    }
    finally {
        Pop-Location
    }
}

function Start-Backend {
    $python = if (Test-Path (Join-Path $Backend ".venv\Scripts\python.exe")) {
        Join-Path $Backend ".venv\Scripts\python.exe"
    } else {
        "python"
    }

    $stdout = Join-Path $BackendLogDir "backend.out.log"
    $stderr = Join-Path $BackendLogDir "backend.err.log"
    Remove-Item -Force $stdout, $stderr -ErrorAction SilentlyContinue

    Start-Process -FilePath $python `
        -ArgumentList @("-m", "uvicorn", "app.main:app", "--reload", "--host", "127.0.0.1", "--port", "$BackendPort") `
        -WorkingDirectory $Backend `
        -WindowStyle Hidden `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr | Out-Null
}

function Start-Frontend {
    $stdout = Join-Path $FrontendLogDir "frontend.out.log"
    $stderr = Join-Path $FrontendLogDir "frontend.err.log"
    Remove-Item -Force $stdout, $stderr -ErrorAction SilentlyContinue

    Start-Process -FilePath "npm.cmd" `
        -ArgumentList @("run", "dev") `
        -WorkingDirectory $Frontend `
        -WindowStyle Hidden `
        -RedirectStandardOutput $stdout `
        -RedirectStandardError $stderr | Out-Null
}

function Wait-Url {
    param([string]$Url, [string]$Name)

    for ($attempt = 1; $attempt -le 20; $attempt++) {
        try {
            Invoke-WebRequest -UseBasicParsing $Url -TimeoutSec 3 | Out-Null
            Write-Host "$Name is healthy: $Url"
            return
        }
        catch {
            Start-Sleep -Seconds 1
        }
    }

    throw "$Name failed to start: $Url"
}

Stop-Port $FrontendPort
Stop-Port $BackendPort
Start-Sleep -Seconds 2

Test-Env
Test-Dependencies

Start-Backend
Start-Frontend

Wait-Url "http://127.0.0.1:$BackendPort/api/health" "Backend"
Wait-Url "http://127.0.0.1:$FrontendPort" "Frontend"

Write-Host ""
Write-Host "HCP CRM is running"
Write-Host "Frontend: http://127.0.0.1:$FrontendPort"
Write-Host "Backend:  http://127.0.0.1:$BackendPort"
Write-Host "API docs: http://127.0.0.1:$BackendPort/docs"
