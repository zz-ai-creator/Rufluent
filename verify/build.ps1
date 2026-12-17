param([ValidateSet('cold','hot','logic','tile','theme')]$Case='hot')
. "$PSScriptRoot/../tools/utf8.ps1"

$ErrorActionPreference='Stop'
. "$PSScriptRoot/probe.ps1"
$prevStyle=$env:SLINT_STYLE
$prevTarget=$env:CARGO_TARGET_DIR
try {
$env:SLINT_STYLE='fluent'
$env:CARGO_TARGET_DIR="$PWD/.local/target"
if ($Case -eq 'cold' -and (Test-Path $env:CARGO_TARGET_DIR)) { throw 'Move the probe target aside first' }
. "$PSScriptRoot/pixel.ps1"
$limit=240000
if ($Case -in 'logic','tile','theme') {
    . "$PSScriptRoot/probe.ps1" -Reset
    $warm=Start-Process cargo -ArgumentList "build --locked --manifest-path $dir/Cargo.toml" -WindowStyle Hidden -PassThru -RedirectStandardError ".local/warm.log"
    if(!$warm.WaitForExit(100000)){$warm.Kill($true); throw 'warm timeout'}
    if($warm.ExitCode -ne 0){throw 'warm failed'}
    $limit=135000
}
$clock=[Diagnostics.Stopwatch]::StartNew()
function Switch-ProbeText($file,$a,$b) {
    $src=Read-VmUtf8 $file -Raw
    if($src.Contains($a)){$src=$src.Replace($a,$b)}else{$src=$src.Replace($b,$a)}
    Write-VmUtf8 $file $src -NoNewline
}
switch($Case){
 logic { Switch-ProbeText "$dir/src/main.rs" 'Apply' 'Retry' }
 tile { Switch-ProbeText "$dir/tile.slint" 'Tokens.accent' '#c44121' }
 theme { Switch-ProbeText "$dir/theme.slint" '#215ac4' '#21935a' }
}
$p=Start-Process cargo -ArgumentList "build --locked --manifest-path $dir/Cargo.toml" -WindowStyle Hidden -PassThru -RedirectStandardError ".local/$Case.log"
if(!$p.WaitForExit($limit)){$p.Kill($true); throw 'build timeout'}
"build ms = $($clock.ElapsedMilliseconds)"
if($p.ExitCode -ne 0){Read-VmUtf8 ".local/$Case.log" -Tail 18; throw 'build failed'}
. "$PSScriptRoot/respond.ps1"
} finally {
    $env:SLINT_STYLE=$prevStyle
    $env:CARGO_TARGET_DIR=$prevTarget
}
