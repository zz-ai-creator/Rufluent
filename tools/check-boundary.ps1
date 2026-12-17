# Check literal Slint imports, re-exports and image assets, including templates.
$ErrorActionPreference='Stop'
$root=(Get-Item -LiteralPath "$PSScriptRoot/..").FullName
$prefix=$root+[IO.Path]::DirectorySeparatorChar
$pattern='\bfrom\s*"([^"]+)"|@image-url\(\s*"([^"]+)"|\bimport\s*"([^"]+)"'
$count=0
$files=git -C $root ls-files --cached --others --exclude-standard -- '*.slint' '*.slint.in'
if($LASTEXITCODE -or !$files){throw 'Cannot enumerate Slint source files'}
foreach($name in $files){
    $file=Get-Item -LiteralPath "$root/$name"
    $source=[IO.File]::ReadAllText($file.FullName,[Text.UTF8Encoding]::new($false,$true))
    foreach($match in [regex]::Matches($source,$pattern)){
        $spec=$match.Groups[1].Value+$match.Groups[2].Value+$match.Groups[3].Value
        if($spec -eq 'std-widgets.slint'){continue}
        $target=[IO.Path]::GetFullPath([IO.Path]::Combine($file.DirectoryName,$spec))
        if(!$target.StartsWith($prefix,[StringComparison]::Ordinal) -or ![IO.File]::Exists($target)){
            throw "$($file.FullName) references an external or missing file: $spec"
        }
        $count++
    }
}
"$count local Slint references checked"
