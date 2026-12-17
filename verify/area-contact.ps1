param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if (!$Replay) {
        New-Item -ItemType Directory -Force .local | Out-Null
        node reference/area-contact.cjs
        if ($LASTEXITCODE) { throw 'React entry capture failed' }
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    $oldBackend=$env:SLINT_BACKEND
    $oldScale=$env:SLINT_SCALE_FACTOR
    try {
        $env:SLINT_BACKEND='winit-skia-software'
        $env:SLINT_SCALE_FACTOR=$null
        cargo run --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features channel-touch --bin area-contact -- .local/area-contact.json
    } finally {
        $env:SLINT_BACKEND=$oldBackend
        $env:SLINT_SCALE_FACTOR=$oldScale
    }
    if ($LASTEXITCODE) { throw 'Slint area replay failed' }
} finally {
    Pop-Location
}
