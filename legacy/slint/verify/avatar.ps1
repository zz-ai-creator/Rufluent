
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
        if($app.MainWindowTitle -like "Avatar/$state"){return}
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
    $dir=New-Item -ItemType Directory -Force "$repo/.local/avatar"
    node reference/avatar-tokens.cjs --check
    if($LASTEXITCODE){throw 'Avatar palette drift'}
    rustc --edition 2021 verify/avatar-host.rs -o .local/avatar-host.exe
    if($LASTEXITCODE){throw 'Host helper failed'}
    node reference/avatar-host.cjs
    if($LASTEXITCODE){throw 'Name comparison failed'}
    node reference/avatar-colorful.cjs
    if($LASTEXITCODE){throw 'Avatar color selection failed'}
    node reference/avatar.cjs
    if($LASTEXITCODE){throw 'React avatars failed'}
    foreach($dark in 0,1){
      foreach($shape in 'circular','square'){
        foreach($active in 'unset','active','inactive'){
            @{dark=[bool]$dark;square=($shape -eq 'square');active=$active;overflow=$false}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$dark-$shape-$active.png" gallery/only-avatar.slint
            if($LASTEXITCODE){throw 'Avatar render failed'}
        }
      }
    }
    foreach($dark in 0,1){foreach($overflow in 0,1){
        @{'group-rtl'=$true;dark=[bool]$dark;overflow=[bool]$overflow}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-rtl-$dark-$overflow.png" gallery/only-avatar.slint
        if($LASTEXITCODE){throw 'RTL group render failed'}
    }}
    @{overflow=$true}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
    $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/avatar/state.json gallery/only-avatar.slint' -PassThru
    try{
        Assert-AvatarState 'closed'
        $h=$app.MainWindowHandle
        [VmDpi]::AvoidHover($h)
        Start-Sleep -Milliseconds 240
        Invoke-AvatarClick 362 698
        Assert-AvatarState 'open'
        [void][VmDpi]::Save($h,"$dir/native-more.png",$false,$true)
        Send-AvatarKey 27 1
        Assert-AvatarState 'closed'
        Send-AvatarKey 13 28
        Assert-AvatarState 'open'
        Invoke-AvatarClick 600 650
        Assert-AvatarState 'closed'
        'Overflow passed'
    }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    python reference/avatar-compare.py
    if($LASTEXITCODE){throw 'Avatar comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
