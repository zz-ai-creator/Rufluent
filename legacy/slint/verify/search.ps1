param([switch]$Rtl)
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
function Assert-SearchState($state){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.MainWindowTitle -like "Search/$state"){return}
    }
    throw "Expected $state, observed $($app.MainWindowTitle)"
}
function Send-SearchKey($key,$scan){
    $code=($scan -shl 16) -bor 1
    [StateInput]::Send($h,256,$key,$code)
    [StateInput]::Send($h,257,$key,($code -bor -1073741824))
}
function Invoke-SearchClick($x,$y){
    Send-Pointer 512 $x $y
    Send-Pointer 513 $x $y 1
    Send-Pointer 514 $x $y
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    $flags=@()
    $dir="$repo/.local/search"
    $clearX=493
    if($Rtl){$flags+='--rtl';$dir+='-rtl';$clearX=295}
    node reference/search.cjs @flags
    if($LASTEXITCODE){throw 'React SearchBox failed'}
    foreach($dark in 0,1){
        foreach($style in 'outline','underline','filled-darker','filled-lighter'){
            @{rtl=[bool]$Rtl;dark=[bool]$dark;appearance=$style}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data `"$dir/state.json`" gallery/only-search.slint" -PassThru
            try{
                Assert-SearchState '0/'
                $h=$app.MainWindowHandle
                [VmDpi]::AvoidHover($h)
                Start-Sleep -Milliseconds 240
                [void][VmDpi]::Save($h,"$dir/native-$dark-$style.png",$false,$true)
                Invoke-SearchClick 342 144
                Send-SearchKey 65 30
                Start-Sleep -Milliseconds 100
                Assert-SearchState '0/'
                Invoke-SearchClick 342 88
                Send-Pointer 512 2 2
                Start-Sleep -Milliseconds 240
                [void][VmDpi]::Save($h,"$dir/focus-native-$dark-$style.png",$false,$true)
                Send-SearchKey 27 1
                Assert-SearchState '1/1/1/'
                Send-SearchKey 65 30
                Assert-SearchState '2/1/1/a'
                Invoke-SearchClick $clearX 88
                Assert-SearchState '3/1/1/'
                Send-SearchKey 66 48
                Assert-SearchState '4/1/1/b'
                Send-SearchKey 13 28
                Assert-SearchState '4/submitted/b'
                Invoke-SearchClick 342 200
                Invoke-SearchClick $clearX 200
                Send-SearchKey 27 1
                Start-Sleep -Milliseconds 70
                Assert-SearchState '4/submitted/b'
                Invoke-SearchClick 342 32
                Start-Sleep -Milliseconds 80
                Invoke-SearchClick $clearX 32
                Assert-SearchState '5/1/0/'
                Send-SearchKey 27 1
                Start-Sleep -Milliseconds 80
                Assert-SearchState '5/1/0/'
                "SearchBox passed $dark $style"
            }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    python -I reference/search-compare.py @flags
    if($LASTEXITCODE){throw 'SearchBox comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
