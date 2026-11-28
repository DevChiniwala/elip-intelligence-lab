$ErrorActionPreference = 'Stop'
if (Test-Path -LiteralPath 'D:\OpenSource\Enter-OpenSource.ps1') { . 'D:\OpenSource\Enter-OpenSource.ps1' }
$projectRoot = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..'))
Set-Location -LiteralPath $projectRoot
py -3.12 -m venv .venv
& "$projectRoot\.venv\Scripts\python.exe" -m pip install -e 'services/api[dev]' -c 'services/api/requirements.lock'
Set-Location -LiteralPath (Join-Path $projectRoot 'services/api')
& "$projectRoot\.venv\Scripts\alembic.exe" upgrade head
& "$projectRoot\.venv\Scripts\python.exe" -m app.seed
Set-Location -LiteralPath (Join-Path $projectRoot 'apps/web')
npm.cmd ci --no-audit --no-fund
Write-Host 'Ready. Start API and web in separate terminals using the README commands.'
