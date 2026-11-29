param(
    [string]$Python = 'python',
    [string]$Destination = (Join-Path $env:LOCALAPPDATA 'WallpaperThemeSync'),
    [switch]$NoDesktopShortcut
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path (Join-Path $PSScriptRoot 'WallpaperThemeSync.exe'))) { throw 'Missing WallpaperThemeSync.exe; build or download the full release' }
if (Test-Path $Destination) { throw "Destination exists. Disable and back up the previous installation before updating: $Destination" }
$standalone = Test-Path (Join-Path $PSScriptRoot 'WallpaperSettings.exe')
if (-not $standalone) {
    $pythonExe = (& $Python -c 'import sys, tkinter, PIL; print(sys.executable)')
    if ($LASTEXITCODE -ne 0) { throw 'Source install requires Python with tkinter and Pillow; use the release ZIP for standalone installation' }
    $pythonw = Join-Path (Split-Path $pythonExe.Trim()) 'pythonw.exe'
    if (-not (Test-Path $pythonw)) { throw 'pythonw.exe not found' }
}
New-Item -ItemType Directory -Path $Destination | Out-Null
$files = @('WallpaperThemeSync.exe', 'Enable.ps1', 'Disable.ps1', 'README.md', 'Enable.cmd', 'Disable.cmd')
if ($standalone) { $files += @('WallpaperSettings.exe', '_internal', 'THIRD_PARTY_NOTICES') }
else { $files += 'Customize.py' }
foreach ($name in $files) {
    $source = Join-Path $PSScriptRoot $name
    if (Test-Path $source) { Copy-Item -LiteralPath $source -Destination (Join-Path $Destination $name) -Recurse }
}
$shell = New-Object -ComObject WScript.Shell
$linkPath = Join-Path $Destination 'Wallpaper Settings.lnk'
$link = $shell.CreateShortcut($linkPath)
if ($standalone) { $link.TargetPath = Join-Path $Destination 'WallpaperSettings.exe' }
else {
    $link.TargetPath = $pythonw
    $link.Arguments = '"' + (Join-Path $Destination 'Customize.py') + '"'
}
$link.WorkingDirectory = $Destination
$link.Save()
$desktopLink = Join-Path ([Environment]::GetFolderPath('Desktop')) 'Wallpaper Settings.lnk'
if (-not $NoDesktopShortcut -and -not (Test-Path $desktopLink)) { Copy-Item -LiteralPath $linkPath -Destination $desktopLink }
Write-Output "Installed at $Destination"
Write-Output 'Open Wallpaper Settings, choose two images and Apply with login startup enabled.'
