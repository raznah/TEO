param([string]$Version = 'v0.1.0-alpha.1')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $envPath = Join-Path $env:USERPROFILE 'TEO-Build\venv'
    $python = Join-Path $envPath 'Scripts\python.exe'
    if (!(Test-Path $python)) {
        & .\.venv\Scripts\python.exe -m venv $envPath
        if ($LASTEXITCODE) { throw 'Build environment creation failed' }
    }
    & $python -m pip install -r desktop\requirements.txt
    if ($LASTEXITCODE) { throw 'Build dependency installation failed' }
    & $python -m desktop.build $Version
    if ($LASTEXITCODE) { throw 'TEO build failed' }
} finally {
    Pop-Location
}
