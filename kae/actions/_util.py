import os
import subprocess
import sys
from pathlib import Path

IS_WIN = sys.platform == "win32"
DRY = bool(os.environ.get("KAE_DRY_RUN"))   # used by the test-suite: never launch anything

HOME = Path.home()


def known_folder(name: str):
    name = name.lower().strip()
    table = {
        "downloads": HOME / "Downloads", "download": HOME / "Downloads",
        "documents": HOME / "Documents", "document": HOME / "Documents",
        "desktop": HOME / "Desktop", "pictures": HOME / "Pictures", "photos": HOME / "Pictures",
        "music": HOME / "Music", "videos": HOME / "Videos", "home": HOME,
    }
    return table.get(name)


def run_detached(args):
    if DRY:
        return True
    try:
        subprocess.Popen(args, shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return True
    except Exception:
        return False


def start(target: str) -> bool:
    """Windows 'start' - opens exe names, URLs, folders, ms-settings: URIs."""
    if DRY:
        return True
    if not IS_WIN:
        return run_detached(["xdg-open", target])
    try:
        subprocess.Popen(["cmd", "/c", "start", "", target], creationflags=subprocess.CREATE_NO_WINDOW)
        return True
    except Exception:
        return False


def safe_path(p: Path) -> bool:
    """Only allow file operations inside the user's home folder."""
    try:
        p.resolve().relative_to(HOME.resolve())
        return True
    except Exception:
        return False
