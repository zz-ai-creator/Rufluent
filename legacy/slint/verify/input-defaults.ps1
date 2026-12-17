param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    node tools/provider.cjs gallery/only-input-defaults.slint.in --check
    if ($LASTEXITCODE) { throw 'Stale provider generated files' }
    if (!$NativeOnly) {
        node reference/input-defaults.cjs
        if ($LASTEXITCODE) { throw 'React input defaults capture failed' }
    }
    python reference/input-defaults.py
    if ($LASTEXITCODE) { throw 'Input defaults comparison failed' }
} finally { Pop-Location }
