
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
function Assert-MenuState($state){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.MainWindowTitle -like "View/$state"){return}
    }
    throw "Expected $state, observed $($app.MainWindowTitle)"
}
function Send-MenuKey($key,$scan){
    $code=($scan -shl 16) -bor 1
    [StateInput]::Send($h,256,$key,$code)
    [StateInput]::Send($h,257,$key,($code -bor -1073741824))
}
function Invoke-MenuClick($x,$y){
    Send-Pointer 512 $x $y
    Send-Pointer 513 $x $y 1
    Send-Pointer 514 $x $y
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/menu-choice.cjs
    if($LASTEXITCODE){throw 'React menu failed'}
    foreach($dark in 0,1){
        @{dark=[bool]$dark}|ConvertTo-Json|Write-VmUtf8 .local/menu/state.json
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu/state.json gallery/only-menu-choice.slint' -PassThru
        try{
            Assert-MenuState 'closed/0/G-/light/on'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Invoke-MenuClick 64 48
            Assert-MenuState 'open/0/G-/light/on'
            Send-Pointer 512 2 2
            Start-Sleep -Milliseconds 230
            [VmDpi]::Save($h,"$repo/.local/menu/choice-native-$dark.png",$false,$true)
            Invoke-MenuClick 64 149
            Assert-MenuState 'open/1/GS/light/on'
            Invoke-MenuClick 64 117
            Assert-MenuState 'open/2/-S/light/on'
            Invoke-MenuClick 64 181
            Start-Sleep -Milliseconds 100
            Assert-MenuState 'open/2/-S/light/on'
            foreach($i in 3,4){
                if($i -eq 4){Invoke-MenuClick 64 48;Assert-MenuState 'open/3/-S/dark/on'}
                Invoke-MenuClick 64 290
                Assert-MenuState "closed/$i/-S/dark/on"
            }
            Invoke-MenuClick 64 48
            Assert-MenuState 'open/4/-S/dark/on'
            Invoke-MenuClick 64 335
            Assert-MenuState 'open/5/-S/dark/off'
            Send-Pointer 512 2 2
            Start-Sleep -Milliseconds 220
            [VmDpi]::Save($h,"$repo/.local/menu/changed-native-$dark.png",$false,$true)
            Send-MenuKey 36 0x147
            Send-MenuKey 32 0x39
            Assert-MenuState 'open/6/GS/dark/off'
            Send-MenuKey 35 0x14f
            Send-MenuKey 13 28
            Assert-MenuState 'open/7/GS/dark/on'
            Send-MenuKey 38 0x148
            Send-MenuKey 38 0x148
            Send-MenuKey 13 28
            Assert-MenuState 'closed/8/GS/light/on'
            "Choice menu passed dark=$dark"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/menu-choice-compare.py
    if($LASTEXITCODE){throw 'Choice sample comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
