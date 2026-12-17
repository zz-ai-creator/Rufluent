param([switch]$Replay,[switch]$SingleLine,[switch]$Search)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Renderer preparation failed'}
    $suite = if($Search){'search-dpi'}elseif($SingleLine){'input-dpi'}else{'textarea-dpi'}
    cargo build --locked --features slint/accessibility,slint/unstable-winit-030 --bin $suite --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Editor build failed'}
    $flags = @()
    if($Search){$flags += '--search'}
    if($SingleLine){$flags += '--single'}
    if($Replay){$flags += '--replay'}
    node reference/textarea-dpi.cjs @flags
    if($LASTEXITCODE){throw 'Editor capture failed'}
    python -I reference/textarea-dpi.py @flags
    if($LASTEXITCODE){throw 'Editor corner comparison failed'}
} finally {
    Pop-Location
}
