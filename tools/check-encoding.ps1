# ASCII source so Windows PowerShell 5.1 can read this without a BOM.
param([string]$Root = (Split-Path $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$utf8 = [Text.UTF8Encoding]::new($false,$true)
$bad = [regex]'\uFFFD|\u6fb6\u6ec6\u57c5|\u951f\u65a4\u62f7|\u00ef\u00bf\u00bd|\u00ef\u00bb\u00bf|\x00'
$start = [Diagnostics.ProcessStartInfo]::new('git','ls-files -z --cached --others --exclude-standard')
$start.WorkingDirectory = (Resolve-Path -LiteralPath $Root).Path
$start.CreateNoWindow = $true
$start.UseShellExecute = $false
$start.RedirectStandardOutput = $true
$start.StandardOutputEncoding = $utf8
$p = [Diagnostics.Process]::Start($start)
$list = $p.StandardOutput.ReadToEnd()
$p.WaitForExit()
if ($p.ExitCode) { throw 'Cannot enumerate source files' }
$p.Dispose()
$count=0
$errorsFound=0
foreach ($name in $list.Split([char]0)) {
    if (($name -notmatch '\.(rs|toml|js|jsx|ts|tsx|mdx|csv|txt|svg|cs|mjs|cjs|cpp|h|hpp|slint(\.in)?|json|jsonl|md|ps1|py|wgsl|glsl|yaml|yml|a6(scn|man|ani|evt))$' -and $name -notmatch '(^|/)(\.editorconfig|\.gitignore|Cargo\.lock)$') -or $name -match '(^|/)(archive|vendor|node_modules|target|third_party)/') { continue }
    $file = [IO.Path]::Combine($start.WorkingDirectory,$name)
    if (![IO.File]::Exists($file)) { continue }
    $count++
    try { $bytes=[IO.File]::ReadAllBytes($file); $s=$utf8.GetString($bytes) }
    catch { Write-Warning "$name - cannot read strict UTF-8 ($($_.Exception.Message))"; $errorsFound++; continue }
    $bom=$s.StartsWith([string][char]0xfeff,[StringComparison]::Ordinal)
    if ($name -match '\.ps1$') {
        if (!$bom -and $s -match '[^\x00-\x7F]') {
            Write-Warning "$name - non-ASCII PowerShell 5.1 source requires UTF-8 BOM"
            $errorsFound++
        }
    } elseif ($bom) {
        Write-Warning "$name - unexpected UTF-8 BOM"
        $errorsFound++
    }
    $match = $bad.Match($s)
    if ($match.Success) {
        $line = $s.Substring(0,$match.Index).Split([char]10).Length
        Write-Warning "${name}:$line - suspicious text, verify original bytes"
        $errorsFound++
    }
}
if (!$count -or $errorsFound) { throw "UTF-8 check failed ($errorsFound issues in $count files)" }
Write-Host "UTF-8 checked $count files"