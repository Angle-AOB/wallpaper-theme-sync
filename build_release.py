"""Build the Windows x64 release with Python + PyInstaller + Pillow installed."""
import argparse
import hashlib
from importlib import metadata
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('--version', default='0.1.0')
parser.add_argument('--compiler', default='gcc')
args = parser.parse_args()
if sys.platform != 'win32' or sys.maxsize <= 2**32:
    raise SystemExit('Build this release with Windows x64 Python')
subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(root / 'Build.ps1'), '-Compiler', args.compiler], check=True)
subprocess.run([sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--onedir', '--windowed', '--name', 'WallpaperSettings', '--exclude-module', 'numpy', '--exclude-module', 'pandas', '--exclude-module', 'matplotlib', '--distpath', str(root / 'dist'), '--workpath', str(root / 'build'), '--specpath', str(root / 'build'), str(root / 'Customize.py')], check=True)
package = root / 'dist' / 'WallpaperSettings'
for name in ('WallpaperThemeSync.exe', 'Install.ps1', 'Enable.ps1', 'Disable.ps1', 'Install.cmd', 'Enable.cmd', 'Disable.cmd', 'README.md'):
    shutil.copy2(root / name, package / name)
notices = package / 'THIRD_PARTY_NOTICES'
notices.mkdir(exist_ok=True)
for project in ('Pillow', 'PyInstaller'):
    dist = metadata.distribution(project)
    for file in dist.files or []:
        if 'license' in str(file).lower() or 'copying' in str(file).lower():
            origin = dist.locate_file(file)
            if origin.is_file():
                shutil.copy2(origin, notices / (project + '-' + str(file).replace('/', '_').replace('\\', '_')))
license_file = Path(sys.base_prefix) / 'LICENSE.txt'
if license_file.exists():
    shutil.copy2(license_file, notices / 'Python-LICENSE.txt')
tk_license = Path(sys.base_prefix) / 'tcl' / 'tk8.6' / 'license.terms'
if tk_license.exists():
    shutil.copy2(tk_license, notices / 'Tcl-Tk-license.terms')
(notices / 'README.txt').write_text('This distribution includes Python, Tcl/Tk, Pillow and the PyInstaller bootloader. See the bundled license files and _internal for component notices. PyInstaller permits distribution under its bootloader exception. Pillow includes FreeType: portions of this software are copyright The FreeType Project (https://freetype.org). All rights reserved.\n', encoding='utf-8')
out = root / 'release'
out.mkdir(exist_ok=True)
archive = out / f'wallpaper-theme-sync-v{args.version}-windows-x64.zip'
with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as zipout:
    for file in sorted(package.rglob('*')):
        if file.is_file():
            zipout.write(file, Path('wallpaper-theme-sync') / file.relative_to(package))
digest = hashlib.sha256(archive.read_bytes()).hexdigest()
(out / 'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n', encoding='ascii')
print(f'{archive}: {archive.stat().st_size} bytes; SHA256 {digest}')
