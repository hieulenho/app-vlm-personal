[CmdletBinding()]
param(
    [switch]$Lan,
    [int]$Port = 18080,
    [string]$InstallDir = "$env:LOCALAPPDATA\objectdetection-vlm",
    [string]$CaptureDevice = "",
    [switch]$SkipPull,
    [switch]$Uninstall
)
$ErrorActionPreference = 'Stop'

$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
    $candidate = 'E:\Docker\Docker\resources\bin\docker.exe'
    if (Test-Path $candidate) { $docker = Get-Item $candidate } else { throw 'Docker CLI not found. Install Docker Desktop and start Linux containers.' }
}
$dockerExe = $docker.Source
& $dockerExe info *> $null
if ($LASTEXITCODE -ne 0) { throw 'Docker Desktop is not running. Start it and run this installer again.' }

New-Item -ItemType Directory -Force -Path $InstallDir | Out-Null
$composeSource = Join-Path $PSScriptRoot 'compose.windows.yml'
$envSource = Join-Path $PSScriptRoot '..\.env.example'
if (-not (Test-Path $composeSource)) { throw "Missing compose.windows.yml beside installer." }
Copy-Item $composeSource (Join-Path $InstallDir 'compose.yml') -Force
if (-not (Test-Path (Join-Path $InstallDir '.env'))) {
    Copy-Item $envSource (Join-Path $InstallDir '.env') -Force
}

$envFile = Join-Path $InstallDir '.env'
$envText = Get-Content $envFile -Raw
$envText = $envText -replace '(?m)^VLM_PORT=.*$', "VLM_PORT=$Port"
$envText = $envText -replace '(?m)^VLM_BIND_ADDRESS=.*$', "VLM_BIND_ADDRESS=$(if ($Lan) {'0.0.0.0'} else {'127.0.0.1'})"
if ($CaptureDevice) { $envText = $envText -replace '(?m)^VLM_CAPTURE_SOURCE=.*$', "VLM_CAPTURE_SOURCE=http://host.docker.internal:18090/stream.mjpg" }
Set-Content $envFile $envText -Encoding utf8

New-Item -ItemType Directory -Force -Path (Join-Path $InstallDir 'models\yolo'), (Join-Path $InstallDir 'models\hub') | Out-Null
Push-Location $InstallDir
try {
    if (-not $SkipPull) { & $dockerExe compose --env-file .env -f compose.yml pull }
    & $dockerExe compose --env-file .env -f compose.yml up -d
    if ($LASTEXITCODE -ne 0) { throw 'docker compose up failed.' }
} finally { Pop-Location }
Write-Host "ObjectDetection VLM is running at http://localhost:$Port"
if ($Lan) { Write-Host 'LAN mode enabled: open http://<IP-of-this-machine>:'$Port' from Laptop A.' }
Write-Host "Install directory: $InstallDir"
