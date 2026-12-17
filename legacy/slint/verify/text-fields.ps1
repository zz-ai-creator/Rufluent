param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$dir="$repo/.local/text-fields"
if(!$Replay){
    node "$repo/reference/text-fields.cjs"
    if($LASTEXITCODE){throw 'Text field reference failed'}
}
foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
    $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
    & "$repo/.local/bin/slint-viewer.exe" --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" "$repo/gallery/only-textarea.slint"
    if($LASTEXITCODE){throw 'Textarea render failed'}
}
python -I "$repo/reference/text-fields.py"
if($LASTEXITCODE){throw 'Textarea comparison failed'}
