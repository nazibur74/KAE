"""Word / Excel / coding helpers."""
import datetime
import re

from ._util import DRY, HOME, start
from .files import clean

DOCS = HOME / "Documents" / "KAE"


def create_word(name: str, text: str = "") -> str:
    DOCS.mkdir(parents=True, exist_ok=True)
    p = DOCS / (clean(name) + ".docx")
    from docx import Document
    d = Document()
    d.add_heading(name.title(), 1)
    if text:
        d.add_paragraph(text)
    d.save(str(p))
    start(str(p))
    return f"Created Word document {p.name} in Documents, KAE."


def create_excel(name: str) -> str:
    DOCS.mkdir(parents=True, exist_ok=True)
    p = DOCS / (clean(name) + ".xlsx")
    from openpyxl import Workbook
    wb = Workbook()
    wb.active.title = "Sheet1"
    wb.save(str(p))
    start(str(p))
    return f"Created Excel workbook {p.name} in Documents, KAE."


def extract_code(reply: str) -> str:
    m = re.search(r"```[a-zA-Z0-9+#]*\n(.*?)```", reply, re.S)
    return (m.group(1) if m else reply).strip() + "\n"


def save_code(task: str, code_text: str, lang: str = "python") -> str:
    ext = {"python": ".py", "javascript": ".js", "html": ".html", "java": ".java", "c++": ".cpp", "sql": ".sql"}.get(lang, ".txt")
    folder = HOME / "Documents" / "KAE" / "code"
    folder.mkdir(parents=True, exist_ok=True)
    slug = clean(re.sub(r"\s+", "_", task.lower()))[:40] or datetime.datetime.now().strftime("%H%M%S")
    p = folder / (slug + ext)
    p.write_text(extract_code(code_text), encoding="utf-8")
    start(str(p))
    return f"I wrote the code and saved it as {p.name} in Documents, KAE, code."
