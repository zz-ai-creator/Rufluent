
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
Push-Location $repo
try{
    foreach($task in 'catalog','theme','dashboard','official','official-test','studio','studio-test','theme-audit','designer'){
        $ext=if($task -eq 'official'){'mjs'}else{'cjs'}
        $params=@(switch($task){
            'catalog' {'--check'}
            'theme' {'--check'}
            'theme-audit' {'--custom'}
            'designer' {'--test'}
        })
        node "reference/$task.$ext" @params
        if($LASTEXITCODE){throw "Theme step $task failed"}
    }
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
    $dir=New-Item -Force -ItemType Directory .local/theme-check
    $watch=[Diagnostics.Stopwatch]::StartNew()
    foreach($page in 0..8){
        foreach($scheme in 0..6){
            if($watch.Elapsed.TotalSeconds -gt 220){throw 'Theme render budget exceeded'}
            @{page=$page;scheme=$scheme}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/$page-$scheme.png" gallery/only-theme.slint
            if($LASTEXITCODE){throw "Theme sample $page/$scheme failed"}
        }
    }
    python reference/check-theme.py
    if($LASTEXITCODE){throw 'Theme samples failed'}
}finally{Pop-Location}
