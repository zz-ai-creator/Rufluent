param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if (!$Replay) {
        New-Item -ItemType Directory -Force .local | Out-Null
        node reference/swatch-entry.cjs
        if ($LASTEXITCODE) { throw 'React entry capture failed' }
    }
    node reference/swatch-entry-input.cjs
    if ($LASTEXITCODE) { throw 'Slint keyboard replay failed' }
    node reference/swatch-model.cjs
    if ($LASTEXITCODE) { throw 'Slint model transitions failed' }
} finally {
    Pop-Location
}
