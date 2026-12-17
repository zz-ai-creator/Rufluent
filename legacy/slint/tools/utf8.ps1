# Keep PowerShell 5.1 independent of ANSI code pages and the process working directory.
function Read-VmUtf8 {
    param([Parameter(Mandatory,Position=0)][string]$Path,[switch]$Raw,[int]$Tail=-1)
    $file=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
    try {
        $codec=[Text.UTF8Encoding]::new($false,$true)
        $text=$codec.GetString([IO.File]::ReadAllBytes($file))
        if ($text.StartsWith([string][char]0xfeff,[StringComparison]::Ordinal)) { $text=$text.Substring(1) }
    } catch { throw "Cannot read UTF-8 from $file ($($_.Exception.Message))" }
    if ($Raw) { return $text }
    $reader=[IO.StringReader]::new($text)
    try {
        $lines=while ($null -ne ($line=$reader.ReadLine())) { $line }
        if ($Tail -ge 0) { $lines | Select-Object -Last $Tail } else { $lines }
    } finally { $reader.Dispose() }
}

function Write-VmUtf8 {
    param([Parameter(Mandatory,Position=0)][string]$Path,
          [Parameter(ValueFromPipeline,Position=1)][AllowEmptyString()][AllowNull()][object]$Value,
          [switch]$NoNewline)
    begin { $builder=[Text.StringBuilder]::new() }
    process {
        foreach ($part in $Value) {
            [void]$builder.Append([string]$part)
            if (!$NoNewline) { [void]$builder.AppendLine() }
        }
    }
    end {
        $file=$ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Path)
        $codec=[Text.UTF8Encoding]::new($false,$true)
        [IO.File]::WriteAllBytes($file,$codec.GetBytes($builder.ToString()))
    }
}
