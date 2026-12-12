$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "environment.ps1")
$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$ReadyMarker = Join-Path $Root ".venv\midimidi-core.sha256"
$RequirementsHash = (Get-FileHash -LiteralPath (Join-Path $Root "requirements.txt") -Algorithm SHA256).Hash
$CoreReady = (Test-Path -LiteralPath $Python) -and (Test-Path -LiteralPath $ReadyMarker)
if ($CoreReady) { $CoreReady = (Get-Content -LiteralPath $ReadyMarker -Raw).Trim() -eq $RequirementsHash }

if (-not $CoreReady -and (Test-Path -LiteralPath $Python)) {
    # An existing local installation may predate the marker or have changed line endings.
    & $Python (Join-Path $PSScriptRoot "check_environment.py") --reuse-core | Out-Null
    if ($LASTEXITCODE -eq 0) {
        $RequirementsHash | Set-Content -LiteralPath $ReadyMarker -Encoding Ascii
        $CoreReady = $true
    }
}

if (-not $CoreReady) {
    Write-Host "Preparing the app. Model setup will appear in your browser."
    & (Join-Path $PSScriptRoot "setup.ps1")
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}

Set-Location -LiteralPath $Root
& $Python -m app.launcher
exit $LASTEXITCODE
