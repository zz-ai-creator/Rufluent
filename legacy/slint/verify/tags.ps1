
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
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
        if($app.MainWindowTitle -like "Tags/$prefix"){return}
    }
    throw "Expected Tags/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/tags.cjs
    if($LASTEXITCODE){throw 'React tags failed'}
    $dir="$repo/.local/tags"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl,circular|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" gallery/only-tags.slint
        if($LASTEXITCODE){throw 'Tags render failed'}
    }
    function Test-TagKey($key,$scan,$expected){
        Send-TagKey $key $scan
        Send-TagKey $key $scan $true
        Assert-TagTitle $expected
    }
    foreach($rtl in 0,1){
        @{rtl=[bool]$rtl;'group-only'=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/tags/state.json gallery/only-tags.slint" -PassThru
        try{
            Assert-TagTitle '*'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 220
            Test-TagKey 9 15 '0/'
            if($rtl){Test-TagKey 39 77 '3/';Test-TagKey 37 75 '0/'}
            else{Test-TagKey 37 75 '3/';Test-TagKey 39 77 '0/'}
            Test-TagKey 40 80 '2/'
            Start-Sleep -Milliseconds 90
            [void][VmDpi]::Save($h,"$dir/native-focus-$rtl.png",$false,$true)
            Test-TagKey 46 83 '2/c'
            Test-TagKey 8 14 '0/cd'
            Test-TagKey 32 57 '-1/cda'
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    $FocusOnly=$false
    foreach($rtl in 0,1){
        @{rtl=[bool]$rtl;'group-only'=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/tags/state.json gallery/only-tags.slint" -PassThru
        try{
            Assert-TagTitle '*'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 220
            foreach($x in 120,253,42){
                $pos=if($rtl){960-$x}else{$x}
                Send-Pointer 512 $pos 466
                foreach($state in 'hover','down'){
                    if($state -eq 'down'){Send-Pointer 513 $pos 466 1}
                    if($x -eq 253){
                        Start-Sleep -Milliseconds 90
                        [void][VmDpi]::Save($h,"$dir/native-$state-$rtl.png",$false,$true,$true)
                    }
                }
                Send-Pointer 514 $pos 466
                Assert-TagTitle $(switch($x){120{'*/'}253{'2/c'}42{'1/ca'}})
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/tags.py
    if($LASTEXITCODE){throw 'Tag comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
