param([switch]$Images,[switch]$Overlay,[switch]$Groups,[switch]$Elevated,[switch]$Mixed,[switch]$Resize)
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
function Save-TableFrame($name) {
    Start-Sleep -Milliseconds 365
    $file="$dir/native-$dark-$name.png"
    foreach($attempt in 1..10){
        [void][VmDpi]::Save($h,$file,$false,$true,$true)
        if($name -ne 0){return}
        $frame=[Drawing.Bitmap]::new($file)
        try{
            $background=$frame.GetPixel(0,0).ToArgb()
            for($i=40;$i -lt 360;$i++){
                if($frame.GetPixel($i,44).ToArgb() -ne $background){return}
            }
        }finally{$frame.Dispose()}
        Start-Sleep -Milliseconds 50
    }
    throw "First frame did not paint for case $dark"
}
function Send-TableKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Get-CarouselTitle($step) {
    $title="$($step.active)/$($step.state)/$($step.events)"
    if($Mixed){
        $members=$step.groups[$step.state]
        if(!$members.Count){throw "No React group for $($step.state)"}
        $title+="/$($step.count)/$($members[0])/$($members.Count)"
    }
    return $title
}
function Assert-TableTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.MainWindowTitle -like "Carousel/$prefix"){return}
    }
    throw "Expected Carousel/$prefix observed $($app.MainWindowTitle)"
}
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    if($Resize){$Mixed=$true}
    if($Mixed -and $Elevated){throw 'Mixed already exercises both appearances'}
    if($Elevated -or $Mixed){$Groups=$true}
    $suite='carousel'
    if($Overlay){$suite+='-overlay'}
    if($Images){$suite+='-images'}
    $params=@(if($Images){'--images'};if($Overlay){'--overlay'})
    if($Groups){
        if($Images -or $Overlay){throw 'Grouped fixtures use inline navigation'}
        $suite=if($Resize){'carousel-resize'}elseif($Mixed){'carousel-mixed'}elseif($Elevated){'carousel-elevated'}else{'carousel-groups'}
        $params=@(if($Resize){'--resize'}elseif($Mixed){'--mixed'}elseif($Elevated){'--elevated'})
        node reference/carousel-groups.cjs @params
    }else{node reference/carousel.cjs @params}
    if($LASTEXITCODE){throw 'React reference failed'}
    $dir="$repo/.local/$suite"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        if([bool]$case.images -ne [bool]$Images){throw 'Wrong React carousel variant'}
        $dark=$case.id
        if($Groups){
            if(!$Mixed -and [bool]$case.elevated -ne [bool]$Elevated){throw 'Wrong group appearance'}
            $config=@{resize=[bool]$Resize;elevated=[bool]$case.elevated;dark=$case.dark;rtl=$case.rtl;wide=$false;play=$false;circular=$case.circular;brand=$case.brand;
              batch=$case.groupSize;align=$case.align;whitespace=$case.whitespace;testing=$true}
            if($Mixed){$config.widths=$case.cardWidth}else{$config.extent=$case.cardWidth}
            $config|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        }else{
            $case|Select-Object dark,rtl,wide,circular,brand,play,images,overlay,expanded,@{Name='testing';Expression={$true}}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        }
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/$suite/state.json gallery/only-carousel.slint" -PassThru
        try {
            Assert-TableTitle (Get-CarouselTitle $case.steps[0])
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Send-Pointer 512 2 2
            Start-Sleep -Milliseconds 150
            $index=0
            $keys=@{ArrowLeft=@(37,331);ArrowRight=@(39,333);ArrowUp=@(38,328);ArrowDown=@(40,336);Home=@(36,327);End=@(35,335);PageUp=@(33,329);PageDown=@(34,337);Space=@(32,57);Tab=@(9,15);Enter=@(13,28);Escape=@(27,1)}
            foreach($step in $case.steps){
                if($null -ne $step.target){
                    $x,$y=$step.target
                    if($step.key -in 'move','click'){Send-Pointer 512 $x $y}
                    if($step.key -in 'down','click'){Send-Pointer 513 $x $y 1}
                    if($step.key -in 'up','click'){Send-Pointer 514 $x $y;Start-Sleep -Milliseconds 45;Send-Pointer 512 $x $y}
                }elseif($step.key -ne 'base'){
                    $shift=$step.key -eq 'Shift+Tab'
                    if($shift){Send-TableKey 16 42}
                    $pair=$keys[$step.key.Replace("Shift+","")]
                    Send-TableKey $pair[0] $pair[1]
                    Send-TableKey $pair[0] $pair[1] $true
                    if($shift){Send-TableKey 16 42 $true}
                }
                $expected=Get-CarouselTitle $step
                Assert-TableTitle $expected
                Save-TableFrame $index
                $index++
            }
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    if($Groups){python reference/carousel-groups.py @params}else{python reference/carousel.py @params}
    if($LASTEXITCODE){throw 'Carousel comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
