param([switch]$Memory,[switch]$Perf,[switch]$Replay,[switch]$Alpha,[ValidateSet('1','1.25','1.5','2')][string]$Scale='1')

. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
$viewer=if($env:SLINT_VIEWER){$env:SLINT_VIEWER}else{"$repo/.local/bin/slint-viewer.exe"}
$backend=$env:SLINT_BACKEND
$style=$env:SLINT_STYLE
$old=$env:SLINT_SCALE_FACTOR
try {
    Push-Location $repo
    $env:SLINT_SCALE_FACTOR=$Scale
    $flags=@()
    if($Alpha){$flags+='--alpha'}
    if(!$Replay -and !$Perf -and !$Memory){
        node reference/image.cjs @flags
        if($LASTEXITCODE){throw 'Image reference failed'}
    }
    node reference/image-bitmap.cjs @flags
    if($LASTEXITCODE){throw 'Bitmap Gallery generation failed'}
    $dir=if($Alpha){"$repo/.local/image-alpha"}else{"$repo/.local/image"}
    $dir+=@{ "1"=""; "1.25"="-125"; "1.5"="-150"; "2"="-200" }[$Scale]
    if($Scale -ne '1' -or $Perf -or $Memory){
        $env:SLINT_BACKEND='winit-skia-software'
        $env:SLINT_STYLE='fluent'
        # Do not bake a fixed DPI into Slint macro output.
        $env:SLINT_SCALE_FACTOR=$null
        cargo build --features image-window --locked --bin image-window --manifest-path verify/text-window/Cargo.toml --target-dir .local/text-cargo
        if($LASTEXITCODE){throw 'Image build failed'}
        $env:SLINT_SCALE_FACTOR=$Scale
        if($Memory){
            'scale,shadow,private_bytes,working_set_bytes'
            foreach($factor in '1','1.25','1.5','2'){
                $env:SLINT_SCALE_FACTOR=$factor
                foreach($on in 0,1,1,0,0,1){
                    $child=[Diagnostics.Process]::new()
                    $started=$false
                    try{
                        $child.StartInfo.FileName=(Resolve-Path .local/text-cargo/debug/image-window.exe).Path
                        $child.StartInfo.UseShellExecute=$false
                        $child.StartInfo.RedirectStandardInput=$true
                        $child.StartInfo.RedirectStandardOutput=$true
                        $child.StartInfo.Arguments='. --memory'
                        if($on){$child.StartInfo.Arguments+=' --shadow'}
                        if(!$child.Start()){throw 'Image memory probe failed to start'}
                        $started=$true
                        $ready=$child.StandardOutput.ReadLineAsync()
                        if(!$ready.Wait(8000) -or $ready.Result -ne 'ready'){throw 'Image probe did not become ready'}
                        $child.Refresh()
                        "$factor,$on,$($child.PrivateMemorySize64),$($child.WorkingSet64)"
                        $child.StandardInput.Close()
                        if(!$child.WaitForExit(2000) -or $child.ExitCode){throw 'Image probe failed to exit'}
                    }finally{
                        if($started -and !$child.HasExited){$child.Kill();$child.WaitForExit()}
                        $child.Dispose()
                    }
                }
            }
            return
        }
        if($Perf){
            'scale,shadow,median_ms,p95_ms'
            foreach($factor in '1','1.25','1.5','2'){
                $env:SLINT_SCALE_FACTOR=$factor
                & .local/text-cargo/debug/image-window.exe $dir --perf
                if($LASTEXITCODE){throw 'Image timing failed'}
            }
            return
        }
        & .local/text-cargo/debug/image-window.exe $dir @flags
        if($LASTEXITCODE){throw 'Image capture failed'}
    }else{
        foreach($case in (Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json)){
            $view=if($case.bitmap){"$dir/bitmap.slint"}else{"gallery/only-image.slint"}
            $case|Select-Object scheme,bordered,shadow,rtl|ConvertTo-Json|Write-VmUtf8 "$dir/state.json"
            & $viewer --edition 1.19 --style fluent --backend winit-skia-software --load-data "$dir/state.json" --screenshot "$dir/native-$($case.id).png" $view
            if($LASTEXITCODE){throw 'Image render failed'}
        }
    }
    python -I reference/image.py @flags
    if($LASTEXITCODE){throw 'Image comparison failed'}
}finally{$env:SLINT_BACKEND=$backend;$env:SLINT_STYLE=$style;$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
