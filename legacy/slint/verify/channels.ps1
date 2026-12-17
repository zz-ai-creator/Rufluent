
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$false
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Save-ChannelsFrame($name) {
    Start-Sleep -Milliseconds 80
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-ChannelsKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-ChannelsTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Channels/$prefix"){return}
    }
    throw "Expected Channels/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/channels.cjs
    if($LASTEXITCODE){throw 'React channels failed'}
    $dir="$repo/.local/channels"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;vertical=$case.vertical;square=$case.square}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/channels/state.json gallery/only-channels.slint" -PassThru
        try{
            Assert-ChannelsTitle "216/65/80/42/0"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-ChannelsFrame base
            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            $drag=$false; $saved=$false
            foreach($step in $case.steps){
                if($step.key -is [string]){
                    $key=$keys[$step.key]
                    Send-ChannelsKey $key[0] $key[1]
                    Send-ChannelsKey $key[0] $key[1] $true
                }else{
                    if(!$saved){Save-ChannelsFrame final; $saved=$true}
                    $x,$y,$t=$step.key
                    if($null -ne $t){
                        if(!$drag){Save-ChannelsFrame clicked; $drag=$true}
                        if($t -eq 0.1){
                            Send-Pointer 512 $x $y
                            Send-Pointer 513 $x $y 1
                        }else{
                            Send-Pointer 512 $x $y 1
                            if($t -eq 0.95){Send-Pointer 514 $x $y}
                        }
                        Assert-ChannelsTitle $step.title
                        continue
                    }
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                }
                Assert-ChannelsTitle $step.title
            }
            Send-Pointer 512 1 1
            Save-ChannelsFrame drag
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/channels.py
    if($LASTEXITCODE){throw 'Channels comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
