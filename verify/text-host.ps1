param([switch]$Replay)
. "$PSScriptRoot/../tools/utf8.ps1"
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    New-Item -Force -ItemType Directory .local | Out-Null
    node tools/text-ranges.cjs --check
    if($LASTEXITCODE){throw 'Rust script table is stale'}
    rustc --edition 2021 verify/text-host.rs -o .local/text-host.exe
    if($LASTEXITCODE){throw 'Rust text adapter build failed'}
    if(!$Replay){
        foreach($align in @('left','center','right')){
            node reference/text-flow.cjs $align
            if($LASTEXITCODE){throw "Text baseline failed for $align"}
            node reference/text-flow.cjs $align --edges
            if($LASTEXITCODE){throw "Mixed text reference failed for $align"}
            node reference/text-flow.cjs $align --latin
            if($LASTEXITCODE){throw "English text reference failed for $align"}
            node reference/text-flow.cjs $align --punct
            if($LASTEXITCODE){throw "Text baseline failed for $align"}
        }
    }
    node reference/text-host.cjs
    if($LASTEXITCODE){throw 'Rust text model or rendering mismatch'}
}finally{Pop-Location}
