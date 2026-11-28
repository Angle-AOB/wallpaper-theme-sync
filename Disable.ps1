$ErrorActionPreference = 'Stop'
$exe = Join-Path $PSScriptRoot 'WallpaperThemeSync.exe'
$p = Start-Process $exe -ArgumentList '--stop' -PassThru -Wait
if ($p.ExitCode -ne 0) { throw "Stop failed: $($p.ExitCode)" }
$shortcut = Join-Path ([Environment]::GetFolderPath('Startup')) 'WallpaperThemeSync.lnk'
if (Test-Path $shortcut) {
    $shell = New-Object -ComObject WScript.Shell
    if ($shell.CreateShortcut($shortcut).TargetPath -ine $exe) { throw 'Unexpected shortcut target; kept shortcut' }
    Remove-Item -LiteralPath $shortcut
}
Write-Output 'Wallpaper sync stopped and login startup removed. Wallpaper image files have been kept.'
