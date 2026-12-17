param([switch]$Replay,[switch]$Pointer,[switch]$Touch)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if($Touch -and $Pointer){throw 'Select one input method'}
    $flags=@(if($Pointer){'--pointer'}elseif($Touch){'--touch'})
    if (!$Replay) {
        New-Item -ItemType Directory -Force .local | Out-Null
        node reference/channel-steps.cjs @flags
        if ($LASTEXITCODE) { throw 'React entry capture failed' }
    }
    if($Touch){
        python -I tools/windows-lcd.py
        if($LASTEXITCODE){throw 'Backend preparation failed'}
        $oldBackend=$env:SLINT_BACKEND
        $oldScale=$env:SLINT_SCALE_FACTOR
        try {
            $env:SLINT_BACKEND='winit-skia-software'
            $env:SLINT_SCALE_FACTOR=$null
            cargo run --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --features channel-touch --bin channel-touch -- .local/channel-steps/touch.json
        } finally {
            $env:SLINT_BACKEND=$oldBackend
            $env:SLINT_SCALE_FACTOR=$oldScale
        }
    }else{
        node reference/channel-steps-input.cjs @flags
    }
    if ($LASTEXITCODE) { throw 'Slint channel replay failed' }
} finally {
    Pop-Location
}
