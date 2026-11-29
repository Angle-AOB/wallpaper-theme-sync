$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'WallpaperThemeSync.exe'
foreach ($name in @('WallpaperThemeSync.exe', 'light.bmp', 'dark.bmp')) {
    if (-not (Test-Path (Join-Path $PSScriptRoot $name))) { throw "Missing $name; build and apply both images first" }
}
$shortcut = Join-Path ([Environment]::GetFolderPath('Startup')) 'WallpaperThemeSync.lnk'
$shell = New-Object -ComObject WScript.Shell
if ((Test-Path $shortcut) -and $shell.CreateShortcut($shortcut).TargetPath -ine $exe) {
    throw 'Another installation owns the startup shortcut; disable it before enabling this copy'
}
$link = $shell.CreateShortcut($shortcut)
$link.TargetPath = $exe
$link.WorkingDirectory = $PSScriptRoot
$link.Description = 'Event-driven wallpaper sync with Windows system light/dark mode'
$link.Save()
$p = Start-Process $exe -PassThru
Start-Sleep -Seconds 2
$p.Refresh()
if ($p.HasExited -and $p.ExitCode -ne 0) { throw "Listener exited: $($p.ExitCode)" }
Write-Output 'Wallpaper sync is enabled. Login startup is configured.'
