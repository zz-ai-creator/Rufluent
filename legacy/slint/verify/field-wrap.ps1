param([switch]$NativeOnly,[switch]$Messages)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    $oldScale=$env:SLINT_SCALE_FACTOR
    $env:SLINT_SCALE_FACTOR='1'
    $opts=@()
    $dir='.local/field-wrap'
    if($Messages){$dir='.local/field-messages';$opts+='--messages'}
    if(!$NativeOnly){node reference/field-wrap.cjs @opts
    if($LASTEXITCODE){throw 'React field-wrap baseline failed'}
    node reference/field-wrap.cjs @opts --diagnose-grayscale
    if($LASTEXITCODE){throw 'React field-wrap diagnostic failed'}}
    node reference/field-wrap-input.cjs @opts
    if($LASTEXITCODE){throw 'Field layout or label click mismatch'}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        @{scheme=$case.scheme;rtl=$case.rtl;horizontal=$case.horizontal;messages=[bool]$Messages}|ConvertTo-Json -Depth 4|Write-VmUtf8 "$dir/sample.json"
        & .local/bin/slint-viewer.exe --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/sample.json" --screenshot "$dir/native-$($case.id).png" gallery/only-field-wrap.slint
        if($LASTEXITCODE){throw 'Slint field-wrap render failed'}
    }
    python reference/field-wrap.py @opts
    if($LASTEXITCODE){throw 'Field wrap comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$oldScale;Pop-Location}
