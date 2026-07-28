$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

$venvPython = Join-Path $root ".venv\Scripts\python.exe"
if (Test-Path $venvPython) {
    & $venvPython ".\src\adk_trigger.py"
    exit $LASTEXITCODE
}

python ".\src\adk_trigger.py"
