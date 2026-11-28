param([string]$Compiler = 'gcc')
$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    & $Compiler -std=c11 -Os -Wall -Wextra -Werror -static -s -mwindows WallpaperThemeSync.c -o WallpaperThemeSync.exe -ladvapi32 -luser32 -lole32 -luuid
    if ($LASTEXITCODE -ne 0) { throw 'Native compilation failed' }
} finally { Pop-Location }
