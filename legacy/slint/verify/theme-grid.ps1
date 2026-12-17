
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    foreach($task in 'avatar-tokens','badge-tokens'){
        node "reference/$task.cjs" --check
        if($LASTEXITCODE){throw "$task failed"}
    }
    $dir=New-Item -Force -ItemType Directory .local/theme-grid
    foreach($scheme in 0..6){
        @{scheme=$scheme}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/$scheme.png" gallery/only-theme-grid.slint
        if($LASTEXITCODE){throw "Theme grid $scheme failed"}
        @{scheme=$scheme;baseline=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/global-$scheme.png" gallery/only-theme-grid.slint
        if($LASTEXITCODE){throw "Theme grid $scheme failed"}
    }
    python reference/theme-grid.py
    if($LASTEXITCODE){throw 'Theme isolation mismatch'}
}finally{Pop-Location}
