"""Windows control: apps, folders, volume, brightness, screenshots, settings."""
import datetime
import subprocess
import time

from ._util import DRY, HOME, IS_WIN, known_folder, run_detached, start

# spoken name -> (launch target, process name used to close it)
APPS = {
    "notepad": ("notepad.exe", "notepad.exe"),
    "calculator": ("calc.exe", "CalculatorApp.exe"),
    "calc": ("calc.exe", "CalculatorApp.exe"),
    "paint": ("mspaint.exe", "mspaint.exe"),
    "file explorer": ("explorer.exe", None),
    "explorer": ("explorer.exe", None),
    "chrome": ("chrome", "chrome.exe"),
    "google chrome": ("chrome", "chrome.exe"),
    "edge": ("msedge", "msedge.exe"),
    "microsoft edge": ("msedge", "msedge.exe"),
    "firefox": ("firefox", "firefox.exe"),
    "word": ("winword", "WINWORD.EXE"),
    "microsoft word": ("winword", "WINWORD.EXE"),
    "excel": ("excel", "EXCEL.EXE"),
    "microsoft excel": ("excel", "EXCEL.EXE"),
    "powerpoint": ("powerpnt", "POWERPNT.EXE"),
    "vs code": ("code", "Code.exe"),
    "visual studio code": ("code", "Code.exe"),
    "code": ("code", "Code.exe"),
    "command prompt": ("cmd.exe", None),
    "cmd": ("cmd.exe", None),
    "powershell": ("powershell.exe", None),
    "task manager": ("taskmgr.exe", "Taskmgr.exe"),
    "settings": ("ms-settings:", None),
    "spotify": ("spotify", "Spotify.exe"),
    "snipping tool": ("snippingtool", "SnippingTool.exe"),
    "camera": ("microsoft.windows.camera:", "WindowsCamera.exe"),
    "clock": ("ms-clock:", None),
    "store": ("ms-windows-store:", None),
    "vlc": ("vlc", "vlc.exe"),
    "whatsapp": ("whatsapp:", "WhatsApp.exe"),
    "teams": ("msteams:", "ms-teams.exe"),
    "zoom": ("zoom", "Zoom.exe"),
}

SETTINGS_PAGES = {
    "wifi": "ms-settings:network-wifi", "wi-fi": "ms-settings:network-wifi",
    "bluetooth": "ms-settings:bluetooth", "display": "ms-settings:display",
    "sound": "ms-settings:sound", "battery": "ms-settings:batterysaver",
    "update": "ms-settings:windowsupdate", "windows update": "ms-settings:windowsupdate",
    "apps": "ms-settings:appsfeatures", "privacy": "ms-settings:privacy",
    "personalization": "ms-settings:personalization", "network": "ms-settings:network",
}


def open_app(name: str) -> str:
    name = name.lower().strip()
    if name in ("youtube", "google") or name.startswith("http"):
        return ""
    folder = known_folder(name.replace(" folder", ""))
    if folder is not None:
        return open_folder(name.replace(" folder", ""))
    entry = APPS.get(name)
    if not entry:
        # Try the Start-menu name anyway (works for many installed programs)
        if start(name):
            return f"Trying to open {name}."
        return f"I don't know how to open {name}."
    ok = start(entry[0])
    return f"Opening {name}." if ok else f"I couldn't open {name}."


def close_app(name: str) -> str:
    name = name.lower().strip()
    entry = APPS.get(name)
    if not entry or not entry[1]:
        return f"I can't close {name} safely."
    if DRY:
        return f"Closing {name}."
    if not IS_WIN:
        return "Closing apps works on Windows only."
    r = subprocess.run(["taskkill", "/IM", entry[1], "/F"], capture_output=True, text=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    return f"Closed {name}." if r.returncode == 0 else f"{name.title()} doesn't seem to be running."


def open_folder(name: str) -> str:
    p = known_folder(name)
    if p is None:
        return f"I don't know a folder called {name}."
    p.mkdir(parents=True, exist_ok=True)
    start(str(p))
    return f"Opening your {name} folder."


def open_settings(page: str = "") -> str:
    uri = SETTINGS_PAGES.get(page.lower().strip(), "ms-settings:")
    start(uri)
    return f"Opening {page or 'Windows'} settings."


# ---------------- volume ----------------
def _volume_iface():
    from ctypes import POINTER, cast
    from comtypes import CLSCTX_ALL
    from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
    dev = AudioUtilities.GetSpeakers()
    iface = dev.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
    return cast(iface, POINTER(IAudioEndpointVolume))


def _keys(key: str, n: int):
    import pyautogui
    for _ in range(n):
        pyautogui.press(key)


def set_volume(level: int) -> str:
    level = max(0, min(100, level))
    if DRY or not IS_WIN:
        return f"Volume set to {level} percent."
    try:
        _volume_iface().SetMasterVolumeLevelScalar(level / 100.0, None)
    except Exception:
        _keys("volumedown", 50)
        _keys("volumeup", level // 2)
    return f"Volume set to {level} percent."


def change_volume(direction: str, steps: int = 5) -> str:
    if DRY or not IS_WIN:
        return f"Volume {direction}."
    try:
        v = _volume_iface()
        cur = v.GetMasterVolumeLevelScalar()
        delta = 0.05 * steps * (1 if direction == "up" else -1)
        v.SetMasterVolumeLevelScalar(max(0.0, min(1.0, cur + delta)), None)
    except Exception:
        _keys("volumeup" if direction == "up" else "volumedown", steps)
    return f"Volume {direction}."


def mute(toggle_to=None) -> str:
    if DRY or not IS_WIN:
        return "Toggled mute."
    try:
        v = _volume_iface()
        state = (not v.GetMute()) if toggle_to is None else toggle_to
        v.SetMute(1 if state else 0, None)
        return "Muted." if state else "Unmuted."
    except Exception:
        _keys("volumemute", 1)
        return "Toggled mute."


def set_brightness(level: int) -> str:
    level = max(0, min(100, level))
    if DRY or not IS_WIN:
        return f"Brightness set to {level} percent."
    cmd = ("(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
           f".WmiSetBrightness(1,{level})")
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True,
                       creationflags=subprocess.CREATE_NO_WINDOW)
    return (f"Brightness set to {level} percent." if r.returncode == 0
            else "I couldn't change brightness on this display.")


# ---------------- misc ----------------
def screenshot() -> str:
    folder = HOME / "Pictures" / "KAE_Screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"screenshot_{datetime.datetime.now():%Y%m%d_%H%M%S}.png"
    if DRY:
        return f"Screenshot saved to {path.name}."
    try:
        import pyautogui
        pyautogui.screenshot(str(path))
        return f"Screenshot saved in Pictures, KAE Screenshots."
    except Exception as e:
        return f"Screenshot failed: {e}"


def lock_screen() -> str:
    if DRY or not IS_WIN:
        return "Locking the screen."
    run_detached(["rundll32.exe", "user32.dll,LockWorkStation"])
    return "Locking the screen."


def minimize_all() -> str:
    if not DRY:
        import pyautogui
        pyautogui.hotkey("win", "d")
    return "Showing the desktop."


def system_status() -> str:
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)
        ram = psutil.virtual_memory().percent
        b = psutil.sensors_battery()
        msg = f"CPU is at {cpu:.0f} percent and memory at {ram:.0f} percent."
        if b:
            msg += f" Battery is {b.percent:.0f} percent{', charging' if b.power_plugged else ''}."
        return msg
    except Exception as e:
        return f"I couldn't read system status: {e}"


def current_time() -> str:
    n = datetime.datetime.now()
    return f"It's {n.strftime('%I:%M %p').lstrip('0')}."


def current_date() -> str:
    n = datetime.datetime.now()
    return f"Today is {n.strftime('%A, %B %d, %Y')}."


def media_key(action: str) -> str:
    keymap = {"pause": "playpause", "play": "playpause", "resume": "playpause",
              "next": "nexttrack", "previous": "prevtrack"}
    if not DRY:
        import pyautogui
        pyautogui.press(keymap[action])
    return {"pause": "Paused.", "play": "Playing.", "resume": "Resuming.",
            "next": "Next track.", "previous": "Previous track."}[action]
