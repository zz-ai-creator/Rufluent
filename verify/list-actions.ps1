param([switch]$Replay,[ValidateSet(100,125,150)][int]$DpiPercent=100)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$repo=Split-Path $PSScriptRoot
$viewer="$repo/.local/text-cargo/debug/list-actions-lcd.exe"
$old=@{}
foreach($key in 'SLINT_SCALE_FACTOR','RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_STYLE','RUFLUENT_LCD'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
function Save-TableFrame($name) {

    $file="$dir/native-$dark-$name.png"
    foreach($attempt in 1..10){
        [void][VmDpi]::Save($h,$file,$false,$true,$true)
        if($name -ne 0){return}
        $frame=[Drawing.Bitmap]::new($file)
        try{
            $background=$frame.GetPixel(0,0).ToArgb()
            for($i=100;$i -lt 200;$i++){
                if($frame.GetPixel([int]($i*$scale),[int](168*$scale)).ToArgb() -ne $background){return}
            }
        }finally{$frame.Dispose()}
        Start-Sleep -Milliseconds 50
    }
    throw "First frame did not paint for case $dark"
}
function Assert-TableTitle($prefix) {
    foreach($n in 1..100){
        Start-Sleep -Milliseconds 20
        $app.Refresh()
        if($app.HasExited){throw "List process exited $($app.ExitCode)"}
        $handle=[VmDpi]::Fixture($app.Id,'List/')
        if([VmDpi]::Title($handle) -eq "List/$prefix"){return}
    }
    throw "Expected List/$prefix observed $([VmDpi]::Title($handle))"
}
try {
    Push-Location $repo
    $scale=$DpiPercent / 100.0
    $folder=if($DpiPercent -eq 100){'list-actions'}else{"list-actions-$DpiPercent"}
    $env:SLINT_SCALE_FACTOR=$scale.ToString([cultureinfo]::InvariantCulture)
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    $env:RUFLUENT_LCD='rgb'
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Background backend preparation failed'}
    cargo build --bin list-actions-lcd --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'List build failed'}
    if(!$Replay){
        node reference/list-actions.cjs $DpiPercent
        if($LASTEXITCODE){throw 'React reference failed'}
    }
    $dir="$repo/.local/$folder"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
        $dark=$case.id
        $run=[guid]::NewGuid().ToString("N")
        $lines=foreach($step in $case.steps){($step.key + ' ' + ($step.target -join ' ')).Trim()}
        [IO.File]::WriteAllLines("$dir/steps-$run.txt",[string[]]$lines,[Text.UTF8Encoding]::new($false))
        $app=Start-Process $viewer -WindowStyle Hidden -WorkingDirectory $repo -ArgumentList "$([int]$case.dark) $([int]$case.rtl) $($case.mode) $run .local/$folder" -PassThru
        try {
            $index=0
            foreach($step in $case.steps){
                $marker="$dir/ready-$run-$index"
                $deadline=[Diagnostics.Stopwatch]::StartNew()
                while(!(Test-Path -LiteralPath $marker)){
                    if($app.HasExited -or $deadline.ElapsedMilliseconds -gt 8000){throw "Missing frame $dark/$index"}
                    Start-Sleep -Milliseconds 15
                }
                $expected="$($step.active)/$([int]$step.focus)/$($step.state)/$($step.events)/$($step.sub)"
                Assert-TableTitle $expected
                $h=[VmDpi]::Fixture($app.Id,'List/')
                Save-TableFrame $index
                Remove-Item -LiteralPath $marker
                $index++
            }
            if(!$app.WaitForExit(4000) -or $app.ExitCode){throw "List replay failed"}
        }finally{
            if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
            Remove-Item -LiteralPath "$dir/steps-$run.txt" -ErrorAction SilentlyContinue
        }
    }
    python reference/list-actions.py $DpiPercent
    if($LASTEXITCODE){throw 'List comparison failed'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
