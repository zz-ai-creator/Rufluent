
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node tools/provider.cjs gallery/only-provider.slint.in --check
    if($LASTEXITCODE){throw 'Generated panel outdated'}
    node reference/provider-imports.cjs
    if($LASTEXITCODE){throw 'Provider imports failed'}
    node reference/provider-react.cjs
    if($LASTEXITCODE){throw 'React provider reference failed'}
    node reference/text-language.cjs
    if($LASTEXITCODE){throw "Language font comparison failed"}
    node reference/text-rebind.cjs
    if($LASTEXITCODE){throw 'Text model refresh failed'}
    foreach($align in @('left','center','right')){
        node reference/text-flow.cjs $align
        if($LASTEXITCODE){throw "Mixed text wrapping failed for $align"}
    }
    node reference/provider.cjs
    if($LASTEXITCODE){throw 'Provider bindings failed'}
    $dir=New-Item -Force -ItemType Directory .local/provider
    foreach($scheme in 0..6){
        foreach($rev in 0..1){
            @{scheme=$scheme;reverse=[bool]$rev;baseline=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/base-$scheme-$rev.png" gallery/only-provider.slint
            if($LASTEXITCODE){throw 'Provider baseline failed'}
            @{scheme=$scheme;reverse=[bool]$rev}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/$scheme-$rev.png" gallery/only-provider.slint 2> "$dir/$scheme-$rev.log"
            if($LASTEXITCODE){throw "See $dir/$scheme-$rev.log"}
        }
    }
    python reference/provider.py
    if($LASTEXITCODE){throw 'Provider comparison failed'}
}finally{Pop-Location}
