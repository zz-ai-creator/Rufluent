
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
function Save-AppFrame($name) {
    Start-Sleep -Milliseconds 90
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-AppKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-AppTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "App/$prefix"){return}
    }
    throw "Expected App/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/nav-app.cjs
    if($LASTEXITCODE){throw 'React nav-app failed'}
    $dir="$repo/.local/nav-app"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        @{dark=$case.dark;rtl=$case.rtl;small=$case.small}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/nav-app/state.json gallery/only-nav-app.slint" -PassThru
        try{
            Assert-AppTitle "/"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2

            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            Save-AppFrame base
            foreach($step in $case.steps){
                if($step.key -is [string]){
                    $key=$keys[$step.key]
                    Send-AppKey $key[0] $key[1]
                    Send-AppKey $key[0] $key[1] $true
                    Assert-AppTitle "$($step.focus)/$($step.events)"
                    if($step.key -eq 'Tab'){
                        $index=0
                        foreach($box in $case.boxes){
                            if($box[0] -eq $step.focus){Save-AppFrame "focus$index";break}
                            $index++
                        }
                    }
                }else{
                    $i=$step.key
                    if($i -eq 0){Save-AppFrame focus}
                    $b=$case.boxes[$i]
                    $x=[int]($b[1]+$b[3]/2)
                    $y=[int]($b[2]+$b[4]/2)
                    Send-Pointer 512 $x $y
                    Save-AppFrame "hover$i"
                    Send-Pointer 513 $x $y 1
                    Save-AppFrame "press$i"
                    Send-Pointer 514 $x $y
                    Assert-AppTitle "*/$($step.events)"
                }
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/nav-app.py
    if($LASTEXITCODE){throw 'App comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
