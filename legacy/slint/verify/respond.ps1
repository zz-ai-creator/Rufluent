
. "$PSScriptRoot/../tools/utf8.ps1"
$rgb=switch($Case){tile {0xc44121} theme {0x21935a} default {0x215ac4}}
$out="$PWD/.local/$Case.txt"
$app=Start-Process "$env:CARGO_TARGET_DIR/debug/vm-probe.exe" -NoNewWindow -PassThru -RedirectStandardOutput $out -RedirectStandardError ".local/$Case.err"
try {
    Wait-ProbePixel $app $rgb
    "visible ms = $($clock.ElapsedMilliseconds)"
    $until=$clock.ElapsedMilliseconds+3000
    do {
        [VmPixel]::Click($app.MainWindowHandle)
        Start-Sleep -Milliseconds 25
        if((Read-VmUtf8 $out -Raw) -match 'accepted'){"interactive ms = $($clock.ElapsedMilliseconds)";return}
    } while($clock.ElapsedMilliseconds -lt $until)
    throw 'Callback timeout'
} finally {if(!$app.HasExited){Stop-Process -Id $app.Id}}
