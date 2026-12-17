param([switch]$NativeOnly,[switch]$Themes)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $dir='.local/tag-picker-wrap'
    $opts=@()
    if($Themes){$opts+='--themes';$dir='.local/tag-picker-themes'}
    if(!$NativeOnly){node reference/tag-picker-wrap.cjs @opts
    if($LASTEXITCODE){throw 'React wrap baseline failed'}}
    node reference/tag-picker-boxes.cjs @opts
    if($LASTEXITCODE){throw "TagPicker geometry mismatch"}
    node reference/tag-picker-labels.cjs @opts
    if($LASTEXITCODE){throw "TagPicker label geometry mismatch"}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $items=@(foreach($v in $case.initial){@{value=$v;text=$v}})
        @{scheme=$case.scheme;initial=$items;size=$case.size;rtl=$case.rtl;dark=$case.dark;'field-width'=$case.width}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-tag-picker.slint
        if($LASTEXITCODE){throw 'Slint wrap render failed'}
    }
    python reference/tag-picker-wrap.py @opts
    if($LASTEXITCODE){throw 'Tag wrapping comparison failed'}
}finally{Pop-Location}
