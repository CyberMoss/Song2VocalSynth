$ErrorActionPreference = "Stop"
. (Join-Path $PSScriptRoot "environment.ps1")
$RuntimeTarget = Join-Path $ProjectRoot "tools\python"
$RuntimeExe = Join-Path $RuntimeTarget "python.exe"
if (Test-Path -LiteralPath $RuntimeExe) { return }
$RuntimeSpec = Get-Content -LiteralPath (Join-Path $PSScriptRoot "python_runtime.json") -Raw | ConvertFrom-Json
$RuntimeDownloads = Join-Path $ProjectCache "downloads"
New-Item -ItemType Directory -Path $RuntimeDownloads -Force | Out-Null
$RuntimeArchive = Join-Path $RuntimeDownloads "python-runtime.tar.gz"
function Test-RuntimeArchive([string]$Candidate) {
    return (Test-Path -LiteralPath $Candidate) -and
        (Get-Item -LiteralPath $Candidate).Length -eq $RuntimeSpec.size_bytes -and
        (Get-FileHash -LiteralPath $Candidate -Algorithm SHA256).Hash.ToLowerInvariant() -eq $RuntimeSpec.sha256
}
if (-not (Test-Path -LiteralPath $RuntimeArchive) -or
    (Get-FileHash -LiteralPath $RuntimeArchive -Algorithm SHA256).Hash.ToLowerInvariant() -ne $RuntimeSpec.sha256) {
    Write-Host "Preparing Python automatically (about 21 MB). Nothing is installed system-wide..."
    $RuntimePartial = $RuntimeArchive + ".part"
    for ($RuntimeAttempt = 1; $RuntimeAttempt -le 3; $RuntimeAttempt++) {
        if (Test-RuntimeArchive $RuntimePartial) { break }
        if ((Test-Path -LiteralPath $RuntimePartial) -and (Get-Item -LiteralPath $RuntimePartial).Length -ge $RuntimeSpec.size_bytes) {
            # Keep rejected data for diagnosis; never execute unverified bytes.
            Move-Item -LiteralPath $RuntimePartial -Destination ($RuntimePartial + ".rejected-" + [Guid]::NewGuid().ToString("N"))
        }
        $RuntimeSaved = if (Test-Path -LiteralPath $RuntimePartial) { (Get-Item -LiteralPath $RuntimePartial).Length } else { 0 }
        Write-Host ("Download attempt {0}/3, resuming from {1:N1} MiB..." -f $RuntimeAttempt, ($RuntimeSaved / 1MB))
        if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
            & curl.exe --http1.1 --fail --location --progress-bar --show-error --connect-timeout 30 --speed-time 45 --speed-limit 1024 --max-time 240 --continue-at - --output $RuntimePartial $RuntimeSpec.url
            $RuntimeDownloadCode = $LASTEXITCODE
            if ($RuntimeDownloadCode -eq 33 -and (Test-Path -LiteralPath $RuntimePartial)) {
                # A server that ignores Range needs one fresh request.
                Move-Item -LiteralPath $RuntimePartial -Destination ($RuntimePartial + ".no-range-" + [Guid]::NewGuid().ToString("N"))
            }
        } else {
            $ProgressPreference = "SilentlyContinue"
            try { Invoke-WebRequest -UseBasicParsing -Uri $RuntimeSpec.url -OutFile $RuntimePartial -TimeoutSec 120 }
            catch { Write-Warning "Download interrupted; retrying." }
        }
        if (Test-RuntimeArchive $RuntimePartial) { break }
    }
    if (-not (Test-RuntimeArchive $RuntimePartial)) {
        throw "Python is not completely downloaded or failed verification. Progress is kept in .cache/downloads; double-click start.bat to resume."
    }
    Move-Item -LiteralPath $RuntimePartial -Destination $RuntimeArchive -Force
}
$RuntimeStage = Join-Path $RuntimeDownloads ("python-extract-" + [Guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $RuntimeStage | Out-Null
& tar -xzf $RuntimeArchive -C $RuntimeStage
if ($LASTEXITCODE -ne 0) { throw "Could not unpack Python. Windows 10/11 with the built-in tar command is required." }
$RuntimeExtracted = Join-Path $RuntimeStage "python"
$RuntimeToolsRoot = [IO.Path]::GetFullPath((Join-Path $ProjectRoot "tools"))
if (-not ([IO.Path]::GetFullPath($RuntimeExtracted)).StartsWith($RuntimeStage + "\", [StringComparison]::OrdinalIgnoreCase) -or
    -not ([IO.Path]::GetFullPath($RuntimeTarget)).StartsWith($RuntimeToolsRoot + "\", [StringComparison]::OrdinalIgnoreCase)) {
    throw "Python runtime paths escaped their intended project directories."
}
& (Join-Path $RuntimeExtracted "python.exe") -I -c "import sys,ssl,venv,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8"
if ($LASTEXITCODE -ne 0) { throw "Downloaded Python could not start on this computer." }
New-Item -ItemType Directory -Path $RuntimeToolsRoot -Force | Out-Null
if (Test-Path -LiteralPath $RuntimeTarget) {
    $RuntimeBackup = [IO.Path]::GetFullPath($RuntimeTarget + "-incomplete-" + [Guid]::NewGuid().ToString("N"))
    if (-not $RuntimeBackup.StartsWith($RuntimeToolsRoot + "\", [StringComparison]::OrdinalIgnoreCase)) { throw "Invalid runtime backup path." }
    Move-Item -LiteralPath $RuntimeTarget -Destination $RuntimeBackup
}
Move-Item -LiteralPath $RuntimeExtracted -Destination $RuntimeTarget
Write-Host "Project-local Python is ready."
