param([string]$Python = 'python')
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$root = $PSScriptRoot
$vendor = Join-Path $root 'vendor'
$archive = Join-Path $vendor 'ffmpeg-lgpl.zip'
$expected = '441c458996fa90035b55f2e5f279753daa86e18c3fae6f8ce1441890ca7992ad'
$url = 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-n8.1-latest-win64-lgpl-8.1.zip'
New-Item -ItemType Directory -Force -Path $vendor | Out-Null
if (-not (Test-Path -LiteralPath $archive)) {
    Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $archive -TimeoutSec 600
}
$actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash.ToLowerInvariant()
if ($actual -ne $expected) { throw "FFmpeg archive mismatch ($actual). Do not rebuild with an unreviewed dependency; obtain the pinned archive." }
$extracted = Join-Path $vendor 'ffmpeg-lgpl'
if (-not (Test-Path -LiteralPath $extracted)) { Expand-Archive -LiteralPath $archive -DestinationPath $extracted }
$ffmpeg = Get-ChildItem -LiteralPath $extracted -Filter ffmpeg.exe -Recurse | Select-Object -First 1
if (-not $ffmpeg) { throw 'FFmpeg executable was not present in archive' }
$versionText = (& $ffmpeg.FullName -version 2>&1 | Out-String)
if ($versionText -match '--enable-gpl|--enable-nonfree') { throw 'Expected LGPL redistribution build; unexpected GPL/nonfree features found.' }
$venvPython = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    & $Python -m venv (Join-Path $root '.venv')
    if ($LASTEXITCODE -ne 0) { throw 'Cannot create build virtualenv' }
    & $venvPython -m pip install pyinstaller==6.16.0
    if ($LASTEXITCODE -ne 0) { throw 'Cannot install build-only PyInstaller' }
}
$dist = Join-Path $root 'dist'
$build = Join-Path $root 'build'
$licenseDir = Join-Path $vendor 'licenses'
New-Item -ItemType Directory -Force -Path $licenseDir | Out-Null
foreach ($licenseName in @('COPYING.GPLv3', 'COPYING.LGPLv3')) {
    $licensePath = Join-Path $vendor $licenseName
    if (-not (Test-Path -LiteralPath $licensePath)) {
        Invoke-WebRequest -UseBasicParsing -Uri ('https://raw.githubusercontent.com/FFmpeg/FFmpeg/92611900bb/'+$licenseName) -OutFile $licensePath -TimeoutSec 30
    }
    Copy-Item -LiteralPath $licensePath -Destination (Join-Path $licenseDir $licenseName)
}
$pythonLicense = (& $venvPython -c "import sys; from pathlib import Path; print(Path(sys.base_prefix)/'LICENSE.txt')").Trim()
Copy-Item -LiteralPath $pythonLicense -Destination (Join-Path $licenseDir 'Python-LICENSE.txt')
Copy-Item -LiteralPath (Join-Path $root 'THIRD-PARTY-NOTICES.txt') -Destination $licenseDir
& $venvPython -m PyInstaller --noconfirm --onefile --console --name CaptureBridge --distpath $dist --workpath $build --specpath $build --add-binary ($ffmpeg.FullName + ';.') --add-data ($licenseDir + ';licenses') (Join-Path $root 'capture_bridge.py')
if ($LASTEXITCODE -ne 0) { throw 'CaptureBridge build failed' }
$exe = Join-Path $dist 'CaptureBridge.exe'
$licenseRoot = Get-ChildItem -LiteralPath $extracted -Directory | Select-Object -First 1
$upstreamLicense = Get-ChildItem -LiteralPath $extracted -File -Recurse | Where-Object { $_.Name -match '^LICENSE|^COPYING' } | Select-Object -First 1
if ($upstreamLicense) { Copy-Item -LiteralPath $upstreamLicense.FullName -Destination (Join-Path $dist 'FFmpeg-LICENSE.txt') }
$metadata = [ordered]@{
    version='2026.10.27.1'
    executable='CaptureBridge.exe'
    sha256=(Get-FileHash -LiteralPath $exe -Algorithm SHA256).Hash.ToLowerInvariant()
    bytes=(Get-Item -LiteralPath $exe).Length
    ffmpeg=[ordered]@{
        archive_url=$url
        archive_sha256=$expected
        executable_sha256=(Get-FileHash -LiteralPath $ffmpeg.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
        version=$versionText.Trim()
        source='https://github.com/BtbN/FFmpeg-Builds'
        license='LGPL build; see FFmpeg-LICENSE.txt and upstream notices'
    }
}
$metadata | ConvertTo-Json -Depth 5 | Set-Content -LiteralPath (Join-Path $dist 'bridge-build.json') -Encoding UTF8
Copy-Item -LiteralPath (Join-Path $root 'README.md') -Destination (Join-Path $dist 'CaptureBridge-README.md')
Copy-Item -LiteralPath (Join-Path $root 'THIRD-PARTY-NOTICES.txt') -Destination $dist
Write-Output ($metadata | ConvertTo-Json -Depth 5)
