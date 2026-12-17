param([switch]$StaticOnly)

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
function Assert-FormState($state){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.MainWindowTitle -like "Form/$state"){return}
    }
    throw "Expected $state, observed $($app.MainWindowTitle)"
}
function Send-FormKey($key,$scan){
    $code=($scan -shl 16) -bor 1
    [StateInput]::Send($h,256,$key,$code)
    [StateInput]::Send($h,257,$key,($code -bor -1073741824))
}
function Invoke-FormClick($x,$y){
    Send-Pointer 512 $x $y
    Send-Pointer 513 $x $y 1
    Send-Pointer 514 $x $y
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/fields.cjs
    if($LASTEXITCODE){throw 'React field tests failed'}
    $dir='.local/fields'
    foreach($dark in 0,1){
        foreach($appearance in 'outline','underline','filled-darker','filled-lighter','filled-darker-shadow','filled-lighter-shadow'){
            foreach($layout in 'vertical','horizontal'){
                @{dark=[bool]$dark;appearance=$appearance;horizontal=($layout -eq 'horizontal')}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
                & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$dark-$appearance-$layout.png" gallery/only-form.slint
                if($LASTEXITCODE){throw 'Field render failed'}
            }
        }
    }
    python reference/field-compare.py
    if($LASTEXITCODE){throw 'Field comparison failed'}
    if($StaticOnly){return}
    foreach($horizontal in $false,$true){
        @{horizontal=$horizontal}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data $dir/state.json gallery/only-form.slint" -PassThru
        try{
            Assert-FormState ''
            $h=$app.MainWindowHandle
            Start-Sleep -Milliseconds 200
            foreach($i in 0..2){
                $disabledY=if($horizontal){490}else{510}
                Invoke-FormClick (178+324*$i) $disabledY
                Send-FormKey 66 48
                Start-Sleep -Milliseconds 120
                Assert-FormState ''
            }
            foreach($i in 0..2){
                $x=32+324*$i
                Invoke-FormClick $x 138
                Start-Sleep -Milliseconds 50
                Send-FormKey 65 30
                Assert-FormState "$i/1/a"
                Send-FormKey 13 28
                Assert-FormState 'accepted/a'
            }
            "Field labels and input passed horizontal=$horizontal"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
