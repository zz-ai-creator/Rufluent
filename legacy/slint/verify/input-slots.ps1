param([switch]$NativeOnly,[switch]$Icons)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    $opts=@()
    if ($Icons) { $opts+='--icons' }
    if (!$NativeOnly) {
        node reference/input-slots.cjs @opts
        if ($LASTEXITCODE) { throw 'React Input slot capture failed' }
    }
    node reference/input-width.cjs @opts
    if ($LASTEXITCODE) { throw 'Input intrinsic width comparison failed' }
    python reference/input-slots.py @opts
    if ($LASTEXITCODE) { throw 'Input slot comparison failed' }
} finally { Pop-Location }
