# Wallpaper Theme Sync

Windows 系统深浅色变化时自动切换静态壁纸。原生 C / Win32 监听程序通过注册表事件通知工作，空闲时阻塞等待，不使用轮询或定时器。另附按需打开的图形选图工具。

## 功能

- 跟随 `SystemUsesLightTheme`，登录启动时同步一次。
- `RegNotifyChangeKeyValue` + `WaitForMultipleObjects(INFINITE)` 等待事件。
- 使用 Windows `IDesktopWallpaper` 换图，不改变系统自身的主题切换时间。
- 单实例互斥量，支持 `--stop` 正常退出。
- GUI 分别选择浅色、深色图片，支持 WebP、PNG、JPEG、BMP 等 Pillow 支持的格式。
- 图片预转换为 RGB BMP，保留原图；更新前完成转换，替换失败时恢复原文件。
- 仅运行中的监听程序会在应用图片后重启，已停用状态保持不变。

本仓库不附带壁纸、个人配置或编译产物。

## 环境

Windows 10 / 11 当前用户桌面会话；已在 Windows build 26300 上验证。需要允许更改桌面壁纸的系统策略。

编译需要 MinGW-w64 GCC。图形选图需要 Python 3.10+、Tkinter 和 Pillow。Python 仅供选图时使用，后台原生监听程序不依赖 Python、.NET 或第三方运行库。

## 直接安装（推荐）

从 GitHub Releases 下载 `wallpaper-theme-sync-v0.1.0-windows-x64.zip`，解压整个文件夹后双击 `Install.cmd`。独立包自带选图工具所需运行环境，无需安装 Python，也无需管理员权限。必须保留 `_internal` 目录。

1. 安装后会打开选图窗口；也可使用桌面的 `Wallpaper Settings` 快捷方式。
2. 选择浅色和深色图片，保留“启用登录自启，并立即启动壁纸跟随”选中，点击“应用”。
3. 以后打开同一快捷方式更换图片。关闭窗口后仅原生监听程序留在后台。

默认安装到 `%LOCALAPPDATA%\\WallpaperThemeSync`。安装脚本拒绝覆盖已有目录；升级前先停用旧版本并备份安装目录和配置，再将旧目录移走后安装。包内不附带壁纸。

双击安装目录的 `Disable.cmd` 停止并取消自启，`Enable.cmd` 恢复。卸载前先停用、在 Windows 中选择其他壁纸，再删除安装目录及自己创建的设置快捷方式。

发布包未进行代码签名，Windows 可能显示来源提示。`SHA256SUMS.txt` 提供 ZIP 的 SHA-256；可用 `Get-FileHash -Algorithm SHA256` 核对。校验和用于检查下载完整性。

## 从源码构建与安装

在 PowerShell 中执行，替换编译器和 Python 路径为自己的环境：

```powershell
python -m pip install -r requirements.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\Build.ps1 -Compiler gcc
powershell -NoProfile -ExecutionPolicy Bypass -File .\Install.ps1 -Python python
```

默认安装到 `%LOCALAPPDATA%\WallpaperThemeSync`，安装脚本拒绝覆盖已有目录。Python 参数也可以是某个已安装解释器的完整路径。安装目录应处于正常用户可访问的位置，避免使用受限的临时目录。

1. 打开安装目录中的 `Wallpaper Settings.lnk`。
2. 分别选择两张图片并点击“应用”。默认会启用监听及自启；取消勾选则只保存配置。
3. 也可以单独启用监听及登录自启：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\WallpaperThemeSync\Enable.ps1"
```

以后使用同一快捷方式更换图片。关闭选图窗口后没有额外后台脚本。预览显示完整图片；实际桌面沿用 Windows 的“填充”等布局，竖幅图片可能被裁切。

## 构建发行包

在 Windows x64 Python 环境中运行：

```powershell
python -m pip install -r requirements-build.txt
python build_release.py --version 0.1.0 --compiler gcc
```

脚本构建原生监听器，并用 PyInstaller 目录模式打包选图工具，输出 `release/` 中的 ZIP 和 `SHA256SUMS.txt`。包内包含运行依赖和第三方许可。构建结果不包含个人图片和配置。

## 停止和移除

仅停止本次运行：

```powershell
& "$env:LOCALAPPDATA\WallpaperThemeSync\WallpaperThemeSync.exe" --stop
```

停止并取消登录自启：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\WallpaperThemeSync\Disable.ps1"
```

再次启用使用 `Enable.ps1`。完全移除前先停用、在 Windows 设置中选择其他壁纸，再删除安装目录。没有系统服务或计划任务需要清理。

## 验证与开销

```powershell
python -m unittest -v test_customize
```

测试使用临时目录和模拟的“监听程序未运行”状态，验证首次配置、无效图片保护和部分写入失败后的恢复，不修改实际桌面。

开发机器上已验证真实系统模式深色→浅色切换、初始同步、单实例防护和正常退出。一次 10 秒空闲采样 CPU 时间增量为 0 毫秒，私有内存约 1.6 MiB，工作集约 10.5 MiB，原生可执行文件约 28 KiB。这是单次测量，不能保证绝对零开销；切换时仍会读取图片并刷新桌面。

BMP 使用更多磁盘空间，避免每次切换解码 WebP。两张 2K 图片可能占数十 MiB，具体取决于尺寸。

## 文件

- `WallpaperThemeSync.c`：独立原生监听程序；图片固定为可执行文件同目录的 `light.bmp` / `dark.bmp`。
- `Customize.py`：按需选图、转换、替换和重启工具。
- `Build.ps1` / `Install.ps1`：构建和当前用户安装。
- `Enable.ps1` / `Disable.ps1`：当前用户 Startup 快捷方式管理。
- `test_customize.py`：文件更新回归测试。

运行中生成的 `images.json` 包含原图本机路径，`error.txt` 保存壁纸接口失败信息（UTF-16LE）；均已排除出 Git。更换 Python 安装位置后需重新创建选图快捷方式，原生监听程序不受影响。

当前工具假定单用户会话、每个深浅模式各一张图片，所有显示器使用相同图片。不包含自动更新或自动恢复失败进程；API 出错会退出，修正环境后可手动启动可执行文件。配置窗口应一次只开一个。
