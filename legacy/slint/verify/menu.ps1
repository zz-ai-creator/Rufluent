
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
        if($app.MainWindowTitle -like "Menu/$state"){return}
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
    node reference/menu.cjs
    if($LASTEXITCODE){throw 'React menu failed'}
    foreach($dark in 0,1){
      foreach($split in 0,1){
        @{dark=[bool]$dark;split=[bool]$split}|ConvertTo-Json|Write-VmUtf8 .local/menu/state.json
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu/state.json verify/menu.slint' -PassThru
        try{
            Assert-MenuState '*/none'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            $x=if($split){140}else{66}
            Invoke-MenuClick $x 47
            Assert-MenuState 'open/-1/none'
            if(!$split){
                Send-Pointer 512 2 2
                [VmDpi]::Save($h,"$repo/.local/menu/native-$dark.png",$false,$true)
            }
            Send-MenuKey 27 1
            Assert-MenuState 'focus/none'
            Send-MenuKey 40 0x150
            Assert-MenuState 'open/0/none'
            Send-MenuKey 40 0x150
            Assert-MenuState 'open/1/none'
            Send-MenuKey 40 0x150
            Assert-MenuState 'open/2/none'
            Send-MenuKey 13 28
            Start-Sleep -Milliseconds 70
            Assert-MenuState 'open/2/none'
            Send-MenuKey 36 0x147
            Assert-MenuState 'open/0/none'
            Send-MenuKey 38 0x148
            Assert-MenuState 'open/3/none'
            Send-MenuKey 83 31
            Assert-MenuState 'open/0/none'
            Send-MenuKey 35 0x14f
            Assert-MenuState 'open/3/none'
            Send-MenuKey 13 28
            Assert-MenuState 'focus/export'
            Invoke-MenuClick $x 47
            Assert-MenuState 'open/-1/export'
            Invoke-MenuClick 60 119
            Assert-MenuState 'focus/copy'
            Invoke-MenuClick $x 47
            Assert-MenuState 'open/-1/copy'
            Invoke-MenuClick 260 230
            Assert-MenuState 'focus/copy'
            if($app.MainWindowTitle -like 'Menu/open/*'){throw 'Outside click did not close menu'}
            "Menu passed dark=$dark split=$split"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
      }
    }
    python reference/menu-compare.py
    if($LASTEXITCODE){throw 'Menu screenshot comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
