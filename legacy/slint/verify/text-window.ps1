param([switch]$Replay, [string]$Executable)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$oldStyle=$env:SLINT_STYLE
$oldBackend=$env:SLINT_BACKEND
$oldScale=$env:SLINT_SCALE_FACTOR
Push-Location (Split-Path $PSScriptRoot)
try {
    $env:SLINT_STYLE='fluent'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_SCALE_FACTOR='1'
    $out=New-Item -ItemType Directory -Force .local/text-window
    if(!$Executable){
        cargo build --bin text-window --locked --manifest-path verify/text-window/Cargo.toml --target-dir .local/text-cargo
        if($LASTEXITCODE){throw 'Standalone Rust window build failed'}
        $Executable='.local/text-cargo/debug/text-window.exe'
    }
    if(!$Replay){
        foreach($align in @('left','center','right')){
            node reference/text-flow.cjs $align
            if($LASTEXITCODE){throw "Text baseline failed for $align"}
            node reference/text-flow.cjs $align --edges
            if($LASTEXITCODE){throw "Mixed text reference failed for $align"}
            node reference/text-flow.cjs $align --latin
            if($LASTEXITCODE){throw "English text reference failed for $align"}
            node reference/text-flow.cjs $align --punct
            if($LASTEXITCODE){throw "Text reference failed for $align"}
        }
    }
    & $Executable $out.FullName
    if($LASTEXITCODE){throw 'Rust window snapshot failed'}
    foreach($align in @('left','center','right')){
        $suffix=if($align -eq 'left'){''}else{"-$align"}
        foreach($group in @('','-edges','-latin','-punct')){
            Push-Location ".local/text-flow$group$suffix"
            try {
                python ../../reference/text-flow.py window (Join-Path $out.FullName "$align$group.rgba")
                if($LASTEXITCODE){throw "Rust window rendering failed for $align$group"}
            } finally {Pop-Location}
        }
    }
} finally {
    $env:SLINT_STYLE=$oldStyle
    $env:SLINT_BACKEND=$oldBackend
    $env:SLINT_SCALE_FACTOR=$oldScale
    Pop-Location
}
