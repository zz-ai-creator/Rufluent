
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
function Assert-AvatarState($state){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.MainWindowTitle -like "Pie/$state"){return}
    }
    throw "Expected $state, observed $($app.MainWindowTitle)"
}
function Send-AvatarKey($key,$scan){
    $code=($scan -shl 16) -bor 1
    [StateInput]::Send($h,256,$key,$code)
    [StateInput]::Send($h,257,$key,($code -bor -1073741824))
}
function Invoke-AvatarClick($x,$y){
    Send-Pointer 512 $x $y
    Send-Pointer 513 $x $y 1
    Send-Pointer 514 $x $y
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $dir=New-Item -ItemType Directory -Force "$repo/.local/avatar-pie"
    node reference/avatar-pie.cjs
    if($LASTEXITCODE){throw 'React pie reference failed'}
    foreach($dark in 0,1){foreach($rtl in 0,1){
    @{dark=[bool]$dark;rtl=[bool]$rtl}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
    & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$dark-$rtl.png" gallery/only-avatar-pie.slint
    if($LASTEXITCODE){throw 'Slint pie render failed'}
    $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/avatar-pie/state.json gallery/only-avatar-pie.slint' -PassThru
    try{
        Assert-AvatarState 'closed'
        $h=$app.MainWindowHandle
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 240
        Invoke-AvatarClick 336 24
        Assert-AvatarState 'open'
        Start-Sleep -Milliseconds 160
        [void][VmDpi]::Save($h,"$dir/native-more-$dark-$rtl.png",$false,$true)
        Send-AvatarKey 27 1
        Assert-AvatarState 'closed'
        Send-AvatarKey 13 28
        Assert-AvatarState 'open'
        Invoke-AvatarClick 600 520
        Assert-AvatarState 'closed'
        'Overflow passed'
    }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }}
    python reference/avatar-pie.py
    if($LASTEXITCODE){throw 'Avatar comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
