$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    & $venvPython ".\src\github_agent\runner.py" --job branch-analysis
    exit $LASTEXITCODE
}

python ".\src\github_agent\runner.py" --job branch-analysis
