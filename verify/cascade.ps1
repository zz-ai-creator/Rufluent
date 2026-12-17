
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
    node reference/cascade.cjs
    if($LASTEXITCODE){throw 'React menu failed'}
    foreach($dark in 0,1){
      foreach($edge in 0,1){
        @{dark=[bool]$dark;edge=[bool]$edge}|ConvertTo-Json|Write-VmUtf8 .local/menu/state.json
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu/state.json gallery/only-cascade.slint' -PassThru
        try{
            Assert-MenuState '0/-1/none'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            $x=if($edge){552}else{66}
            Invoke-MenuClick $x 47
            Assert-MenuState '1/-1/none'
            Send-MenuKey 27 1
            Assert-MenuState '0/-1/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '1/0/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '1/1/none'
            Send-MenuKey 39 0x14d
            Assert-MenuState '2/0/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '2/1/none'
            Send-MenuKey 39 0x14d
            Assert-MenuState '3/0/none'
            Send-MenuKey 37 0x14b
            Assert-MenuState '2/1/none'
            Send-MenuKey 27 1
            Assert-MenuState '1/1/none'
            Send-MenuKey 27 1
            Assert-MenuState '0/-1/none'
            Invoke-MenuClick $x 47
            Assert-MenuState '1/-1/none'
            Start-Sleep -Milliseconds 120
            Send-Pointer 512 $x 117
            Start-Sleep -Milliseconds 50
            Send-Pointer 512 $x 119
            Assert-MenuState '2/-1/none'
            $mid=if($edge){343}else{256}
            Send-Pointer 512 $mid 156
            Start-Sleep -Milliseconds 50
            Send-Pointer 512 $mid 158
            Assert-MenuState '3/-1/none'
            if(!$edge){[VmDpi]::Save($h,"$repo/.local/menu/cascade-native-$dark.png",$false,$true)}
            $leaf=if($edge){158}else{440}
            Invoke-MenuClick $leaf 197
            Assert-MenuState '0/-1/webm'
            "Cascade passed dark=$dark edge=$edge"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
      }
    }
    python reference/cascade-compare.py
    if($LASTEXITCODE){throw 'Cascade comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
