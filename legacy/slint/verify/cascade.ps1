param([switch]$PrivateDesktop,[switch]$Replay,[switch]$Fractional,[ValidateSet(100,125,150,175,200)][int]$Scale=100)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!$PrivateDesktop){
    if($Fractional){
        Push-Location (Split-Path $PSScriptRoot)
        try {
            python -I tools/windows-lcd.py
            if($LASTEXITCODE){throw 'Backend preparation failed'}
            cargo build --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo --bin cascade-window
            if($LASTEXITCODE){throw 'Cascade window build failed'}
        }finally{Pop-Location}
    }
    $previousFractional=$env:CASCADE_FRACTIONAL
    $previous=$env:CASCADE_SCALE
    $previousReplay=$env:CASCADE_REPLAY
    try {
        $env:CASCADE_FRACTIONAL=[int]$Fractional.IsPresent
        $env:CASCADE_SCALE=$Scale
        $env:CASCADE_REPLAY=[int]$Replay.IsPresent
        python "$PSScriptRoot/../reference/select-desktop.py" cascade
    }finally{$env:CASCADE_FRACTIONAL=$previousFractional;$env:CASCADE_SCALE=$previous;$env:CASCADE_REPLAY=$previousReplay}
    if($LASTEXITCODE){throw "Cascade verification failed on the private desktop"}
    return
}
if($env:CASCADE_SCALE){$Scale=[int]$env:CASCADE_SCALE}
$FocusOnly=$true
. "$PSScriptRoot/window-input.ps1"
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$old=$env:SLINT_SCALE_FACTOR
function Assert-MenuState($state){
    foreach($n in 1..50){
        Start-Sleep -Milliseconds 25
        $h=[VmDpi]::Fixture($app.Id,'Menu/')
        if([VmDpi]::Title($h) -like "Menu/$state"){return}
    }
    throw "Expected $state, observed $([VmDpi]::Title($h))"
}
function Send-MenuKey($key,$scan){
    $code=($scan -shl 16) -bor 1
    [StateInput]::Send($h,256,$key,$code)
    [StateInput]::Send($h,257,$key,($code -bor -1073741824))
}
function Send-CascadePointer($msg,$x,$y,$pressed=0){
    Send-Pointer $msg ([int]($x*$Scale/100)) ([int]($y*$Scale/100)) $pressed
}
function Invoke-MenuClick($x,$y){
    Send-CascadePointer 512 $x $y
    Send-CascadePointer 513 $x $y 1
    Send-CascadePointer 514 $x $y
}
try{
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR=($Scale/100).ToString([Globalization.CultureInfo]::InvariantCulture)
    if($env:CASCADE_REPLAY -ne '1'){
        node reference/cascade.cjs
        if($LASTEXITCODE){throw 'React menu failed'}
    }
    foreach($rtl in 0,1){
     $forward=if($rtl){@(37,0x14b)}else{@(39,0x14d)}
     $back=if($rtl){@(39,0x14d)}else{@(37,0x14b)}
     foreach($dark in 0,1){
      foreach($edge in 0,1){
        @{dark=[bool]$dark;edge=[bool]$edge;rtl=[bool]$rtl}|ConvertTo-Json|Write-VmUtf8 .local/menu/state.json
        $profileName='native'
        if($env:CASCADE_FRACTIONAL -eq '1'){
            $env:SLINT_BACKEND='winit-skia-software'
            $env:RUFLUENT_LCD='fractional'
            $profileName='fractional'
            $app=Start-Process "$repo/.local/text-cargo/debug/cascade-window.exe" -WindowStyle Hidden -ArgumentList "$dark $edge $rtl" -PassThru
        }else{
            $app=Start-Process $viewer -WindowStyle Hidden -ArgumentList '--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/menu/state.json gallery/only-cascade.slint' -PassThru
        }
        try{
            Assert-MenuState '0/-1/none'
            $h=[VmDpi]::Fixture($app.Id,'Menu/')
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 180
            $x=if($edge -ne $rtl){552}else{66}
            Invoke-MenuClick $x 47
            Assert-MenuState '1/-1/none'
            Send-MenuKey 27 1
            Assert-MenuState '0/-1/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '1/0/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '1/1/none'
            Send-MenuKey @forward
            Assert-MenuState '2/0/none'
            Send-MenuKey 40 0x150
            Assert-MenuState '2/1/none'
            Send-MenuKey @forward
            Assert-MenuState '3/0/none'
            Send-MenuKey @back
            Assert-MenuState '2/1/none'
            Send-MenuKey 27 1
            Assert-MenuState '1/1/none'
            Send-MenuKey 27 1
            Assert-MenuState '0/-1/none'
            Invoke-MenuClick $x 47
            Assert-MenuState '1/-1/none'
            Start-Sleep -Milliseconds 120
            Send-CascadePointer 512 $x 117
            Start-Sleep -Milliseconds 50
            Send-CascadePointer 512 $x 119
            Assert-MenuState '2/-1/none'
            $mid=if($edge -ne $rtl){343}else{256}
            Send-CascadePointer 512 $mid 156
            Start-Sleep -Milliseconds 50
            Send-CascadePointer 512 $mid 158
            Assert-MenuState '3/-1/none'
            $id=$dark+2*$edge+4*$rtl
            [VmDpi]::Save($h,"$repo/.local/menu/$Scale/cascade-$profileName-$id.png",$false,$true)
            $leaf=if($rtl){158}else{440}
            Invoke-MenuClick $leaf 197
            Assert-MenuState '0/-1/webm'
            "Cascade passed dark=$dark edge=$edge rtl=$rtl"
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
      }
    }
     }
    python reference/cascade-compare.py
    if($LASTEXITCODE){throw 'Cascade comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
