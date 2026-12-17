param([ValidateRange(1,20)][int]$Count=5)
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
. "$PSScriptRoot/probe.ps1" -Reset
. "$PSScriptRoot/pixel.ps1"
$total=[Diagnostics.Stopwatch]::StartNew()
$p=Start-Process $viewer -ArgumentList "--auto-reload --style fluent --backend winit-skia-software --load-data $dir/data.json $dir/main.slint" -RedirectStandardError .local/view.log -NoNewWindow -PassThru
try {
    Wait-ProbePixel $p 0x215ac4
    foreach($kind in 'tile','theme','layout'){
        $file=if($kind -eq "layout"){"$dir/main.slint"}else{"$dir/$kind.slint"}
        $base=Read-VmUtf8 $file -Raw
        $alt=if($kind -eq 'tile'){$base.Replace('Tokens.accent','#c44121')}elseif($kind -eq 'layout'){$base.Replace('x: 0px','x: 64px')}else{$base.Replace('#215ac4','#c44121')}
        foreach($i in 0..$Count){
            if($total.Elapsed.TotalSeconds -gt 225){throw 'Round timeout'}
            $t=[Diagnostics.Stopwatch]::StartNew()
            Write-VmUtf8 $file $alt -NoNewline
            Wait-ProbePixel $p 0xc44121
            "$kind,$i,$($t.ElapsedMilliseconds)"
            Write-VmUtf8 $file $base -NoNewline
            Wait-ProbePixel $p 0x215ac4
        }
    }
} finally {
    if(!$p.HasExited){Stop-Process -Id $p.Id}
    . "$PSScriptRoot/probe.ps1" -Reset
}
