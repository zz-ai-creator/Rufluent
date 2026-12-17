$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node reference/theme.cjs --check
    if($LASTEXITCODE){throw 'Stale tokens'}
    node tools/provider.cjs gallery/only-variants.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider bindings'}
    node reference/theme-audit.cjs
    if($LASTEXITCODE){throw 'Theme audit failed'}
    node reference/variants-test.cjs
    if($LASTEXITCODE){throw 'Variant inheritance failed'}
    & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --screenshot .local/variants.png gallery/only-variants.slint
    if($LASTEXITCODE){throw 'Rendering failed'}
    python reference/variants.py
    if($LASTEXITCODE){throw 'Visual check failed'}
}finally{Pop-Location}
