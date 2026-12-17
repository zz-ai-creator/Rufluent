param(
    [ValidateSet('main','locale','encoding','presence','announce','theme','designer','buttons','button-spinner','compound-button','button-input','button-focus','button-icon-focus','menu-choice','cascade','menu-scroll','form','validation','label','textarea','search','radio','rating','badges','badge-slots','counter-precision','avatar','avatar-pie','persona','persona-languages','persona-wrap','persona-slots','divider','link','progress','spinner','slider','toggle-wrap','checkbox','switch','skeleton','loading','tags','interaction-tags','tag-group','tag-mixed','select','select-group','image','breadcrumb','message-bar','message-group','toolbar','toolbar-appearance','toolbar-radio','overflow','overflow-long','accordion','accordion-inline','card','card-action','spin','spin-value','swatch','swatch-grid','channels','color-area','tabs','tab-icons','nav','nav-menu','nav-keys','nav-split','nav-nested','nav-edge','tree','provider','tag-picker','tag-picker-scroll','theme-grid','tree-select','tree-actions','nav-app','nav-drawer','drawer','drawer-provider','drawer-focus','drawer-nested','dialog-v9','dialog-fit','toast','toaster','toaster-actions','table','table-select','table-resize','table-actions','table-combined','grid','grid-virtual','grid-resize','grid-actions','tooltip','info','teaching','tour','tour-media','tour-themes','variants','field-themes','field-wrap','field-messages','input-slots','input-icons','input-actions','input-leading','input-defaults','field-clicks','field-controls','radio-provider','tab-provider','accordion-provider','rating-provider','breadcrumb-provider','breadcrumb-icons','avatar-provider','swatch-provider','message-provider','table-provider','listbox-provider','menu-groups','menu-provider','menu-themes','nav-provider','tree-provider','grid-provider','portal','positioning','identity','popover','combobox','fluent-dropdown','combo-themes','listbox','listbox-scroll','list','list-actions','text','carousel','carousel-images','carousel-overlay','carousel-overlay-wide','carousel-overlay-expanded','carousel-overlay-images','carousel-groups','carousel-elevated','carousel-mixed','menu-split','menu-trigger')][string]$Page='main',
    [string]$Viewer=$env:SLINT_VIEWER,
    [switch]$Check
)
$ErrorActionPreference='Stop'
if ($Check) {
    & "$PSScriptRoot/tools/check-encoding.ps1"
    & "$PSScriptRoot/tools/check-boundary.ps1"
}
if($Page -eq 'designer'){
    $params=@(if($Check){@('--test')}else{@()})
    node "$PSScriptRoot/reference/designer.cjs" @params
    if($LASTEXITCODE){throw 'Native designer failed. Run npm ci --prefix reference first.'}
    return
}
if(!$Viewer){$Viewer=Join-Path $PSScriptRoot '.local/bin/slint-viewer.exe'}
if(!(Test-Path -LiteralPath $Viewer)){
    $Viewer=(Get-Command slint-viewer -ErrorAction SilentlyContinue).Source
}
if(!$Viewer){throw 'Slint viewer missing. Pass -Viewer <path>.'}
if((& $Viewer --version) -ne 'slint-viewer 1.19.1'){throw 'Use slint-viewer 1.19.1.'}
$entry=if($Page -eq 'main'){'main'}else{"only-$Page"}
$operation=if($Check){'--check'}else{'--auto-reload'}
$handlers=@()
if($Page -like 'carousel-*'){
    $entry='only-carousel'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/$Page.json")}
}
if($Page -eq 'list-actions'){
    $entry='only-list'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/list-actions.json")}
}
if($Page -in @('provider','tour-themes','variants','input-defaults','field-clicks','field-themes','field-controls','radio-provider','tab-provider','accordion-provider','rating-provider','breadcrumb-provider','breadcrumb-icons','avatar-provider','swatch-provider','message-provider','table-provider','listbox-provider','menu-groups','menu-provider','menu-themes','nav-provider','tree-provider','grid-provider','portal','positioning','identity')){
    $generator=Join-Path $PSScriptRoot 'tools/provider.cjs'
    $source=Join-Path $PSScriptRoot "gallery/only-$Page.slint.in"
    node $generator $source
    if($LASTEXITCODE){throw 'Provider generation failed'}
    if(!$Check){
        $watcher=Start-Process node -WindowStyle Hidden -ArgumentList @("`"$generator`"","`"$source`"",'--watch') -PassThru
    }
}
if($Page -eq 'theme-grid'){$entry='only-theme-grid'}
if($Page -eq 'tag-picker-scroll'){
    $entry='only-tag-picker'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/tag-picker-scroll.json")}
}
if($Page -eq 'tour-media'){
    $entry='only-tour'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/tour-media.json")}
}
if($Page -eq 'button-icon-focus'){
    $entry='only-button-focus'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/button-icon-focus.json")}
}
if($Page -eq 'tree-select'){$entry='only-tree-select'}
if($Page -eq 'locale' -and !$Check){
    [void][IO.Directory]::CreateDirectory("$PSScriptRoot/.local")
    $file="$PSScriptRoot/.local/locale.json"
    [IO.File]::WriteAllText($file,(@{'system-lang'=(Get-UICulture).Name}|ConvertTo-Json -Compress),[Text.UTF8Encoding]::new($false))
    $handlers=@('--load-data',$file)
}
if($Page -eq 'nav-nested'){
    $entry='only-nav-split'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/nav-nested.json")}
}
if($Page -eq 'grid-actions'){
    $entry='only-grid'
    if(!$Check){$handlers=@('--load-data',"$PSScriptRoot/gallery/grid-actions.json")}
}
if($Page -in 'main','theme' -and !$Check){
    $handlers=@('--on','launch-designer',('node "' + (Join-Path $PSScriptRoot 'reference/designer.cjs') + '"'))
}
try {
& $Viewer @handlers --edition 1.19 --style fluent --backend winit-skia-software $operation "$PSScriptRoot/gallery/$entry.slint"
if($LASTEXITCODE){throw "Viewer exit $LASTEXITCODE"}


} finally {
    if($Page -in @('provider','tour-themes','variants','input-defaults','field-clicks','field-themes','field-controls','radio-provider','tab-provider','accordion-provider','rating-provider','breadcrumb-provider','breadcrumb-icons','avatar-provider','swatch-provider','message-provider','table-provider','listbox-provider','menu-groups','menu-provider','menu-themes','nav-provider','tree-provider','grid-provider','portal','positioning','identity') -and !$Check -and $watcher -and !$watcher.HasExited){$watcher.Kill()}
}
