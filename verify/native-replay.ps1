param([ValidateSet('carousel-mixed','carousel-resize','carousel-icons','swatch-forced','swatch-pointer','swatch-tab','button-input','dropdown-focus','combobox-focus','button-icon-focus','button-press','button-focus','message-bar','message-provider','tag-picker-scroll','tag-picker','tree-search','tree-select','tree','nav-drawer','nav-edge','nav','nav-nested','nav-split','nav-split-dynamic','nav-split-states','table-select','menu-trigger','grid','grid-partial','grid-actions','grid-plain','grid-modes')][string]$Suite='menu-trigger',[ValidateSet('text-control','text-lcd')][Alias('TreeProfile')][string]$RenderProfile,[ValidateSet(100,125,150)][int]$DpiPercent=100,[switch]$Cycle,[ValidateSet('small','medium','large')][string]$ButtonSize='medium')
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
if(!('VmDpi' -as [type])){
    Add-Type -Path "$PSScriptRoot/dpi.cs" -ReferencedAssemblies System.Drawing.Common,System.Drawing.Primitives,System.Private.Windows.Core,System.Private.Windows.GdiPlus,System.Threading.Thread
}
$old=$env:SLINT_SCALE_FACTOR
$oldBackground=$env:RUFLUENT_BACKGROUND_TEST
Push-Location (Split-Path $PSScriptRoot)
try{
    if($RenderProfile){$env:RUFLUENT_BACKGROUND_TEST='1'}
    if($DpiPercent -ne 100 -and $Suite -notin 'button-input','button-press','dropdown-focus','combobox-focus'){throw 'Unsupported DPI suite'}
    $env:SLINT_SCALE_FACTOR=($DpiPercent/100.0).ToString([cultureinfo]::InvariantCulture)
    if($Cycle -and ($Suite -ne 'button-input' -or $DpiPercent -ne 100)){throw 'Invalid DPI cycle'}
    $folder=if($Cycle){"$Suite-cycle"}elseif($DpiPercent -eq 100){$Suite}else{"$Suite-$DpiPercent"}
    if($Suite -eq 'button-press' -and $ButtonSize -ne 'medium'){$folder="$folder-$ButtonSize"}
    $dir="$pwd/.local/$folder"
    $cases=Read-VmUtf8 "$dir/tests.json" -Raw|ConvertFrom-Json
    $message=$Suite -in 'message-bar','message-provider'
    $scoreFlags=@()
    if($message){
        if(!$RenderProfile){throw 'Message replay needs a render profile'}
        foreach($entry in $cases){
            if($entry.replay.Count -ne 23){throw 'Refresh the React message baseline'}
            $entry.steps=$entry.replay
        }
    }
    if($RenderProfile){
        if(!$message -and $Suite -notin 'nav-split','nav-nested','nav-split-dynamic','nav-split-states','carousel-mixed','carousel-resize','carousel-icons','swatch-forced','swatch-pointer','swatch-tab','button-input','dropdown-focus','combobox-focus','button-icon-focus','button-press','button-focus','tree','tree-select','tree-search'){throw 'Unexpected tree suite'}
        $dir=(New-Item -ItemType Directory -Force ".local/$RenderProfile/$folder").FullName
        $scoreFlags+="--$RenderProfile"
    }
    $readSelection=$RenderProfile -and $Suite -eq 'tree-select'
    if($readSelection){. "$PSScriptRoot/tree-uia.ps1"}
    foreach($case in $cases){
        $n=$case.id
        foreach($trial in 1..3){
        $observations=@()
        $run=[guid]::NewGuid().ToString("N")
        if($RenderProfile){
            $actions=foreach($step in $case.steps){
                if($step.target){"$($step.key) $($step.target -join ' ')"}else{$step.key}
            }
            ($actions -join [Environment]::NewLine)|Write-VmUtf8 "$dir/steps-$run.txt" -NoNewline
            $style=if($Suite -eq 'tree-select'){[int]$case.single}else{$case.appearance}
            $options=".local/$RenderProfile/$Suite $run $Suite $([int]$case.dark) $([int]$case.small) $([int]$case.rtl) $style"
            $binary='tree-lcd'
            if($message){
                $binary='message-lcd'
                $options=".local/$RenderProfile/$Suite $run $Suite $($case.scheme) $([int]$case.rtl)"
            }
            if($Suite -in 'button-focus','button-icon-focus','button-press','dropdown-focus','combobox-focus'){
                $binary=if($Suite -in 'dropdown-focus','combobox-focus'){'dropdown-focus-lcd'}else{'button-focus-lcd'}
                $options=".local/$RenderProfile/$folder $run $($case.scheme) $Suite"
            }
            if($Suite -in 'swatch-tab','swatch-pointer','swatch-forced'){
                $binary='swatch-tab-lcd'
                $options=".local/$RenderProfile/$Suite $run $([int]$case.dark) $([int]$case.rtl) $($case.size) $([int]$case.forced)"
            }
            if($Suite -eq 'button-input'){
                $binary='button-input-lcd'
                $options=".local/$RenderProfile/$folder $run $($case.mode) $(@(0,1,6)[$case.scheme]) $($case.size)"
            }
            if($Suite -like 'carousel-*'){
                $binary='carousel-icons-lcd'
                $options=".local/$RenderProfile/$Suite $run $Suite $([int]$case.rtl)"
                if($Suite -eq 'carousel-icons'){$options+=" $($case.scheme)"}
                else{
                    $options+=" $([int]$case.dark) $([int]$case.elevated) $([int]$case.brand) $([int]$case.circular) $([int]$case.whitespace) $($case.groupSize) $($case.align) $($case.cardWidth -join ' ')"
                }
            }
            if($Suite -in 'nav-split','nav-nested','nav-split-dynamic','nav-split-states'){
                $binary='nav-split-lcd'
                $options=".local/$RenderProfile/$Suite $run $Suite $([int]$case.dark) $([int]$case.small) $([int]$case.rtl) $($case.slots) $([int]$case.mode)"
            }
            $app=Start-Process ".local/text-cargo/debug/$binary.exe" -WorkingDirectory $pwd -ArgumentList $options -PassThru -WindowStyle Hidden -RedirectStandardError "$dir/node-$n.log"
        }else{
            $app=Start-Process node -ArgumentList 'reference/native-replay.cjs',$n,$run,$Suite -PassThru -WindowStyle Hidden -RedirectStandardError "$dir/node-$n.log"
        }
        try{
            $i=0
            $fixture=[IntPtr]::Zero
            foreach($step in $case.steps){
                $marker="$dir/ready-$run-$i"
                $watch=[Diagnostics.Stopwatch]::StartNew()
                while(!(Test-Path -LiteralPath $marker)){
                    if($app.HasExited -or $watch.ElapsedMilliseconds -gt 9000){throw "Missing step $n/$i $(Read-VmUtf8 $dir/node-$n.log -Raw)"}
                    Start-Sleep -Milliseconds 18
                }
                $app.Refresh()
                $state=if($step.open){$step.active}else{$step.focus}
                $title="Trigger/$state/$($step.events)"
                if($Suite -in 'tag-picker','tag-picker-scroll'){
                    $title=$step.title
                    if($step.panel){$title+='/'+($step.panel[0,1,3,4,5] -join '/')}
                }
                if($Suite -eq 'tree-select'){$title="Check/$($step.focus)/$($step.open)/$($step.state)"}
                if($Suite -in 'tree','tree-search'){$title="Tree/$($step.focus)/$($step.open)/$(($step.names -split '-').Count)"}
                if($Suite -eq 'nav-drawer'){$title="Drawer/$($step.events)/$($step.current)/$($step.focus)"}
                if($Suite -eq 'nav-edge'){$title="Edge/$(40-$step.first[1])"}
                if($Suite -eq 'nav'){$title="Nav/$($step.focus)/$($step.events)/$($step.current)/$($step.open)"}
                if($Suite -in 'nav-nested','nav-split','nav-split-dynamic','nav-split-states'){$title="Split/$($step.focus)/$([int]$step.checked)/$($step.events)"}
                if($Suite -in 'button-focus','button-icon-focus','button-press','dropdown-focus','combobox-focus'){$title="Button/$($step.index)"}
                if($Suite -in 'swatch-tab','swatch-pointer','swatch-forced'){$title="Swatch/$($step.state)"}
                if($Suite -eq 'button-input'){$title="Input/$($step.state)"}
                if($Suite -eq 'carousel-icons'){$title="Carousel/$($step.focus)/$($step.page)/$($step.events)"}
                if($Suite -in 'carousel-mixed','carousel-resize'){
                    $members=$step.groups[$step.state]
                    if(!$members.Count){throw 'Missing carousel group'}
                    $title="Carousel/$($step.active)/$($step.state)/$($step.events)/$($step.count)/$($members[0])/$($members.Count)"
                }
                if($message){$title="Message/$($step.events)"}
                if($Suite -eq 'table-select'){$title="Table/$($step.state)"}
                if($Suite -like 'grid*'){
                    $title="Table/$($step.row)/$($step.col)/$($step.state)"
                    if($Suite -eq 'grid-actions'){$title+="/$($step.action)/$($step.events)"}
                }
                # Lowering a window can reorder the process's auxiliary UIA windows.
                if(!$RenderProfile -and $Suite -ne 'menu-trigger'){$fixture=$app.MainWindowHandle}
                elseif($fixture -eq [IntPtr]::Zero){
                    $prefix=$title.Split('/')[0]+'/'
                    $fixture=[VmDpi]::Fixture($app.Id,$prefix)
                    if($fixture -eq [IntPtr]::Zero){throw "Missing $prefix fixture for case $n"}
                }
                $observed=[VmDpi]::Title($fixture)
                if($observed -ne $title){throw "Step $n/$i expected $title observed $observed"}
                if($readSelection){
                    $observations+=Read-TreeSelection $app $case $step $i $fixture
                }
                if(($Suite -ne 'nav' -and !$message) -or $step.frame){
                    $frame=if($message -or $Suite -in 'nav','nav-drawer'){$step.frame}else{$i}
                    foreach($attempt in 1..8){
                        $app.Refresh()
                        $result=[VmDpi]::Save($fixture,"$dir/native-$n-$frame.png",$false,$true,$true)
                        if(!$RenderProfile -or $result -ne 'pending'){break}
                        Start-Sleep -Milliseconds 80
                    }
                    if($result -eq 'pending'){throw "No frame $n/$i"}
                }
                $app.Refresh()
                $observed=[VmDpi]::Title($fixture)
                if($observed -ne $title){throw "During capture $n/$i expected $title observed $observed exit=$($app.HasExited)"}
                Remove-Item -LiteralPath $marker
                $i++
            }
            if(!$app.WaitForExit(4000) -or $app.ExitCode){throw "Exit failure $(Read-VmUtf8 $dir/node-$n.log -Raw)"}
            if($readSelection){$observations|Export-Csv "$dir/uia-$n.csv" -NoTypeInformation}
            Write-Output "Case $n passed $i states"
            break
        }catch{
            if($trial -eq 3 -or $_.Exception.Message -notmatch '^No UIA focus at step |observed (IdlePicker/|Check/-1/|Tree/-1/|Drawer/[^/]*/[^/]*/$|Nav//|Split/-1/|Table/-1/-1/|Trigger/other/)'){throw}
            Write-Warning "Possible focus loss at $n/$i. Replaying this case from the beginning."
        }finally{
            if(!$app.HasExited){$app.Kill();$app.WaitForExit()}
            if($RenderProfile){Remove-Item -LiteralPath "$dir/steps-$run.txt" -ErrorAction SilentlyContinue}
        }
        }
    }
    if($Suite -eq 'button-input'){
        $count,$frames=if($Cycle){18,306}else{24,480}
        if($cases.Count -ne $count -or $cases.steps.Count -ne $frames){throw 'Incomplete button input cases'}
        $flags=@(if($Cycle){'--cycle'})
        python -I reference/button-input.py $RenderProfile $DpiPercent @flags
    }
    elseif($Suite -in 'carousel-mixed','carousel-resize'){
        $flag=if($Suite -eq 'carousel-mixed'){'--mixed'}else{'--resize'}
        python -I reference/carousel-groups.py $flag --profile $RenderProfile
    }
    elseif($Suite -eq 'carousel-icons'){python -I reference/carousel-icons.py $RenderProfile}
    elseif($message){
        $flag=if($Suite -eq 'message-provider'){'--provider'}else{'--standard'}
        python -I reference/message-bar.py $flag --profile $RenderProfile
    }
    elseif($Suite -eq 'button-press'){python -I reference/button-press.py $RenderProfile $ButtonSize $DpiPercent}
    elseif($Suite -in 'button-focus','button-icon-focus'){python -I reference/button-focus.py $RenderProfile $Suite}
    elseif($Suite -in 'dropdown-focus','combobox-focus'){python -I reference/dropdown-focus.py $RenderProfile $DpiPercent $Suite}
    elseif($Suite -eq 'menu-trigger'){python reference/menu-trigger.py}
    elseif($Suite -eq 'tag-picker-scroll'){python reference/tag-picker.py --scroll}
    elseif($Suite -eq 'tag-picker'){python reference/tag-picker.py}
    elseif($Suite -eq 'tree-select'){python reference/tree.py --select @scoreFlags}
    elseif($Suite -eq 'tree-search'){python reference/tree.py --search @scoreFlags}
    elseif($Suite -eq 'tree'){python reference/tree.py @scoreFlags}
    elseif($Suite -eq 'nav-drawer'){python reference/nav-drawer.py}
    elseif($Suite -eq 'nav-edge'){python reference/nav-edge.py}
    elseif($Suite -eq 'nav'){python reference/nav.py}
    elseif($Suite -eq 'swatch-forced'){python -I reference/swatch-tab.py $RenderProfile --forced}
    elseif($Suite -eq 'swatch-pointer'){python -I reference/swatch-tab.py $RenderProfile --pointer}
    elseif($Suite -eq 'swatch-tab'){python -I reference/swatch-tab.py $RenderProfile}
    elseif($Suite -eq 'nav-split-dynamic'){python -I reference/nav-split.py --dynamic @scoreFlags}
    elseif($Suite -eq 'nav-split-states'){python -I reference/nav-split.py --states @scoreFlags}
    elseif($Suite -eq 'nav-nested'){python reference/nav-split.py --nested @scoreFlags}
    elseif($Suite -eq 'nav-split'){python reference/nav-split.py @scoreFlags}
    elseif($Suite -eq 'table-select'){python reference/table-select.py}
    elseif($Suite -eq 'grid'){python reference/grid.py}
    else{python reference/grid.py ("--"+$Suite.Substring(5))}
    if($LASTEXITCODE){throw "$Suite comparison failed"}
}finally{$env:RUFLUENT_BACKGROUND_TEST=$oldBackground;$env:SLINT_SCALE_FACTOR=$old;Pop-Location}
