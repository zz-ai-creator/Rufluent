
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$false
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Send-TagKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-TagTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Actions/$prefix"){return}
    }
    throw "Expected Actions/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/interaction-tags.cjs
    if($LASTEXITCODE){throw 'React interaction-tags failed'}
    $dir="$repo/.local/interaction-tags"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl,circular|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-interaction-tags.slint
        if($LASTEXITCODE){throw 'Tags render failed'}
    }
    function Test-TagKey($key,$scan,$expected){
        Send-TagKey $key $scan
        Send-TagKey $key $scan $true
        Assert-TagTitle $expected
    }
    function Save-TagState($state){
        Start-Sleep -Milliseconds 85
        [void][VmDpi]::Save($h,"$dir/native-$state-$rtl.png",$false,$true,$true)
    }
    foreach($rtl in 0,1){
      foreach($mode in 'keys','pointer'){
        @{rtl=[bool]$rtl}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/interaction-tags/state.json gallery/only-interaction-tags.slint" -PassThru
        try{
            Assert-TagTitle '0/0/off'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 220
            Send-Pointer 512 1100 420
            if($mode -eq 'keys'){
                Test-TagKey 9 15 '0/0/off'
                Save-TagState primary
                Test-TagKey 46 83 '0/0/off'
                Test-TagKey 13 28 '1/0/on'
                Save-TagState select
                Test-TagKey 32 57 '2/0/off'
                Test-TagKey 9 15 '2/0/off'
                Save-TagState secondary
                Test-TagKey 32 57 '2/1/off'
            }else{
                Start-Sleep -Milliseconds 180
                foreach($row in 0,1,2){foreach($part in 0,1){
                    $x=if($rtl){@(65,24)[$part]}else{@(38,86)[$part]}
                    $y=24+48*$row
                    Send-Pointer 512 $x $y
                    Save-TagState "over$row$part"
                    Send-Pointer 513 $x $y 1
                    Save-TagState "press$row$part"
                    Send-Pointer 512 1100 420 1
                    Send-Pointer 514 1100 420
                    Assert-TagTitle '0/0/off'
                }}
                foreach($x in 875,922){
                    Send-Pointer 512 $x 24
                    Send-Pointer 513 $x 24 1
                    Send-Pointer 514 $x 24
                    Assert-TagTitle '0/0/off'
                }
                foreach($part in 0,1){
                    $x=if($rtl){@(65,24)[$part]}else{@(38,86)[$part]}
                    Send-Pointer 512 $x 24
                    Send-Pointer 513 $x 24 1
                    Send-Pointer 514 $x 24
                    Assert-TagTitle "1/$part/on"
                }
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
      }
    }
    python reference/interaction-tags.py
    if($LASTEXITCODE){throw 'Interaction tag comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
