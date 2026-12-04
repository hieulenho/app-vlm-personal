[CmdletBinding()]
param(
    [switch]$WithQwen,
    [switch]$CheckOnly
)

$ErrorActionPreference = 'Stop'
$repo = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
Set-Location $repo

function Require-Command([string]$Name) {
    if (-not (Get-Command $Name -ErrorAction SilentlyContinue)) {
        throw "Required command '$Name' was not found. Install Docker Desktop in Linux container mode."
    }
}

Require-Command 'docker'
$null = docker info 2>&1
if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is not running or the daemon is unavailable.' }

$envFile = Join-Path $repo '.env.local'
$example = Join-Path $repo '.env.local.example'
if (-not (Test-Path $envFile)) {
    Copy-Item $example $envFile
    Write-Host "Created .env.local from .env.local.example; review device/model settings."
}

if ($CheckOnly) {
    docker compose --env-file $envFile -f deploy/docker-compose.local.yml config --quiet
    if ($LASTEXITCODE -ne 0) { throw 'Local Compose configuration is invalid.' }
    Write-Host 'Local demo Compose configuration is valid.'
    exit 0
}

$profiles = @()
if ($WithQwen) { $profiles = @('--profile', 'qwen') }
$args = @('--env-file', $envFile, '-f', 'deploy/docker-compose.local.yml') + $profiles + @('up', '-d', '--build')
& docker compose @args
if ($LASTEXITCODE -ne 0) { throw 'Local demo startup failed. Inspect: docker compose --env-file .env.local -f deploy/docker-compose.local.yml logs' }

$port = if ($env:INFERENCE_PORT) { $env:INFERENCE_PORT } else { '8000' }
$webPort = if ($env:WEB_PORT) { $env:WEB_PORT } else { '18080' }
$deadline = (Get-Date).AddMinutes(5)
$ready = $false
while ((Get-Date) -lt $deadline) {
    try {
        $response = Invoke-RestMethod "http://127.0.0.1:$port/api/v1/ready" -TimeoutSec 3
        if ($response.status -in @('ready', 'degraded')) { $ready = $true; Write-Host "Gateway readiness: $($response.status)"; break }
    } catch { }
    Start-Sleep -Seconds 3
}
if (-not $ready) { throw "Gateway did not become ready. Inspect: docker compose --env-file .env.local -f deploy/docker-compose.local.yml logs" }

Write-Host "Local demo URL: http://127.0.0.1:$webPort"
Write-Host 'Open the URL, choose screen sharing, and select a display/window.'
if (-not $WithQwen) { Write-Host 'Qwen profile is disabled; YOLO/tracking remain available and semantic status is degraded.' }
