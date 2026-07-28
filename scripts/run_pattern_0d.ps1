$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    & $venvPython ".\src\runner.py" --job pattern-0d
    exit $LASTEXITCODE
}

python ".\src\runner.py" --job pattern-0d
