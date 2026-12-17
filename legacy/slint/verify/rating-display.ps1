param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_SCALE_FACTOR','RUFLUENT_LCD','RUFLUENT_SNAPSHOT_TEXT'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
try{
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_SCALE_FACTOR='1'
    $env:RUFLUENT_LCD='rgb'
    if(!$Replay){
        node reference/rating-display.cjs
        if($LASTEXITCODE){throw 'React capture failed'}
        node reference/rating-display.cjs --grayscale
        if($LASTEXITCODE){throw 'React grayscale capture failed'}
    }
    node reference/rating-wrap.cjs
    if($LASTEXITCODE){throw 'RatingDisplay layout mismatch'}
    node reference/rating-display-input.cjs
    if($LASTEXITCODE){throw 'Rating display text mismatch'}
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'Backend preparation failed'}
    $env:RUFLUENT_SNAPSHOT_TEXT=$null
    cargo run --locked --features tab-transition,slint/accessibility --bin rating-display --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'Compiled rating display failed'}
    foreach($profile in 'fractional','rgb'){
        $env:RUFLUENT_SNAPSHOT_TEXT=$profile
        & .local/text-cargo/debug/rating-display.exe
        if($LASTEXITCODE){throw "Snapshot verification failed for $profile"}
    }
    $env:RUFLUENT_SNAPSHOT_TEXT=$null
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
    $dir="$PWD/.local/rating-display"
    foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json).cases){
        $id=$case.id
        $app=Start-Process '.local/text-cargo/debug/rating-display.exe' -ArgumentList "$id" -WindowStyle Hidden -PassThru -RedirectStandardError "$dir/error.log"
        try{
            foreach($i in 1..50){
                Start-Sleep -Milliseconds 50
                $h=[VmDpi]::Fixture($app.Id,'RatingDisplay')
                if($h -ne [IntPtr]::Zero){break}
            }
            if($h -eq [IntPtr]::Zero){throw 'Window not found'}
            Start-Sleep -Milliseconds 200
            python -I reference/rating-display-uia.py $h $app.Id $id
            if($LASTEXITCODE){throw 'Rating display UIA mismatch'}
            if([VmDpi]::Save($h,"$dir/native-$id.png",$false,$true,$true) -eq 'pending'){throw 'Window not ready'}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    python reference/rating-wrap.py
    if($LASTEXITCODE){throw 'Wrapped rating text pixels failed'}
    python reference/rating-display.py --lcd
    if($LASTEXITCODE){throw 'Rating display pixels failed'}
    python reference/rating-display.py --rgb --compare-client
    if($LASTEXITCODE){throw 'RGB snapshot mismatch'}
    python reference/rating-display.py --fractional --grayscale
    if($LASTEXITCODE){throw 'Grayscale snapshot mismatch'}
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
