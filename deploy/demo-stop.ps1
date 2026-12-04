[CmdletBinding()]
param([switch]$RemoveVolumes)
$ErrorActionPreference = 'Stop'
Set-Location (Resolve-Path (Join-Path $PSScriptRoot '..'))
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw 'Docker CLI is required.' }
$args = @('--env-file', '.env.local', '-f', 'deploy/docker-compose.local.yml', 'down')
if ($RemoveVolumes) { $args += '--volumes' }
& docker compose @args
if ($LASTEXITCODE -ne 0) { throw 'Failed to stop local demo.' }
