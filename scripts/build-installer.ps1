# Package an existing release without rebuilding or changing its executable.
# -Version is explicit because the app does not yet define a release version.
[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)][string]$Version,
    [string]$ReleaseDirectory = 'dist/release',
    [string]$OutputDirectory = 'dist/installer',
    [string]$Compiler = 'ISCC',
    [switch]$Sign
)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot

function Get-PackagePath([string]$Path) {
    if ([string]::IsNullOrWhiteSpace($Path)) { throw 'A package path must not be empty.' }
    if ($Path -match '[\x00-\x1f"$]') { throw "Unsupported characters in package path: $Path" }
    if (-not [IO.Path]::IsPathRooted($Path)) { $Path = Join-Path $projectRoot $Path }
    $fullPath = [IO.Path]::GetFullPath($Path)
    # Windows can alias names ending in a dot/space to a different directory.
    foreach ($component in ($fullPath -split '[\\/]')) {
        if ($component -match '[. ]$') { throw "Noncanonical package path component: $component" }
    }
    return $fullPath
}

function Assert-PlainDirectory([string]$Path) {
    # Walk existing ancestors too: an absent child can still escape via a junction.
    $cursor = [IO.Path]::GetFullPath($Path)
    while ($cursor) {
        if (Test-Path -LiteralPath $cursor) {
            $item = Get-Item -LiteralPath $cursor -Force
            if (-not $item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                throw "Expected a directory chain without reparse points: $cursor"
            }
        }
        $parentDirectory = [IO.Directory]::GetParent($cursor)
        if ($null -eq $parentDirectory) { break }
        $cursor = $parentDirectory.FullName
    }
}

function Assert-OutsideRelease([string]$Candidate, [string]$ReleaseRoot) {
    $sourceRoot = $ReleaseRoot.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar)
    if ($Candidate.TrimEnd([IO.Path]::DirectorySeparatorChar, [IO.Path]::AltDirectorySeparatorChar).Equals(
            $sourceRoot, [StringComparison]::OrdinalIgnoreCase) -or
        $Candidate.StartsWith($sourceRoot + [IO.Path]::DirectorySeparatorChar, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Output and staging directories must be outside the existing release: $Candidate"
    }
}

function Assert-AllowlistedSource([string]$Root, [string]$Relative) {
    $candidate = Join-Path $Root $Relative
    $walk = $Root
    foreach ($part in ($Relative -split '[\\/]')) {
        $walk = Join-Path $walk $part
        $item = Get-Item -LiteralPath $walk -Force -ErrorAction Stop
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw "A release input must not be a reparse point: $walk"
        }
    }
    $item = Get-Item -LiteralPath $candidate -Force
    if ($item.PSIsContainer -or $item.Length -eq 0) { throw "Missing or empty release file: $candidate" }
    return $candidate
}

function Remove-InstallerStage([string]$Stage, [string]$Parent, [string]$Identifier) {
    # A recursive delete is permitted only for this invocation's checked GUID child.
    $stageFull = [IO.Path]::GetFullPath($Stage)
    $parentFull = [IO.Path]::GetFullPath($Parent).TrimEnd([IO.Path]::DirectorySeparatorChar)
    $prefix = $parentFull + [IO.Path]::DirectorySeparatorChar
    if (-not $stageFull.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase) -or
        [IO.Path]::GetFileName($stageFull) -ne $Identifier -or $Identifier -notmatch '^[0-9a-f]{32}$') {
        throw "Refusing to clean an unexpected installer stage: $stageFull"
    }
    if (Test-Path -LiteralPath $stageFull) {
        Assert-PlainDirectory $Parent
        Assert-PlainDirectory $stageFull
        $links = @(Get-ChildItem -LiteralPath $stageFull -Recurse -Force |
            Where-Object { $_.Attributes -band [IO.FileAttributes]::ReparsePoint })
        if ($links.Count) { throw "Refusing recursive cleanup of a stage containing reparse points: $stageFull" }
        Remove-Item -LiteralPath $stageFull -Recurse -Force
    }
}

# Validate all inputs before creating staging directories or changing output.
if ($Version -notmatch '^(?<Numbers>[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?)(?:[-+][A-Za-z0-9][A-Za-z0-9.+-]*)?$') {
    throw 'Version must have three or four numeric components and an optional safe suffix, for example 0.0.0-test.'
}
$numberText = $Matches.Numbers
$components = @($numberText.Split('.') | ForEach-Object {
    $value = [uint32]::Parse($_, [Globalization.CultureInfo]::InvariantCulture)
    if ($value -gt 65535) { throw 'Each numeric version component must be in 0..65535.' }
    $value.ToString([Globalization.CultureInfo]::InvariantCulture)
})
while ($components.Count -lt 4) { $components += '0' }
$numericVersion = $components -join '.'
$release = Get-PackagePath $ReleaseDirectory
$output = Get-PackagePath $OutputDirectory
Assert-OutsideRelease $output $release
$definition = Get-PackagePath (Join-Path $projectRoot 'installer/sg1000m3.iss')
$signHelper = Get-PackagePath (Join-Path $PSScriptRoot 'sign.ps1')
$signFile = Get-PackagePath (Join-Path $PSScriptRoot 'sign-file.ps1')
Assert-PlainDirectory $release
if (-not (Test-Path -LiteralPath $release -PathType Container)) { throw "Release directory was not found: $release" }
if (-not (Test-Path -LiteralPath $definition -PathType Leaf)) { throw "Inno Setup definition was not found: $definition" }
if (-not (Test-Path -LiteralPath $signHelper -PathType Leaf)) { throw "Signing helper was not found: $signHelper" }
$compilerInfo = Get-Command $Compiler -CommandType Application -ErrorAction Stop | Select-Object -First 1
$compilerPath = $compilerInfo.Source
if (-not $compilerPath) { throw "Inno Setup compiler was not found: $Compiler" }

# Positive file list: no recursive release copy, ROMs, ZIPs, private logs or saved states.
$payload = @(
    'sg1000m3.exe', 'SDL3.dll', 'README.md', 'LICENSE',
    'licenses/emu2413.txt', 'licenses/sigma-MIT.txt',
    'licenses/sigma-THIRD_PARTY_NOTICES.md', 'licenses/SDL3.txt',
    'docs/emu/sega/README.md', 'docs/emu/sega/README.ja.md',
    'docs/emu/z80/README.md', 'docs/emu/z80/README.ja.md'
)
$sources = @{}
foreach ($relative in $payload) { $sources[$relative] = Assert-AllowlistedSource $release $relative }
$outputBase = "sg1000m3-$Version-setup"
$destination = Join-Path $output ($outputBase + '.exe')
Assert-PlainDirectory $output
if (Test-Path -LiteralPath $destination) { throw "Installer already exists; choose another version or output directory: $destination" }

$signing = $null
$signCommand = $null
if ($Sign) {
    if (-not (Test-Path -LiteralPath $signFile -PathType Leaf)) { throw "Signing entry point was not found: $signFile" }
    . $signHelper
    $signing = Get-CodeSignSettings
    $powerShellInfo = Get-Command pwsh -CommandType Application -ErrorAction Stop | Select-Object -First 1
    $powerShell = Get-PackagePath $powerShellInfo.Source
    # Inno substitutes $q with a literal quote and $f with an already quoted file.
    $signCommand = '$q' + $powerShell + '$q -NoProfile -NonInteractive -File $q' + $signFile + '$q -Path $f'
}

$buildRoot = Get-PackagePath (Join-Path $projectRoot 'build')
$stageParent = Get-PackagePath (Join-Path $buildRoot 'installer-staging')
Assert-OutsideRelease $stageParent $release
Assert-PlainDirectory $buildRoot
Assert-PlainDirectory $stageParent
$identifier = [Guid]::NewGuid().ToString('N')
$stage = Get-PackagePath (Join-Path $stageParent $identifier)
if (Test-Path -LiteralPath $stage) { throw "Installer staging directory already exists: $stage" }
$stageCreated = $false
try {
    New-Item -ItemType Directory -Path $stage -Force | Out-Null
    $stageCreated = $true
    $stageRelease = Join-Path $stage 'release'
    $stageOutput = Join-Path $stage 'output'
    $stageSigning = Join-Path $stage 'signed-uninstaller'
    New-Item -ItemType Directory -Path $stageRelease, $stageOutput, $stageSigning | Out-Null
    foreach ($relative in $payload) {
        $target = Join-Path $stageRelease $relative
        New-Item -ItemType Directory -Path (Split-Path -Parent $target) -Force | Out-Null
        Copy-Item -LiteralPath $sources[$relative] -Destination $target
    }
    if ($Sign) { Invoke-CodeSign (Join-Path $stageRelease 'sg1000m3.exe') $signing }
    $arguments = @(
        "/DReleaseDir=$stageRelease", "/DAppVersion=$Version", "/DNumericVersion=$numericVersion",
        "/DOutputDir=$stageOutput", "/DOutputBaseName=$outputBase",
        ('/DSignEnabled=' + [int][bool]$Sign), "/DStageDir=$stageSigning"
    )
    if ($Sign) { $arguments += '/Scertsign=' + $signCommand }
    $arguments += $definition
    & $compilerPath @arguments
    if ($LASTEXITCODE -ne 0) { throw "Inno Setup compiler failed with exit code $LASTEXITCODE." }
    $builtInstaller = Join-Path $stageOutput ($outputBase + '.exe')
    if (-not (Test-Path -LiteralPath $builtInstaller -PathType Leaf) -or
        (Get-Item -LiteralPath $builtInstaller).Length -eq 0) {
        throw "Inno Setup did not create the expected installer: $builtInstaller"
    }
    # Publish only the completed installer. Never delete or overwrite user output.
    Assert-PlainDirectory $output
    New-Item -ItemType Directory -Path $output -Force | Out-Null
    Assert-PlainDirectory $output
    if (Test-Path -LiteralPath $destination) { throw "Installer appeared while building; refusing to overwrite: $destination" }
    Move-Item -LiteralPath $builtInstaller -Destination $destination -ErrorAction Stop
    Write-Output $destination
} finally {
    if ($stageCreated) { Remove-InstallerStage $stage $stageParent $identifier }
}
