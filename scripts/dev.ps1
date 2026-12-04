<#
.SYNOPSIS
  Rocket Web development with hot reload on this machine (no app container).

.DESCRIPTION
  Runs the backend (uvicorn --reload) and the frontend (Vite dev server) from the
  repository. Postgres and Keycloak keep running in Docker:
    docker compose up -d        (COMPOSE_PROFILES=keycloak,devdb in .env)
  Open http://localhost:<ROCKET_WEB_PORT> (default 17100). Ctrl+C stops both.

  First run: creates .venv (Python 3.11 via uv) and installs the dependencies.
#>
param([switch]$Install)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

# 1) .env -> process environment
if (-not (Test-Path .env)) { throw ".env not found (copy .env.example to .env)" }
foreach ($line in Get-Content .env) {
    if ($line -match '^\s*([A-Za-z_][A-Za-z0-9_]*)=(.*)$') {
        $v = $Matches[2].Trim(); if ($v -match '^"(.*)"$') { $v = $Matches[1] }
        [Environment]::SetEnvironmentVariable($Matches[1], $v, 'Process')
    }
}
function Get-Env($name, $default) { $v = [Environment]::GetEnvironmentVariable($name); if ([string]::IsNullOrEmpty($v)) { $default } else { $v } }

$webPort     = Get-Env 'ROCKET_WEB_PORT' '17100'
$backendPort = Get-Env 'ROCKET_WEB_BACKEND_PORT' '17104'
$kcPort      = Get-Env 'KEYCLOAK_PORT' '17101'
$pgPort      = Get-Env 'POSTGRES_DEV_PORT' '17103'
$pgUser      = Get-Env 'POSTGRES_USER' 'rocket'
$pgDb        = Get-Env 'POSTGRES_DB' 'rocket'
$pgPass      = Get-Env 'POSTGRES_PASSWORD' ''
$origin      = "http://localhost:$webPort"

# 2) Same fixed settings as the rocket-web service in docker-compose.yaml, plus host addresses
$overrides = @{
    WEBUI_NAME = 'Rocket'; WEBUI_URL = $origin; CORS_ALLOW_ORIGIN = $origin
    ENABLE_SIGNUP = 'false'; ENABLE_LOGIN_FORM = 'false'; ENABLE_OAUTH_SIGNUP = 'true'; ENABLE_API_KEY = 'true'
    OAUTH_CODE_CHALLENGE_METHOD = 'S256'
    OPENID_PROVIDER_URL = "http://localhost:$kcPort/realms/rocket/.well-known/openid-configuration"
    OPENID_REDIRECT_URI = "$origin/oauth/oidc/callback"
    VECTOR_DB = 'pgvector'
    PGVECTOR_DB_URL = "postgresql://${pgUser}:${pgPass}@127.0.0.1:$pgPort/$pgDb"
    ROCKET_ORG_BRANDING_DIR = (Join-Path $root 'org-branding')
    SCARF_NO_ANALYTICS = 'true'; DO_NOT_TRACK = 'true'; ANONYMIZED_TELEMETRY = 'false'
    PYTHONUTF8 = '1'; PYTHONIOENCODING = 'utf-8'   # Windows console encoding
    ROCKET_WEB_BACKEND_URL = "http://127.0.0.1:$backendPort"
}
foreach ($k in $overrides.Keys) { [Environment]::SetEnvironmentVariable($k, $overrides[$k], 'Process') }

# 3) Node 22 (the project supports Node <= 22). A portable copy in .tools\node22
#    (git-ignored) is downloaded and verified on first use if the system Node differs.
$node22 = Join-Path $root '.tools\node22'
$sysNode = (Get-Command node -ErrorAction SilentlyContinue) | ForEach-Object { & node --version }
if (-not ($sysNode -like 'v22.*') -and -not (Test-Path "$node22\node.exe")) {
    $v = ((Invoke-RestMethod https://nodejs.org/dist/index.json) | Where-Object { $_.version -like 'v22.*' } | Select-Object -First 1).version
    New-Item -ItemType Directory -Force (Join-Path $root '.tools') | Out-Null
    $zip = Join-Path $root ".tools\node-$v-win-x64.zip"
    Invoke-WebRequest "https://nodejs.org/dist/$v/node-$v-win-x64.zip" -OutFile $zip
    $want = (((Invoke-WebRequest "https://nodejs.org/dist/$v/SHASUMS256.txt").Content -split "`n" | Where-Object { $_ -match "node-$v-win-x64.zip" }) -split '\s+')[0]
    if ((Get-FileHash $zip -Algorithm SHA256).Hash.ToLower() -ne $want) { throw "Node download checksum mismatch" }
    Expand-Archive $zip (Join-Path $root '.tools') -Force; Remove-Item $zip
    Rename-Item (Join-Path $root ".tools\node-$v-win-x64") 'node22'
}
if (Test-Path "$node22\node.exe") { $env:Path = "$node22;$env:Path" }

# 4) Dependencies (first run, or with -Install)
$py = Join-Path $root '.venv\Scripts\python.exe'
if ($Install -or -not (Test-Path $py)) {
    uv venv .venv --python 3.11
    uv pip install --python $py torch --index-url https://download.pytorch.org/whl/cpu
    uv pip install --python $py -r backend\requirements.txt
}
if ($Install -or -not (Test-Path node_modules\.bin)) {
    $env:ONNXRUNTIME_NODE_INSTALL_CUDA = 'skip'
    npm ci --no-audit --no-fund
}

# 5) Infra must be up
$dbUp = Test-NetConnection 127.0.0.1 -Port $pgPort -InformationLevel Quiet -WarningAction SilentlyContinue
if (-not $dbUp) { throw "Postgres not reachable on 127.0.0.1:$pgPort. Run: docker compose up -d (COMPOSE_PROFILES=keycloak,devdb)" }

New-Item -ItemType Directory -Force (Join-Path $root 'backend\data') | Out-Null

# 6) Backend (auto-reload) + frontend (hot reload)
Write-Host "Rocket Web (dev): $origin   backend: 127.0.0.1:$backendPort"
$backend = Start-Process -PassThru -NoNewWindow -WorkingDirectory (Join-Path $root 'backend') -FilePath $py `
    -ArgumentList '-m', 'uvicorn', 'open_webui.main:app', '--host', '127.0.0.1', '--port', $backendPort, '--reload', '--reload-dir', 'open_webui', '--forwarded-allow-ips', '127.0.0.1'
try {
    npx vite dev
} finally {
    if ($backend -and -not $backend.HasExited) { taskkill /PID $backend.Id /T /F | Out-Null }
}