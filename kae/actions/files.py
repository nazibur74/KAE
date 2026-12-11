"""File management - create, find, move, organize, list. Confined to your home folder.
KAE never deletes anything."""
import re
import shutil
from pathlib import Path

from ._util import HOME, known_folder, safe_path, start

BAD = re.compile(r'[<>:"/\\|?*]')

TYPES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp", ".svg"},
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".ppt", ".pptx", ".xls", ".xlsx", ".csv", ".odt"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".wmv"},
    "Music": {".mp3", ".wav", ".flac", ".m4a", ".aac"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Programs": {".exe", ".msi"},
    "Code": {".py", ".js", ".html", ".css", ".java", ".cpp", ".c", ".ipynb", ".json"},
}


def clean(name: str) -> str:
    return BAD.sub("", name).strip().strip(".") or "untitled"


def resolve_location(phrase: str, default=None) -> Path:
    phrase = (phrase or "").lower().replace(" folder", "").strip()
    return known_folder(phrase) or default or (HOME / "Documents")


def create_folder(name: str, where: str = "") -> str:
    base = resolve_location(where)
    p = base / clean(name)
    if not safe_path(p):
        return "I only work inside your user folder."
    p.mkdir(parents=True, exist_ok=True)
    return f"Created folder {p.name} in {base.name}."


def create_file(name: str, where: str = "") -> str:
    base = resolve_location(where)
    fn = clean(name)
    if "." not in fn:
        fn += ".txt"
    p = base / fn
    if not safe_path(p):
        return "I only work inside your user folder."
    base.mkdir(parents=True, exist_ok=True)
    if p.exists():
        return f"{p.name} already exists in {base.name}."
    p.touch()
    return f"Created file {p.name} in {base.name}."


def find_file(query: str, limit: int = 5):
    q = query.lower().strip()
    hits = []
    for root in ("Desktop", "Documents", "Downloads", "Pictures", "Videos", "Music"):
        base = HOME / root
        if not base.exists():
            continue
        try:
            for p in base.rglob("*"):
                if q in p.name.lower() and p.is_file():
                    hits.append(p)
                    if len(hits) >= limit:
                        return hits
        except Exception:
            continue
    return hits


def find_and_report(query: str, open_it: bool = False) -> str:
    hits = find_file(query)
    if not hits:
        return f"I couldn't find a file named {query}."
    if open_it:
        start(str(hits[0]))
        return f"Opening {hits[0].name}."
    names = ", ".join(h.name for h in hits[:3])
    start(str(hits[0].parent))
    return f"Found {len(hits)}: {names}. I opened the folder."


def move_file(name: str, dest: str) -> str:
    hits = find_file(name, 1)
    if not hits:
        return f"I couldn't find {name}."
    target = known_folder(dest.replace(" folder", "")) or (HOME / "Documents" / clean(dest))
    if not safe_path(target):
        return "I only work inside your user folder."
    target.mkdir(parents=True, exist_ok=True)
    final = target / hits[0].name
    if final.exists():
        return f"{final.name} already exists in {target.name}."
    shutil.move(str(hits[0]), str(final))
    return f"Moved {hits[0].name} to {target.name}."


def organize_folder(where: str = "downloads") -> str:
    base = known_folder(where.replace(" folder", "")) or (HOME / "Downloads")
    if not base.exists():
        return "That folder doesn't exist."
    moved = 0
    for f in base.iterdir():
        if not f.is_file() or f.name.startswith("."):
            continue
        for cat, exts in TYPES.items():
            if f.suffix.lower() in exts:
                dest = base / cat
                dest.mkdir(exist_ok=True)
                if not (dest / f.name).exists():
                    shutil.move(str(f), str(dest / f.name))
                    moved += 1
                break
    return f"Organized {moved} files in {base.name} into folders by type." if moved else f"{base.name} is already tidy."


def list_folder(where: str) -> str:
    base = known_folder(where.replace(" folder", ""))
    if not base or not base.exists():
        return "I couldn't find that folder."
    items = sorted(p.name for p in base.iterdir() if not p.name.startswith("."))
    if not items:
        return f"{base.name} is empty."
    return f"{base.name} has {len(items)} items. First few: " + ", ".join(items[:5]) + "."
