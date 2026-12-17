param([switch]$NativeOnly)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try{
    if($NativeOnly){node reference/accordion-order.cjs --native}
    else{node reference/accordion-order.cjs}
    if($LASTEXITCODE){throw 'Accordion event order comparison failed'}
}finally{Pop-Location}
