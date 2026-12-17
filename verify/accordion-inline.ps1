param([switch]$Replay,[ValidateSet(100,125,150,175,200)][int]$Dpi=100)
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
function Save-AccordionFrame($name) {
    Start-Sleep -Milliseconds 80
    $result=[VmDpi]::Save($h,"$dir/native-$dark-$name.png",$false,$true,$true)
    if($result -eq "pending"){throw "Frame unavailable for $dark/$name"}
}
function Send-AccordionKey($key,$scan,$up=$false) {
    $code=($scan -shl 16) -bor 1
    if($up){[StateInput]::Send($h,257,$key,($code -bor -1073741824))}
    else{[StateInput]::Send($h,256,$key,$code)}
}
function Assert-AccordionTitle($prefix) {
    foreach($n in 1..25){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.HasExited){throw "Viewer exited $($app.ExitCode). $(Get-Content $dir/viewer.log -Tail 8)"}
        if($h -eq [IntPtr]::Zero){$h=[VmDpi]::Fixture($app.Id,'Accordion/')}
        if([VmDpi]::Title($h) -like "Accordion/$prefix"){return}
    }
    throw "Expected Accordion/$prefix observed $([VmDpi]::Title($h))"
}
try {
    Push-Location $repo
    $scale=$Dpi/100.0
    $env:SLINT_SCALE_FACTOR=$scale.ToString([Globalization.CultureInfo]::InvariantCulture)
    $folder=if($Dpi -eq 100){'accordion-inline'}else{"accordion-inline-$Dpi"}
    if(!$Replay){
        node reference/accordion-inline.cjs $Dpi
        if($LASTEXITCODE){throw 'React accordion-inline failed'}
    }
    $dir="$repo/.local/$folder"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $case|Select-Object scheme,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
        $app=Start-Process $viewer -RedirectStandardError "$dir/viewer.log" -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/$folder/state.json gallery/only-accordion-inline.slint" -PassThru
        try{
            $h=[IntPtr]::Zero
            Assert-AccordionTitle "*//*"
            $h=[VmDpi]::Fixture($app.Id,'Accordion/')
            [VmDpi]::AvoidHover($h)
            Start-Sleep -Milliseconds 210
            Send-Pointer 512 2 2
            Save-AccordionFrame base
            $keys=@{Tab=@(9,15);Enter=@(13,28);Space=@(32,57);Home=@(36,71);End=@(35,79);ArrowDown=@(40,80);ArrowUp=@(38,72);ArrowLeft=@(37,75);ArrowRight=@(39,77)}
            $n=0
            foreach($step in $case.steps){
                $key=$keys[$step.key]
                Send-AccordionKey $key[0] $key[1]
                Send-AccordionKey $key[0] $key[1] $true
                Assert-AccordionTitle "$($step.focus)/$($step.log)/$($step.open)"
                $n++
                if($n -eq 4){Start-Sleep -Milliseconds 240;Save-AccordionFrame middle}
                if($n -eq 6){Start-Sleep -Milliseconds 240;Save-AccordionFrame expanded}
            }
            Start-Sleep -Milliseconds 240
            Save-AccordionFrame final
            foreach($click in $case.pointer){
                Send-Pointer 512 ([int]($click.x*$scale)) ([int]($click.y*$scale))
                Send-Pointer 513 ([int]($click.x*$scale)) ([int]($click.y*$scale)) 1
                Send-Pointer 514 ([int]($click.x*$scale)) ([int]($click.y*$scale))
                Assert-AccordionTitle "*/$($click.log)/$($click.open)"
                Start-Sleep -Milliseconds 270
            }
            Save-AccordionFrame clicked
        }finally{[StateInput]::Restore();if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/accordion-inline.py $Dpi
    if($LASTEXITCODE){throw 'Accordion comparison failed'}
}finally{$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
