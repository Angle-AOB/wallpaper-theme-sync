param(
    [string]$Python = 'python',
    [string]$Destination = (Join-Path $env:LOCALAPPDATA 'WallpaperThemeSync')
)
$ErrorActionPreference = 'Stop'
if (-not (Test-Path (Join-Path $PSScriptRoot 'WallpaperThemeSync.exe'))) { throw 'Run Build.ps1 first' }
if (Test-Path $Destination) { throw "Destination exists; stop the installed listener and back up your files before updating: $Destination" }
$pythonExe = (& $Python -c 'import sys, tkinter, PIL; print(sys.executable)')
if ($LASTEXITCODE -ne 0) { throw 'Python with tkinter and Pillow is required' }
$pythonw = Join-Path (Split-Path $pythonExe.Trim()) 'pythonw.exe'
if (-not (Test-Path $pythonw)) { throw 'pythonw.exe is required for the graphical picker' }
New-Item -ItemType Directory -Path $Destination | Out-Null
foreach ($name in @('WallpaperThemeSync.exe','WallpaperThemeSync.c','Customize.py','Enable.ps1','Disable.ps1','README.md')) {
    Copy-Item (Join-Path $PSScriptRoot $name) (Join-Path $Destination $name)
}
$shell = New-Object -ComObject WScript.Shell
$linkPath = Join-Path $Destination 'Wallpaper Settings.lnk'
$link = $shell.CreateShortcut($linkPath)
$link.TargetPath = $pythonw
$link.Arguments = '"' + (Join-Path $Destination 'Customize.py') + '"'
$link.WorkingDirectory = $Destination
$link.Save()
Write-Output "Installed at $Destination"
Write-Output 'Open Wallpaper Settings.lnk, choose and apply two images, then run Enable.ps1 to enable login startup.'
