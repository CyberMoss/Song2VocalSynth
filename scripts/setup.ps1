param(
    [switch]$WithSeparation,
    [switch]$AcceptGameLicense,
    [ValidateSet("auto", "cpu", "cuda")][string]$Device = "auto"
)
$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "environment.ps1")
$Root = $ProjectRoot
$VenvPython = Join-Path $Root ".venv\Scripts\python.exe"
$LocalPython = Join-Path $Root "tools\python\python.exe"
if (-not (Test-Path -LiteralPath $LocalPython)) {
    & (Join-Path $PSScriptRoot "bootstrap_python.ps1")
}
& $LocalPython -I -c "import sys,struct,ssl,venv; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8"
if ($LASTEXITCODE -ne 0) { throw "The project-local Python runtime is incomplete or unsupported." }
if (-not (Test-Path -LiteralPath $VenvPython)) {
    Write-Host "Preparing the project environment..."
    & $LocalPython -m venv (Join-Path $Root ".venv")
    if ($LASTEXITCODE -ne 0) { throw "Failed to create the project environment." }
}
Write-Host "Preparing Midimidi. The first run needs an Internet connection..."
& $VenvPython -m pip install --disable-pip-version-check --upgrade pip wheel
if ($LASTEXITCODE -ne 0) { throw "Failed to prepare pip. Check your connection and retry start.bat." }
& $VenvPython -m pip install --disable-pip-version-check -r (Join-Path $Root "requirements.txt")
if ($LASTEXITCODE -ne 0) { throw "Failed to prepare the app. Check your connection and retry start.bat." }
& $VenvPython (Join-Path $Root "scripts\check_environment.py")
if ($LASTEXITCODE -ne 0) { throw "Environment validation failed." }
$RequirementsHash = (Get-FileHash -LiteralPath (Join-Path $Root "requirements.txt") -Algorithm SHA256).Hash
$RequirementsHash | Set-Content -LiteralPath (Join-Path $Root ".venv\midimidi-core.sha256") -Encoding Ascii
if ($WithSeparation) {
    if (-not $AcceptGameLicense) {
        Write-Host "GAME model weights use CC BY-NC-SA 4.0 (noncommercial, attribution, share-alike)."
        Write-Host "Read MODEL_TERMS.md or https://github.com/openvpi/GAME/releases/tag/v1.0.0."
        $answer = Read-Host "If your intended use complies with those terms, type ACCEPT to continue"
        if ($answer -cne "ACCEPT") { throw "Model setup cancelled." }
    }
    & $VenvPython (Join-Path $Root "scripts\install_models.py") --accept-game-license --device $Device
    if ($LASTEXITCODE -ne 0) { throw "Model setup failed. Open the app and retry from the setup panel." }
}
