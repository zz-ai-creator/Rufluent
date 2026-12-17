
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
    $dir=New-Item -ItemType Directory -Force "$repo/.local/menu"
    node reference/menu-scroll.cjs
    if($LASTEXITCODE){throw 'React long menu failed'}
    foreach($dark in 0,1){
        @{dark=[bool]$dark}|ConvertTo-Json|Write-VmUtf8 .local/menu/state.json
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu/state.json gallery/only-menu-scroll.slint' -PassThru
        try{
            Assert-MenuState '0/-1/none/-/L/day'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            Invoke-MenuClick 66 47
            Assert-MenuState '1/-1/none/-/L/day'
            Send-MenuKey 36 0x147
            Assert-MenuState '1/0/none/-/L/day'
            Send-MenuKey 39 0x14d
            Assert-MenuState '2/0/none/-/L/day'
            Send-MenuKey 32 0x39
            Assert-MenuState '2/0/grid/G/L/day'
            Send-MenuKey 40 0x150
            Send-MenuKey 13 28
            Assert-MenuState '2/1/live/G/-/day'
            Start-Sleep -Milliseconds 250
            [VmDpi]::Save($h,"$dir/top-$dark.png",$false,$true)
            Send-MenuKey 35 0x14f
            Assert-MenuState '2/11/live/G/-/day'
            Start-Sleep -Milliseconds 160
            [VmDpi]::Save($h,"$dir/bottom-$dark.png",$false,$true)
            Send-MenuKey 39 0x14d
            Assert-MenuState '3/0/live/G/-/day'
            [VmDpi]::Save($h,"$dir/branch-$dark.png",$false,$true)
            Send-MenuKey 37 0x14b
            Assert-MenuState '2/11/live/G/-/day'
            Send-MenuKey 38 0x148
            Send-MenuKey 13 28
            Assert-MenuState '2/10/live/G/-/day'
            Send-MenuKey 36 0x147
            Assert-MenuState '2/0/live/G/-/day'
            Start-Sleep -Milliseconds 160
            [VmDpi]::Save($h,"$dir/home-$dark.png",$false,$true)
            Send-Pointer 512 250 120
            [StateInput]::Send($h,522,(-1200 -shl 16),((120 -shl 16) -bor 250))
            Start-Sleep -Milliseconds 450
            [VmDpi]::Save($h,"$dir/wheel-$dark.png",$false,$true)
            Send-MenuKey 35 0x14f
            Assert-MenuState '2/11/live/G/-/day'
            Send-MenuKey 36 0x147
            Assert-MenuState '2/0/live/G/-/day'
            Start-Sleep -Milliseconds 150
            Invoke-MenuClick 252 120
            Assert-MenuState '2/0/grid/-/-/day'
            Send-MenuKey 40 0x150
            Send-MenuKey 40 0x150
            Send-MenuKey 40 0x150
            Send-MenuKey 13 28
            Assert-MenuState '0/-1/night/-/-/night'
            "Mixed menu passed dark=$dark"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/menu-scroll-compare.py
    if($LASTEXITCODE){throw 'Mixed menu comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
