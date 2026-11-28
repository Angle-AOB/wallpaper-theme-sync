#define UNICODE
#define _UNICODE
#define WIN32_LEAN_AND_MEAN
#define _WIN32_WINNT 0x0602
#define COBJMACROS
#define INITGUID
#include <windows.h>
#include <shobjidl.h>
#include <wchar.h>

static const wchar_t *keyPath = L"Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize";
static const wchar_t *mutexName = L"Local\\AwaWallpaperThemeSync";
static const wchar_t *stopName = L"Local\\AwaWallpaperThemeSyncStop";

static int applyWallpaper(int light) {
    wchar_t path[32768];
    DWORD len = GetModuleFileNameW(NULL, path, 32768);
    if (!len || len >= 32768) return 10;
    wchar_t *slash = wcsrchr(path, L'\\');
    if (!slash || (slash - path) + 12 >= 32768) return 10;
    wcscpy(slash + 1, light ? L"light.bmp" : L"dark.bmp");
    if (GetFileAttributesW(path) == INVALID_FILE_ATTRIBUTES) return 11;
    HRESULT hr = CoInitializeEx(NULL, COINIT_APARTMENTTHREADED);
    if (FAILED(hr)) return 13;
    IDesktopWallpaper *desktop = NULL;
    hr = CoCreateInstance(&CLSID_DesktopWallpaper, NULL, CLSCTX_ALL,
        &IID_IDesktopWallpaper, (void **)&desktop);
    if (SUCCEEDED(hr)) {
        hr = IDesktopWallpaper_SetWallpaper(desktop, NULL, path);
        IDesktopWallpaper_Release(desktop);
    }
    CoUninitialize();
    if (SUCCEEDED(hr)) return 0;
    wchar_t message[80];
    wsprintfW(message, L"IDesktopWallpaper failed: 0x%08lx\r\n", (unsigned long)hr);
    wcscpy(slash + 1, L"error.txt");
    HANDLE log = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (log != INVALID_HANDLE_VALUE) {
        DWORD written;
        WriteFile(log, message, (DWORD)(wcslen(message) * sizeof(wchar_t)), &written, NULL);
        CloseHandle(log);
    }
    return 12;
}

int WINAPI WinMain(HINSTANCE instance, HINSTANCE previous, LPSTR cmd, int show) {
    (void)instance; (void)previous; (void)cmd; (void)show;
    const wchar_t *args = GetCommandLineW();
    if (wcsstr(args, L"--stop")) {
        HANDLE stop = OpenEventW(EVENT_MODIFY_STATE, FALSE, stopName);
        if (!stop) return GetLastError() == ERROR_FILE_NOT_FOUND ? 0 : 20;
        BOOL ok = SetEvent(stop); CloseHandle(stop); return ok ? 0 : 21;
    }
    if (wcsstr(args, L"--apply-light")) return applyWallpaper(1);
    if (wcsstr(args, L"--apply-dark")) return applyWallpaper(0);
    HANDLE singleton = CreateMutexW(NULL, TRUE, mutexName);
    if (!singleton) return 22;
    if (GetLastError() == ERROR_ALREADY_EXISTS) { CloseHandle(singleton); return 0; }
    HKEY key = NULL;
    int result = 0;
    HANDLE events[2] = {NULL, NULL};
    if (RegOpenKeyExW(HKEY_CURRENT_USER, keyPath, 0, KEY_QUERY_VALUE | KEY_NOTIFY, &key) != ERROR_SUCCESS) {
        result = 23; goto done;
    }
    events[0] = CreateEventW(NULL, TRUE, FALSE, stopName);
    events[1] = CreateEventW(NULL, FALSE, FALSE, NULL);
    if (!events[0] || !events[1]) { result = 24; goto done; }
    int last = -1;
    for (;;) {
        /* Arm before reading so a concurrent change cannot be lost. */
        if (RegNotifyChangeKeyValue(key, FALSE, REG_NOTIFY_CHANGE_LAST_SET, events[1], TRUE) != ERROR_SUCCESS) {
            result = 25; break;
        }
        DWORD value = 1, type = 0, size = sizeof(value);
        LONG status = RegQueryValueExW(key, L"SystemUsesLightTheme", NULL, &type, (LPBYTE)&value, &size);
        if (status != ERROR_SUCCESS || type != REG_DWORD || size != sizeof(value)) { result = 26; break; }
        int light = value != 0;
        if (light != last) {
            result = applyWallpaper(light);
            if (result) break;
            last = light;
        }
        DWORD wait = WaitForMultipleObjects(2, events, FALSE, INFINITE);
        if (wait == WAIT_OBJECT_0) break;
        if (wait != WAIT_OBJECT_0 + 1) { result = 27; break; }
    }
done:
    if (key) RegCloseKey(key);
    if (events[0]) CloseHandle(events[0]);
    if (events[1]) CloseHandle(events[1]);
    ReleaseMutex(singleton); CloseHandle(singleton);
    return result;
}
