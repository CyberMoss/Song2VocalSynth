$ProjectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ProjectCache = Join-Path $ProjectRoot ".cache"
$ProjectCacheLocations = @{
    PIP_CACHE_DIR = "pip"
    HF_HOME = "huggingface"
    HF_HUB_CACHE = "huggingface\hub"
    HF_XET_CACHE = "huggingface\xet"
    TORCH_HOME = "torch"
    NUMBA_CACHE_DIR = "numba"
    XDG_CACHE_HOME = "."
    MPLCONFIGDIR = "matplotlib"
    TORCHINDUCTOR_CACHE_DIR = "torchinductor"
    CUDA_CACHE_PATH = "cuda"
    TRITON_CACHE_DIR = "triton"
    npm_config_cache = "npm"
    TEMP = "tmp"
    TMP = "tmp"
    TMPDIR = "tmp"
}
foreach ($ProjectSetting in $ProjectCacheLocations.GetEnumerator()) {
    $ProjectCachePath = [IO.Path]::GetFullPath((Join-Path $ProjectCache $ProjectSetting.Value))
    New-Item -ItemType Directory -Path $ProjectCachePath -Force | Out-Null
    [Environment]::SetEnvironmentVariable($ProjectSetting.Key, $ProjectCachePath, "Process")
}
$env:PYTHONNOUSERSITE = "1"
$env:PYTHONUTF8 = "1"
$env:PIP_REQUIRE_VIRTUALENV = "true"
