param([switch]$StaticOnly)

. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Assert-ButtonTitle($expected){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $app.Refresh()
        if($app.MainWindowTitle -eq "Buttons/$expected"){return}
    }
    throw "Expected $expected, observed $($app.MainWindowTitle)"
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR='1'
    node reference/buttons.cjs
    if($LASTEXITCODE){throw 'React button checks failed'}
    $dir='.local/buttons'
    foreach($dark in 0,1){
        foreach($style in 'secondary','primary','outline','transparent','subtle'){
            foreach($variant in '0','1','0-circular','0-square'){
                $disabled=$variant -eq '1'
                $shape=if($variant.Length -gt 1){$variant.Substring(2)}else{'rounded'}
                @{dark=[bool]$dark;disabled=[bool]$disabled;appearance=$style;sample=$true;shape=$shape;'initial-check'=($shape -ne 'rounded')}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
                & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$dark-$style-$variant.png" gallery/only-buttons.slint
                if($LASTEXITCODE){throw 'Button render failed'}
            }
        }
    }
    python reference/button-compare.py
    if($LASTEXITCODE){throw 'Button comparisons failed'}
    if($StaticOnly){return}
    foreach($mode in 'enabled','disabled','disabled-focusable'){
        @{'triggers-only'=$true;disabled=($mode -eq 'disabled');'disabled-focusable'=($mode -eq 'disabled-focusable')}|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data $dir/state.json gallery/only-buttons.slint" -PassThru
        try{
            Assert-ButtonTitle '0//off'
            $h=$app.MainWindowHandle
            $count=0
            foreach($y in 26,132,238){
                $arrow=if($y -eq 26){801}else{837}
                $xs=38,220,408,579,754,$arrow
                $labels='FluentButton','ToggleButton','CompoundButton','MenuButton','SplitButton','Options'
                foreach($i in 0..5){
                    $x=$xs[$i]
                    Send-Pointer 512 $x $y
                    Send-Pointer 513 $x $y 1
                    Send-Pointer 514 $x $y
                    if($mode -eq 'enabled'){
                        $count++
                        $suffix=if($i -eq 1){'on'}else{'off'}
                        Assert-ButtonTitle "$count/$($labels[$i])/$suffix"
                    }
                    if($i -eq 1){
                        [StateInput]::Send($h,256,32,0x390001)
                        [StateInput]::Send($h,257,32,-1070006271)
                        if($mode -eq 'enabled'){
                            $count++
                            Assert-ButtonTitle "$count/ToggleButton/off"
                        }
                    }
                }
            }
            if($mode -ne 'enabled'){Start-Sleep -Milliseconds 160;Assert-ButtonTitle '0//off'}
            "Button actions $mode passed"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
