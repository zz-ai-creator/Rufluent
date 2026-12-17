param([switch]$Replay)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/carousel-provider.cjs
        if($LASTEXITCODE){throw 'React carousel context capture failed'}
    }
    node reference/carousel-provider-input.cjs
    if($LASTEXITCODE){throw 'Carousel provider mismatch'}
} finally {Pop-Location}
