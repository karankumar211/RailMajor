param([switch]$Presentation, [switch]$NoBrowser, [switch]$Check)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot 'backend\.venv312\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    throw 'Missing backend\.venv312. Follow the Python 3.12 setup in railopt-ai\README.md.'
}
$options = @()
if ($Presentation) { $options += '--presentation' }
if ($NoBrowser) { $options += '--no-browser' }
if ($Check) { $options += '--check' }
Push-Location "$PSScriptRoot/backend"
try {
    & $python -E -u -m console16.start @options
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }
