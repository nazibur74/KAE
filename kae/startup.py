"""Start KAE with Windows (current-user Run key; no admin rights needed)."""
import sys

KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
NAME = "KAE Assistant"


def _command():
    import os
    if getattr(sys, "frozen", False):                      # built .exe
        return f'"{sys.executable}" --minimized'
    py = sys.executable.replace("python.exe", "pythonw.exe")
    main = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "main.py")
    return f'"{py}" "{main}" --minimized'


def set_enabled(on: bool) -> bool:
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
            if on:
                winreg.SetValueEx(k, NAME, 0, winreg.REG_SZ, _command())
            else:
                try:
                    winreg.DeleteValue(k, NAME)
                except FileNotFoundError:
                    pass
        return True
    except OSError:
        return False
