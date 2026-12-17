param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/toaster-themes.cjs
        if($LASTEXITCODE){throw 'Toast reference failed'}
    }
    $dir="$repo/.local/toaster-themes"
    $src=(Read-VmUtf8 "$repo/gallery/only-toaster.slint" -Raw).Replace('../','../../').Replace('manager := RToaster {','manager := RToaster { animated: false;')
    foreach($frame in 'base','closed'){
        $page=if($frame -eq 'closed'){$src.Replace('add("Eight",ToastPosition.bottom-end);','add("Eight",ToastPosition.bottom-end); manager.dismiss(6);')}else{$src}
        Write-VmUtf8 "$dir/page.slint" $page -NoNewline
        foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
            $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id)-$frame.png" "$dir/page.slint"
            if($LASTEXITCODE){throw 'Toaster render failed'}
        }
    }
    python reference/toaster-themes.py
    if($LASTEXITCODE){throw 'Toast comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
