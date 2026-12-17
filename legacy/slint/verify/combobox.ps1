param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=$env:SLINT_SCALE_FACTOR
try{
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node reference/combobox.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
        node reference/combobox.cjs --direction
        if($LASTEXITCODE){throw 'React direction capture failed'}
        node reference/combobox.cjs --partial
        if($LASTEXITCODE){throw 'React partial selection capture failed'}
        node reference/combobox.cjs --editing
        if($LASTEXITCODE){throw 'React editing capture failed'}
    }
    $controlArgs=@('--combo')
    if($Replay){$controlArgs+='--native'}
    node reference/tag-picker-controlled.cjs @controlArgs
    if($LASTEXITCODE){throw 'Controlled combo mismatch'}
    $itemArgs=@()
    if($Replay){$itemArgs+='--native'}
    node reference/combo-items.cjs @itemArgs
    if($LASTEXITCODE){throw 'Dynamic combo items mismatch'}
    node reference/combo-items.cjs --multi @itemArgs
    if($LASTEXITCODE){throw 'Dynamic multiselect items mismatch'}
    node reference/combo-items.cjs --burst @itemArgs
    if($LASTEXITCODE){throw 'Rapid combo replacement mismatch'}
    node reference/combo-items.cjs --burst --multi @itemArgs
    if($LASTEXITCODE){throw 'Rapid multiselect replacement mismatch'}
    $dir='.local/combobox'
    $viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{'.local/bin/slint-viewer.exe'}
    $cases=Read-VmUtf8 "$dir/tests.json" -Raw |ConvertFrom-Json
    foreach($case in $cases){
        foreach($phase in 'base','r'){
            $id=$case.id
            @{scheme=$case.scheme;rtl=$case.rtl;multi=$case.multi;freeform=$case.freeform;preview=($phase -eq 'r')}|ConvertTo-Json|Write-VmUtf8 "$dir/view.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/view.json" --screenshot "$dir/native-$id-$phase.png" gallery/only-combobox.slint
            if($LASTEXITCODE){throw 'Slint capture failed'}
        }
    }
    node reference/combobox-input.cjs
    if($LASTEXITCODE){throw 'Input mismatch'}
    node reference/combobox-input.cjs --direction
    if($LASTEXITCODE){throw 'Selection direction mismatch'}
    node reference/combobox-input.cjs --partial
    if($LASTEXITCODE){throw 'Partial selection mismatch'}
    node reference/combobox-input.cjs --editing
    if($LASTEXITCODE){throw 'Editing mismatch'}
    python reference/combobox.py
    if($LASTEXITCODE){throw 'Visual mismatch'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
