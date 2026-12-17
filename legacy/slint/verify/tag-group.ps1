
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
function Send-TagKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-TagTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Tags/$prefix"){return}
    }
    throw "Expected Tags/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/tag-group.cjs
    if($LASTEXITCODE){throw 'React tags failed'}
    $dir="$repo/.local/tag-group"
    $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);ArrowLeft=@(37,75);ArrowRight=@(39,77);Delete=@(46,83);Backspace=@(8,14)}
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $case|Select-Object dark,rtl,circular|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        foreach($attempt in 1..3){
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/tag-group/state.json gallery/only-tag-group.slint" -PassThru
        try{
            Assert-TagTitle '*'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 200
            $j=0
            foreach($step in $case.steps){
                $j++
                if($step.point){
                    $x,$y=$step.point
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    Send-Pointer 512 300 145
                }else{
                $key=$keys[$step.key]
                Send-TagKey $key[0] $key[1]
                Send-TagKey $key[0] $key[1] $true
                }
                Start-Sleep -Milliseconds 45
                if($step.key -eq 'bp'){$expected="*/$($step.events)"}
                else{$expected="$($step.part)/$($step.events)"}
                Assert-TagTitle $expected
                Start-Sleep -Milliseconds 45
                [void][VmDpi]::Save($h,"$dir/native-$($case.id)-$j.png",$false,$true)
                Assert-TagTitle $expected
            }
            break
        }catch{
            if($attempt -eq 3 -or $_.Exception.Message -notmatch ' observed Tags//'){throw}
            Write-Warning "Focus lost during case $($case.id), replaying full case"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
        }
    }
    python reference/tag-group.py
    if($LASTEXITCODE){throw 'Tag group comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
