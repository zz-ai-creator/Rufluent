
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
function Save-CardFrame($name) {
    Start-Sleep -Milliseconds 80
    [void][VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
}
function Send-CardKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-CardTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Card/$prefix"){return}
    }
    throw "Expected Card/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/card-action.cjs
    if($LASTEXITCODE){throw 'React card-action failed'}
    $dir="$repo/.local/card-action"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object dark,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/card-action/state.json gallery/only-card-action.slint" -PassThru
        try{
            Assert-CardTitle "/2/-1/136-176-228"
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-CardFrame base
            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            $n=0
            foreach($step in $case.steps){
                if($step.key.StartsWith('float')){
                    $b=$case.boxes[[int]$step.key.Substring(5)][1]
                    $x=$b[1]+12
                    $y=$b[2]+12
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                }elseif($step.key.StartsWith('click')){
                    $i=[int]$step.key.Substring(5)
                    $box=$case.boxes[$i][0]
                    $x=$box[1]+40
                    $y=$box[2]+40
                    Send-Pointer 512 $x $y
                    if(!$i){Save-CardFrame hover}
                    Send-Pointer 513 $x $y 1
                    if(!$i){Save-CardFrame pressed}
                    Send-Pointer 514 $x $y
                }else{
                    $key=$keys[$step.key]
                    Send-CardKey $key[0] $key[1]
                    Send-CardKey $key[0] $key[1] $true
                }
                $mask=0
                foreach($id in $step.selected){$mask=$mask -bor (1 -shl $id)}
                $target=if($step.focus){$step.focus.Split(' ')[1]}else{-1}
                $heights=if($mask -band 1){$case.heights -join '-'}else{'136-176-228'}
                Assert-CardTitle "$($step.log)/$mask/$target/$heights"
                $n++
                if($n -eq 1){Save-CardFrame focus}
                if($n -eq 7){Save-CardFrame selected}
            }
            Send-Pointer 512 1 1
            Save-CardFrame clicked
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/card-action.py
    if($LASTEXITCODE){throw 'Card comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
