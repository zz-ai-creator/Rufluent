param([switch]$Reset)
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
    $params=@(if($Reset){'--reset'})
    $file=if($Reset){'reset.json'}else{'motion.json'}
    $expected=if($Reset){'drag1-p-click2-autoplay3-s'}else{'drag1-p-autoplay2-s'}
    $end=if($Reset){3}else{2}
    node reference/carousel-motion.cjs @params
    if($LASTEXITCODE){throw 'React playback failed'}
    $dir="$repo/.local/carousel"
    foreach($case in (Read-VmUtf8 "$dir/$file" -Raw|ConvertFrom-Json)){
        if($case.log -ne $expected){throw "Unexpected React sequence $($case.log)"}
        @{rtl=$case.rtl;exercise=$true;overlay=$case.overlay;expanded=$case.expanded;wide=$case.wide}|ConvertTo-Json|Write-VmUtf8 "$dir/exercise.json"
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/carousel/exercise.json gallery/only-carousel.slint" -PassThru
        try{
            Assert-TableTitle '-1/0/'
            $h=$app.MainWindowHandle
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            $x=$case.left
            $play=$case.px
            Send-Pointer 512 $x $case.y
            Send-Pointer 513 $x $case.y 1
            foreach($j in 1..12){
                $at=$x+(400-2*$x)*$j/12
                Send-Pointer 512 $at $case.y 1
                Start-Sleep -Milliseconds 30
            }
            Start-Sleep -Milliseconds 150
            Send-Pointer 514 $at $case.y
            Assert-TableTitle '-1/1/drag1'
            Start-Sleep -Milliseconds 400
            Send-Pointer 512 $play $case.py
            Send-Pointer 513 $play $case.py 1
            Send-Pointer 514 $play $case.py
            Assert-TableTitle '0/1/drag1-p'
            if($Reset){
                Start-Sleep -Milliseconds 700
                Send-Pointer 512 $case.mx $case.my
                Send-Pointer 513 $case.mx $case.my 1
                Send-Pointer 514 $case.mx $case.my
                $focus=if($case.rtl){4}else{6}
                Assert-TableTitle "$focus/2/drag1-p-click2"
                Start-Sleep -Milliseconds 730
                Assert-TableTitle "$focus/2/drag1-p-click2"
                Start-Sleep -Milliseconds 450
                Assert-TableTitle "$focus/3/drag1-p-click2-autoplay3"
            }else{
                Start-Sleep -Milliseconds 1190
                Assert-TableTitle '0/2/drag1-p-autoplay2'
            }
            Send-Pointer 512 $play $case.py
            Send-Pointer 513 $play $case.py 1
            Send-Pointer 514 $play $case.py
            Assert-TableTitle "0/$end/$($case.log)"
            Start-Sleep -Milliseconds 1500
            Assert-TableTitle "0/$end/$($case.log)"
            Write-Output "$($case.layout) RTL=$($case.rtl) $($case.log)"
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
