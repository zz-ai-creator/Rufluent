param([switch]$Themes,[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $flags=@()
    if($Themes){$flags+='--themes'}
    if(!$Replay){
        node reference/persona.cjs @flags
        if($LASTEXITCODE){throw 'Persona reference failed'}
        node reference/persona.cjs @flags --grayscale
        if($LASTEXITCODE){throw 'Grayscale rendering control failed'}
    }
    $dir=if($Themes){"$repo/.local/persona-themes"}else{"$repo/.local/persona"}
    if($Themes){
        if(!$Replay){
            node reference/persona-advances.cjs
            if($LASTEXITCODE){throw 'Persona advance mismatch'}
        }
        node reference/persona-styles.cjs
        if($LASTEXITCODE){throw 'Persona typography or geometry mismatch'}
    }
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $state=$case|Select-Object dark,rtl,compact,lines
        if($Themes){$state|Add-Member -NotePropertyName scheme -NotePropertyValue $case.scheme}
        $state|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-persona.slint
        if($LASTEXITCODE){throw 'Persona render failed'}
    }
    python reference/persona.py @flags
    if($LASTEXITCODE){throw 'Persona comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
