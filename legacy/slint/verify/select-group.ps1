param([switch]$PrivateDesktop)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!$PrivateDesktop){
    python "$PSScriptRoot/../reference/select-desktop.py" select-group
    if($LASTEXITCODE){throw 'Select verification failed on the private desktop'}
    return
}
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Send-SelectKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-SelectTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        $h=[VmDpi]::Fixture($app.Id,'Select/')
        if([VmDpi]::Title($h) -like "Select/$prefix"){return}
    }
    throw "Expected Select/$prefix observed $([VmDpi]::Title($h))"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/select-group.cjs
    if($LASTEXITCODE){throw 'React select failed'}
    $dir="$repo/.local/select-group"
    function Test-SelectKey($key,$scan,$expected){
        Send-SelectKey $key $scan
        Send-SelectKey $key $scan $true
        Assert-SelectTitle $expected
    }
    function Click-Select($x,$y){
        Send-Pointer 512 $x $y
        Send-Pointer 513 $x $y 1
        Send-Pointer 514 $x $y
        Start-Sleep -Milliseconds 90
    }
    $keys=@{ArrowDown=@(40,80);ArrowUp=@(38,72);End=@(35,79);Home=@(36,71);r=@(82,19);e=@(69,18)}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/select-group/state.json gallery/only-select-group.slint" -PassThru
        try{
            Assert-SelectTitle '1/1/*/'
            $h=[VmDpi]::Fixture($app.Id,'Select/')
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 200
            foreach($step in $case.steps[0..7]){
                $code=if($step.key -eq 'Tab'){@(9,15)}else{$keys[$step.key]}
                Test-SelectKey $code[0] $code[1] "$($step.index)/$($step.index)/$($step.focus)/$($step.events -join '')"
            }
            # Let the preceding typeahead expire so Space opens the native popup.
            Start-Sleep -Milliseconds 1100
            Test-SelectKey 32 57 '1/1/open/dghbdhb'
            Test-SelectKey 82 19 '1/3/open/dghbdhb'
            Test-SelectKey 82 19 '1/7/open/dghbdhb'
            foreach($i in 11,12){
                $step=$case.steps[$i]
                $code=if($i -eq 11){@(27,1)}else{$keys.Home}
                Test-SelectKey $code[0] $code[1] "$($step.index)/$($step.index)/$($step.focus)/$($step.events -join '')"
            }
            Test-SelectKey 13 28 '1/1/open/dghbdhbhb'
            Test-SelectKey 40 80 '1/3/open/dghbdhbhb'
            Start-Sleep -Milliseconds 240
            [void][VmDpi]::Save($h,"$dir/open-$($case.id).png",$false,$true)
            Test-SelectKey 35 79 '1/7/open/dghbdhbhb'
            Start-Sleep -Milliseconds 160
            [void][VmDpi]::Save($h,"$dir/end-$($case.id).png",$false,$true)
            Test-SelectKey 36 71 '1/1/open/dghbdhbhb'
            Test-SelectKey 40 80 '1/3/open/dghbdhbhb'
            $last=$case.steps[-1]
            Test-SelectKey 9 15 "$($last.index)/$($last.index)/$($last.focus)/$($last.events -join '')"
            Click-Select 70 40
            Assert-SelectTitle '3/3/open/dghbdhbhbd'
            foreach($y in 71,99,127,183,267){
                Click-Select 70 $y
                Assert-SelectTitle '3/3/open/dghbdhbhbd'
            }
            Click-Select 70 155
            Assert-SelectTitle '1/1/Source/dghbdhbhbdb'
            Click-Select 370 40
            Start-Sleep -Milliseconds 240
            [void][VmDpi]::Save($h,"$dir/fit-$($case.id).png",$false,$true)
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/select-group.py
    if($LASTEXITCODE){throw 'Grouped Select layout failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
