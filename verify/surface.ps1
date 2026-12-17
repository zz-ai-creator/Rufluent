param([ValidateSet('info','popover')]$Page='info',[switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$old=$env:SLINT_SCALE_FACTOR
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if(!$Replay){
        node "reference/$Page.cjs"
        if($LASTEXITCODE){throw 'React Surface failed'}
    }
    $dir="$repo/.local/$Page"
    $rows=foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        node reference/surface-input.cjs $Page $dark
        if($LASTEXITCODE){throw "Surface input failed on $Page $dark"}
        Read-VmUtf8 "$dir/input-$dark.json" -Raw|ConvertFrom-Json
    }
    $expected=if($Page -eq 'info'){168}else{46}
    if($rows.Count -ne $expected){throw "Expected $expected steps"}
    $rows|Export-Csv "$dir/input.csv" -NoTypeInformation
    Write-Host "$Page focus and open states matched"
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
