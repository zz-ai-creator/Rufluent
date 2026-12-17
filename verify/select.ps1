param([switch]$PrivateDesktop)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!$PrivateDesktop){
    python "$PSScriptRoot/../reference/select-desktop.py" select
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
    node reference/select.cjs
    if($LASTEXITCODE){throw 'React select failed'}
    $dir="$repo/.local/select"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-select.slint
        if($LASTEXITCODE){throw 'Selects render failed'}
    }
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
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/select/state.json gallery/only-select.slint" -PassThru
        try{
            Assert-SelectTitle 'a/0/closed/0'
            $h=[VmDpi]::Fixture($app.Id,'Select/')
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 200
            Send-Pointer 512 45 20
            Start-Sleep -Milliseconds 130
            [void][VmDpi]::Save($h,"$dir/native-$($case.id)-hover.png",$false,$true,$true)
            Send-Pointer 512 860 530
            Test-SelectKey 9 15 'a/0/closed/0'
            Start-Sleep -Milliseconds 320
            [void][VmDpi]::Save($h,"$dir/native-$($case.id)-focus.png",$false,$true,$true)
            foreach($step in $case.steps){
                $idx="abcdef".IndexOf($step.value)
                $target="$($step.value)/$idx/closed/$($step.events)"
                $code=$keys[$step.key]
                Test-SelectKey $code[0] $code[1] $target
            }
            Test-SelectKey 36 71 'a/0/closed/8'
            # Space participates in typeahead until the prefix expires.
            Test-SelectKey 32 57 'a/0/closed/8'
            Start-Sleep -Milliseconds 1100
            Test-SelectKey 32 57 'a/0/open/8'
            Test-SelectKey 40 80 'a/2/open/8'
            Test-SelectKey 27 1 'c/2/closed/9'
            Test-SelectKey 32 57 'c/2/open/9'
            Test-SelectKey 35 79 'c/5/open/9'
            Start-Sleep -Milliseconds 160
            [void][VmDpi]::Save($h,"$dir/native-$($case.id)-popup.png",$false,$true,$true)
            Test-SelectKey 13 28 'f/5/closed/10'
            Test-SelectKey 36 71 'a/0/closed/11'
            Click-Select 60 20
            Assert-SelectTitle 'a/0/open/11'
            Click-Select 60 77
            Assert-SelectTitle 'a/0/open/11'
            Click-Select 60 105
            Assert-SelectTitle 'c/2/closed/12'
            Click-Select 60 20
            Assert-SelectTitle 'c/2/open/12'
            Click-Select 860 530
            Assert-SelectTitle 'c/2/closed/12'
            Click-Select 60 365
            Assert-SelectTitle 'c/2/closed/12'
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    foreach($controlled in 0,1){
        @{controlled=[bool]$controlled;'skip-first'=!$controlled}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/select/state.json gallery/only-select.slint" -PassThru
        try{
            if(!$controlled){Assert-SelectTitle 'c/2/closed/0'}
            else{
                Assert-SelectTitle 'a/0/closed/0'
                $h=[VmDpi]::Fixture($app.Id,'Select/')
                Test-SelectKey 9 15 'a/0/closed/0'
                Test-SelectKey 40 80 'a/0/closed/1/c'
            }
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/select.py
    if($LASTEXITCODE){throw 'Select comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
