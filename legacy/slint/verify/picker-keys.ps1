param([switch]$Replay,[switch]$Extended)
$ErrorActionPreference='Stop'
Push-Location (Split-Path $PSScriptRoot)
try {
    if(!$Extended){
        $controlArgs=@()
        if($Replay){$controlArgs+='--native'}
        node reference/tag-picker-controlled.cjs @controlArgs
        if($LASTEXITCODE){throw 'Controlled picker input mismatch'}
        if(!$Replay){
            node reference/picker-keys.cjs --caret
            if($LASTEXITCODE){throw 'React picker caret failed'}
        }
        node reference/picker-keys-input.cjs --caret
        if($LASTEXITCODE){throw 'Native picker caret mismatch'}
    }
    $opts=@()
    if($Extended){$opts+='--extended'}
    if(!$Replay){
        node reference/picker-keys.cjs @opts
        if($LASTEXITCODE){throw 'React picker input failed'}
    }
    node reference/picker-keys-input.cjs @opts
    if($LASTEXITCODE){throw 'Native picker input mismatch'}
}finally{Pop-Location}
