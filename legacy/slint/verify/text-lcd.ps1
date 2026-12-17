param([ValidateSet('tree','tree-search','tree-select')][string]$Tree,[ValidateSet('motion','themes','wrap')][string]$Spinner,[ValidateSet('label','field-wrap','field-messages','field-themes','field-controls','tag-picker-wrap','tag-picker-themes')][string]$Form,[switch]$Persona,[switch]$Replay,[switch]$Mixed,[switch]$Control)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
$repo=Split-Path $PSScriptRoot
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$old=@{}
foreach($key in 'RUFLUENT_BACKGROUND_TEST','SLINT_BACKEND','SLINT_STYLE','SLINT_SCALE_FACTOR','RUFLUENT_LCD'){
    $old[$key]=[Environment]::GetEnvironmentVariable($key)
}
Push-Location $repo
try{
    $env:SLINT_SCALE_FACTOR='1'
    $env:RUFLUENT_BACKGROUND_TEST='1'
    $env:SLINT_BACKEND='winit-skia-software'
    $env:SLINT_STYLE='fluent'
    $profile=if($Control){'text-control'}else{'text-lcd'}
    $d=(New-Item -ItemType Directory -Force ".local/$profile").FullName
    $picker=$Form -in 'tag-picker-wrap','tag-picker-themes'
    $binary=if($picker){'tag-picker-lcd'}elseif($Tree){'tree-lcd'}elseif($Spinner){'spinner-lcd'}elseif($Form -eq 'field-controls'){'field-controls-lcd'}elseif($Form){'form-lcd'}else{'text-lcd'}
    if($Tree){
        if($Form -or $Persona -or $Mixed -or $Spinner){throw 'Select a single Gallery per run'}
        if(!$Replay){
            if($Tree -eq 'tree-select'){node reference/tree-select.cjs}
            elseif($Tree -eq 'tree-search'){node reference/tree.cjs --search}
            else{node reference/tree.cjs}
            if($LASTEXITCODE){throw 'Tree baseline failed'}
        }
    }elseif($Spinner){
        if($Form -or $Persona -or $Mixed){throw 'Select a single Gallery per run'}
        $source=if($Spinner -eq 'motion'){'spinner'}else{"spinner-$Spinner"}
        $opts=@()
        if($Spinner -ne 'motion'){$opts+="--$Spinner"}
        if(!$Replay){
            node reference/spinner.cjs @opts
            if($LASTEXITCODE){throw 'React spinner baseline failed'}
            if($Spinner -ne 'wrap'){
                node reference/spinner.cjs @opts --grayscale
                if($LASTEXITCODE){throw 'Chrome spinner control failed'}
            }
        }
    }elseif($Form){
        if($Persona -or $Mixed){throw 'Select a single Gallery per run'}
        if($Form -eq 'field-controls'){
            node tools/provider.cjs gallery/only-field-controls.slint.in --check
            if($LASTEXITCODE){throw 'Stale provider bindings'}
        }
        $source=if($picker){'tag-picker-wrap'}elseif($Form -eq 'field-messages'){'field-wrap'}else{$Form}
        $opts=@()
        if($Form -eq 'tag-picker-themes'){$opts+='--themes'}
        if($Form -eq 'field-messages'){$opts+='--messages'}
        if(!$Replay){
            node "reference/$source.cjs" @opts
            if($LASTEXITCODE){throw 'React form baseline failed'}
            if(!$picker -and $source -notin 'field-themes','field-controls'){
                node "reference/$source.cjs" @opts --diagnose-grayscale
                if($LASTEXITCODE){throw 'Chrome form control failed'}
            }
        }
        if($picker){
            foreach($check in 'boxes','labels'){
                node "reference/tag-picker-$check.cjs" @opts
                if($LASTEXITCODE){throw "TagPicker $check geometry failed"}
            }
        }
    }elseif(!$Replay){
        if($Persona){
            node reference/persona.cjs --themes
            if($LASTEXITCODE){throw 'Persona baseline failed'}
            node reference/persona.cjs --themes --grayscale
            if($LASTEXITCODE){throw 'Persona grayscale baseline failed'}
        }
        node reference/text.cjs
        if($LASTEXITCODE){throw 'React baseline failed'}
        node reference/text.cjs --grayscale
        if($LASTEXITCODE){throw 'Chrome grayscale baseline failed'}
        node reference/persona-mixed.cjs
        if($LASTEXITCODE){throw 'Mixed reference failed'}
    }
    python -I tools/windows-lcd.py
    if($LASTEXITCODE){throw 'LCD preparation failed'}
    $features=@()
    if($Tree){$features+=@('--features','tree-uia')}
    cargo build @features --bin $binary --locked --manifest-path verify/text-lcd/Cargo.toml --target-dir .local/text-cargo
    if($LASTEXITCODE){throw 'LCD build failed'}
    function Save-TextWindow($id,$file){
        $app=Start-Process ".local/text-cargo/debug/$binary.exe" -ArgumentList "$id" -WindowStyle Hidden -PassThru
        try{
            foreach($attempt in 1..60){
                Start-Sleep -Milliseconds 50
                $app.Refresh()
                if($app.HasExited){throw 'Text window closed'}
                if($app.MainWindowHandle -ne [IntPtr]::Zero){break}
            }
            if($app.MainWindowHandle -eq [IntPtr]::Zero){throw 'Missing text window'}
            Start-Sleep -Milliseconds 350
            foreach($attempt in 1..10){
                $app.Refresh()
                $result=[VmDpi]::Save($app.MainWindowHandle,$file,$false,$true,($id -match '^[0-5]$'))
                if($result -ne 'pending'){
                    # A window handle may exist before the first frame. Every fixture
                    # has visible ink in its first row, independent of theme or score.
                    $bitmap=[Drawing.Bitmap]::new($file)
                    try{
                        $bg=$bitmap.GetPixel(0,0).ToArgb()
                        $ready=$false
                        for($y=0;$y -lt 45 -and !$ready;$y+=2){
                            for($x=0;$x -lt $bitmap.Width;$x+=2){
                                if($bitmap.GetPixel($x,$y).ToArgb() -ne $bg){$ready=$true;break}
                            }
                        }
                    }finally{$bitmap.Dispose()}
                    if($ready){break}
                    $result='pending'
                }
                Start-Sleep -Milliseconds 100
            }
            if($result -eq 'pending'){throw 'Missing client frame'}
        }finally{if(!$app.HasExited){$app.Kill();$app.WaitForExit()}}
    }
    $env:RUFLUENT_LCD=if($Control){'off'}else{'rgb'}
    if($Tree){
        & "$PSScriptRoot/native-replay.ps1" -Suite $Tree -TreeProfile $profile
    }elseif($Spinner){
        New-Item -ItemType Directory -Force "$d/$source"|Out-Null
        foreach($case in (Read-VmUtf8 ".local/$source/tests.json" -Raw|ConvertFrom-Json)){
            $scheme=if($null -eq $case.scheme){-1}else{$case.scheme}
            $phase=([double]$case.phase).ToString([cultureinfo]::InvariantCulture)
            $sample="$scheme $([int]$case.dark) $([int]$case.rtl) $([int]$case.reduced) $phase `"$($case.label)`""
            Save-TextWindow $sample "$d/$source/native-$($case.id).png"
        }
        python -I "reference/$source.py" --profile $profile
        if($LASTEXITCODE){throw "RGB comparison failed for $source"}
    }elseif($Form){
        New-Item -ItemType Directory -Force "$d/$Form"|Out-Null
        foreach($case in (Read-VmUtf8 ".local/$Form/tests.json" -Raw|ConvertFrom-Json)){
            $sample=if($picker){
                $names=($case.initial|ForEach-Object {'"'+$_+'"'}) -join ' '
                "$($case.scheme) $([int]$case.dark) $([int]$case.rtl) $($case.width) $($case.size) $names"
            }elseif($Form -eq 'field-controls'){
                "$($case.scheme) $([int]$case.error)"
            }elseif($Form -eq 'field-themes'){
                "$Form $($case.start) $($case.style)"
            }else{
                "$Form $($case.scheme) $([int]$case.rtl) $([int]$case.horizontal)"
            }
            Save-TextWindow $sample "$d/$Form/native-$($case.id).png"
        }
        python -I "reference/$source.py" @opts --profile $profile
        if($LASTEXITCODE){throw "RGB comparison failed for $Form"}
    }elseif($Persona){
        New-Item -ItemType Directory -Force "$d/persona"|Out-Null
        foreach($case in (Read-VmUtf8 .local/persona-themes/tests.json -Raw|ConvertFrom-Json)){
            $argsText="persona $($case.scheme) $([int]$case.dark) $([int]$case.rtl) $([int]$case.compact) $($case.lines)"
            Save-TextWindow $argsText "$d/persona/native-$($case.id).png"
        }
        python -I reference/persona.py --themes --$profile
        if($LASTEXITCODE){throw 'Persona RGB comparison failed'}
    }elseif($Mixed){
        New-Item -ItemType Directory -Force "$d/mixed"|Out-Null
        Copy-Item .local/persona-mixed/slots.json,.local/persona-mixed/chrome.png "$d/mixed"
        Save-TextWindow mixed "$d/mixed/native.png"
        Push-Location "$d/mixed"
        try{
            python -I "$repo/reference/persona-mixed.py"
            if($LASTEXITCODE){throw 'Mixed bounds failed'}
            $rows=Read-VmUtf8 scores.json -Raw|ConvertFrom-Json
            if(@($rows|Where-Object mae -ge 10).Count){throw 'Mixed RGB comparison failed'}
        }finally{Pop-Location}
    }else{
        Copy-Item .local/text/tests.json $d
        foreach($id in 0..5){
            Copy-Item ".local/text/$id.png",".local/text/gray-$id.png" $d
            Save-TextWindow "$id" "$d/native-$id.png"
        }
        python -I reference/text.py --profile $profile
        if($LASTEXITCODE){throw 'Text RGB comparison failed'}
    }
}finally{
    foreach($key in $old.Keys){[Environment]::SetEnvironmentVariable($key,$old[$key])}
    Pop-Location
}
