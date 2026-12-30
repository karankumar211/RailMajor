$ErrorActionPreference = 'Stop'
Push-Location "$PSScriptRoot/frontend"
try {
    npm.cmd run build
    if ($LASTEXITCODE) { throw 'Build failed' }
    Set-Location "$PSScriptRoot/backend"
    & .\.venv312\Scripts\python.exe -m console16.launch
    if ($LASTEXITCODE) { throw 'Console stopped with an error' }
} finally { Pop-Location }
