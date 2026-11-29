"""On-demand wallpaper picker. Not used by the resident listener."""
import argparse
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image, ImageOps, ImageTk

ROOT = Path(sys.executable).resolve().parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
EXE = ROOT / 'WallpaperThemeSync.exe'
kernel = ctypes.WinDLL('kernel32', use_last_error=True)
kernel.OpenMutexW.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.LPCWSTR]
kernel.OpenMutexW.restype = wintypes.HANDLE
kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel.WaitForSingleObject.restype = wintypes.DWORD
kernel.ReleaseMutex.argtypes = [wintypes.HANDLE]
kernel.CloseHandle.argtypes = [wintypes.HANDLE]


def apply_images(light, dark):
    """Prepare both images first, then stop, atomically replace, and resume."""
    sources = {'light': Path(light), 'dark': Path(dark)}
    with tempfile.TemporaryDirectory(prefix='picker-', dir=ROOT) as temporary:
        staging = Path(temporary)
        manifest = {}
        for mode, source in sources.items():
            source = source.resolve(strict=True)
            output = staging / (mode + '.bmp')
            with Image.open(source) as image:
                image.seek(0)
                rgb = ImageOps.exif_transpose(image).convert('RGB')
                rgb.save(output, format='BMP')
                size = rgb.size
            manifest[mode] = {'source': str(source), 'size': size,
                              'bmp_bytes': output.stat().st_size,
                              'sha256': hashlib.sha256(output.read_bytes()).hexdigest()}
        (staging / 'images.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')
        mutex = kernel.OpenMutexW(0x00100001, False, 'Local\\AwaWallpaperThemeSync')
        running = bool(mutex)
        if not running and ctypes.get_last_error() != 2:
            raise ctypes.WinError(ctypes.get_last_error())
        acquired = False
        try:
            if running:
                subprocess.run([str(EXE), '--stop'], check=True, timeout=5, creationflags=subprocess.CREATE_NO_WINDOW)
                wait = kernel.WaitForSingleObject(mutex, 5000)
                acquired = wait in (0, 0x80)
                if not acquired:
                    raise RuntimeError('监听程序未能及时退出，图片未更改。')
            moved = []
            try:
                for name in ('light.bmp', 'dark.bmp', 'images.json'):
                    target = ROOT / name
                    backup = staging / ('backup-' + name)
                    existed = target.exists()
                    if existed:
                        os.replace(target, backup)
                    moved.append((target, backup if existed else None))
                    os.replace(staging / name, target)
            except Exception:
                for target, backup in reversed(moved):
                    if backup is not None:
                        os.replace(backup, target)
                    else:
                        target.unlink(missing_ok=True)
                raise
        finally:
            if acquired:
                kernel.ReleaseMutex(mutex)
            if mutex:
                kernel.CloseHandle(mutex)
            if running and acquired:
                subprocess.Popen([str(EXE)], cwd=ROOT, close_fds=True)
        return manifest


def show_picker(smoke_test=False):
    window = tk.Tk()
    window.title('深浅色壁纸设置')
    window.geometry('760x620')
    window.minsize(660, 580)
    frame = ttk.Frame(window, padding=18)
    frame.pack(fill='both', expand=True)
    ttk.Label(frame, text='选择两张图片，点击“应用”即可生效。', font=('Microsoft YaHei UI', 12)).pack(anchor='w')
    ttk.Label(frame, text='支持 WebP、PNG、JPEG、BMP 等；原图保留。此窗口关闭后不占后台资源。').pack(anchor='w', pady=(6, 12))
    manifest_path = ROOT / 'images.json'
    config = json.loads(manifest_path.read_text(encoding='utf-8-sig')) if manifest_path.exists() else {
        'light': {'source': ''}, 'dark': {'source': ''}}
    paths, previews, holders = {}, {}, {}
    for mode, label in [('light', '浅色模式'), ('dark', '深色模式')]:
        group = ttk.LabelFrame(frame, text=label, padding=8)
        group.pack(fill='x', pady=5)
        row = ttk.Frame(group)
        row.pack(fill='x')
        paths[mode] = tk.StringVar(value=config[mode]['source'])
        ttk.Entry(row, textvariable=paths[mode], state='readonly').pack(side='left', fill='x', expand=True)
        previews[mode] = ttk.Label(group)
        previews[mode].pack(pady=4)

        def update_preview(which):
            try:
                with Image.open(paths[which].get()) as image:
                    image = ImageOps.exif_transpose(image)
                    thumb = ImageOps.contain(image, (650, 108))
                    holders[which] = ImageTk.PhotoImage(thumb)
                previews[which].configure(image=holders[which], text='')
            except Exception:
                previews[which].configure(image='', text='原文件不可用；请选择新的图片。')

        def choose(which=mode):
            selected = filedialog.askopenfilename(parent=window, title='选择浅色壁纸' if which == 'light' else '选择深色壁纸',
                initialdir=str(Path(paths[which].get()).parent),
                filetypes=[('图片', '*.webp *.png *.jpg *.jpeg *.bmp *.tif *.tiff'), ('所有文件', '*.*')])
            if selected:
                paths[which].set(selected)
                update_preview(which)
        ttk.Button(row, text='选择图片…', command=choose).pack(side='left', padx=(8, 0))
        update_preview(mode)
    auto_start = tk.BooleanVar(value=not manifest_path.exists())
    ttk.Checkbutton(frame, text='启用登录自启，并立即启动壁纸跟随', variable=auto_start).pack(anchor='w', pady=4)
    status = tk.StringVar(value='壁纸布局沿用 Windows 的当前设置。预览显示完整图片。')
    ttk.Label(frame, textvariable=status).pack(anchor='w', pady=8)

    def apply():
        button.configure(state='disabled')
        status.set('正在转换和应用，请稍候…')
        window.update_idletasks()
        try:
            apply_images(paths['light'].get(), paths['dark'].get())
            if auto_start.get():
                result = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass',
                    '-File', str(ROOT / 'Enable.ps1')], capture_output=True, timeout=15,
                    creationflags=subprocess.CREATE_NO_WINDOW)
                if result.returncode:
                    raise RuntimeError('图片已保存，但启用自启失败：' + result.stderr.decode(errors='replace'))
        except Exception as error:
            messagebox.showerror('未能应用', str(error), parent=window)
            status.set('应用失败。请检查图片路径；已有图片会在写入失败时恢复。')
        else:
            if auto_start.get():
                status.set('已保存，已启动壁纸跟随并启用登录自启。')
            else:
                status.set('已保存。正在运行的监听程序已重启，自启设置保持不变。')
            messagebox.showinfo('已保存', status.get(), parent=window)
        finally:
            button.configure(state='normal')
    button = ttk.Button(frame, text='应用', command=apply)
    button.pack(side='right', padx=5)
    ttk.Button(frame, text='关闭', command=window.destroy).pack(side='right', padx=5)
    if smoke_test:
        with tempfile.TemporaryDirectory(prefix='wallpaper-codecs-') as temporary:
            for extension in ('webp', 'png', 'jpg', 'bmp'):
                sample = Path(temporary) / ('sample.' + extension)
                Image.new('RGB', (24, 16), 'white').save(sample)
                with Image.open(sample) as image:
                    image.load()
                    ImageTk.PhotoImage(image)
        window.after(300, window.destroy)
    window.mainloop()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--apply', nargs=2, metavar=('LIGHT', 'DARK'))
    parser.add_argument('--smoke-test', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.apply:
        report = apply_images(*args.apply)
        if sys.stdout is not None:
            print(json.dumps(report, ensure_ascii=True))
    else:
        show_picker(smoke_test=args.smoke_test)
