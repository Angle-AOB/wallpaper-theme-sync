$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'WallpaperThemeSync.exe'
foreach ($name in @('WallpaperThemeSync.exe', 'light.bmp', 'dark.bmp')) {
    if (-not (Test-Path (Join-Path $PSScriptRoot $name))) { throw "Missing $name; build and apply both images first" }
}
$shortcut = Join-Path ([Environment]::GetFolderPath('Startup')) 'WallpaperThemeSync.lnk'
if (Test-Path $shortcut) { throw "Startup shortcut already exists: $shortcut" }
$shell = New-Object -ComObject WScript.Shell
$link = $shell.CreateShortcut($shortcut)
$link.TargetPath = $exe
$link.WorkingDirectory = $PSScriptRoot
$link.Description = 'Event-driven wallpaper sync with Windows system light/dark mode'
$link.Save()
$p = Start-Process $exe -PassThru
Start-Sleep -Seconds 2
$p.Refresh()
if ($p.HasExited) { throw "Listener exited: $($p.ExitCode)" }
[pscustomobject]@{PID=$p.Id; Executable=$p.Path; StartupTarget=$shell.CreateShortcut($shortcut).TargetPath; Wallpaper=(Get-ItemProperty 'HKCU:\Control Panel\Desktop').WallPaper} | ConvertTo-Json
