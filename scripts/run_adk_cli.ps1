$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$srcDir = Join-Path $root "src"
Set-Location $srcDir

function Import-DotEnvFile {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return }
    Get-Content -Path $Path | ForEach-Object {
        $line = $_.Trim()
        if (-not $line -or $line.StartsWith("#") -or -not $line.Contains("=")) { return }
        $parts = $line.Split("=", 2)
        $name = $parts[0].Trim()
        $value = $parts[1].Trim().Trim('"').Trim("'")
        if ($name -and -not [string]::IsNullOrWhiteSpace($value)) {
            Set-Item -Path "Env:$name" -Value $value
        }
    }
}

function Resolve-AdkCommand {
    $venvAdkExe = Join-Path $root ".venv\Scripts\adk.exe"
    $venvAdkCmd = Join-Path $root ".venv\Scripts\adk.cmd"
    if (Test-Path $venvAdkExe) { return $venvAdkExe }
    if (Test-Path $venvAdkCmd) { return $venvAdkCmd }
    return "adk"
}

Import-DotEnvFile -Path (Join-Path $root ".env")
if (-not $env:GOOGLE_API_KEY -and $env:MODEL_API_KEY) {
    $env:GOOGLE_API_KEY = $env:MODEL_API_KEY
}
if (-not $env:GOOGLE_API_KEY) {
    throw "Missing model key. Set GOOGLE_API_KEY or MODEL_API_KEY in .env."
}

$adk = Resolve-AdkCommand
& $adk run github_agent
