param([switch]$Replay,[switch]$Groups)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Replay){
        node reference/tag-mixed.cjs
        if($LASTEXITCODE){throw 'React mixed tag capture failed'}
    }
    if($Groups -and !$Replay){
        node reference/tag-group.cjs
        if($LASTEXITCODE){throw 'React tag group capture failed'}
    }
    $flags=@(if($Groups){'--groups'})
    node reference/tag-mixed-input.cjs @flags
    if($LASTEXITCODE){throw 'Slint mixed tag replay failed'}
}finally{Pop-Location}
