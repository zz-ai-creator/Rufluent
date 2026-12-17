param([switch]$NativeOnly)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    node reference/field-context.cjs
    if($LASTEXITCODE){throw 'Field context failed'}
    node tools/provider.cjs gallery/only-field-controls.slint.in --check
    if($LASTEXITCODE){throw 'Stale provider bindings'}
    $dir='.local/field-controls'
    if(!$NativeOnly){
        node reference/field-associations.cjs
        if($LASTEXITCODE){throw 'React Field association mismatch'}
        node reference/field-hit.cjs
        if($LASTEXITCODE){throw 'Field label hit area mismatch'}
        node reference/field-clicks.cjs
        if($LASTEXITCODE){throw 'React Field label activation mismatch'}
        node reference/field-clicks.cjs --native --wrapped
        if($LASTEXITCODE){throw 'Wrapped Field label activation mismatch'}
        node reference/field-controls.cjs
        if($LASTEXITCODE){throw 'React field baseline failed'}
    }
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;error=$case.error}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-field-controls.slint
        if($LASTEXITCODE){throw 'Slint field render failed'}
    }
    python reference/field-controls.py
    if($LASTEXITCODE){throw 'Field comparison failed'}
}finally{Pop-Location}
