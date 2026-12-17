function Assert-TableTitle($prefix,$app) {
    $observed=''
    foreach($n in 1..100){
        Start-Sleep -Milliseconds 20
        if($app.HasExited){throw "Table viewer exited $($app.ExitCode)"}
        $handle=[VmDpi]::Fixture($app.Id,'Table/')
        if($handle -eq [IntPtr]::Zero){continue}
        $observed=[VmDpi]::Title($handle)
        if($observed -ceq "Table/$prefix"){return $handle}
    }
    throw "Expected Table/$prefix observed $observed"
}

function Start-TableViewer($viewer,$repo,$page) {
    $start=[System.Diagnostics.ProcessStartInfo]::new()
    $start.FileName=$viewer
    $start.UseShellExecute=$false
    $start.WindowStyle='Hidden'
    $start.WorkingDirectory=$repo
    $start.Arguments="--edition 1.19 --style fluent --backend winit-skia-software --load-data .local/$page/state.json gallery/only-$page.slint"
    return [System.Diagnostics.Process]::Start($start)
}
