"""Reads what the office programs, the editor and the mail program have saved. Standard library only."""
import datetime as dt, email, email.policy, re, zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

O, T, X = ("{urn:oasis:names:tc:opendocument:xmlns:%s:1.0}" % n for n in ("office", "text", "table"))


def inner(e) -> str:
    """The text of a paragraph, with its spaces, tabs and line breaks; notes and changes are left out."""
    out = e.text or ""
    for c in e:
        if c.tag == T + "s": out += " " * int(c.get(T + "c", 1))
        elif c.tag == T + "tab": out += "\t"
        elif c.tag == T + "line-break": out += "\n"
        elif c.tag not in (O + "annotation", T + "note", T + "tracked-changes"): out += inner(c)
        out += c.tail or ""
    return out


def body(path: Path):
    return ET.fromstring(zipfile.ZipFile(path).read("content.xml")).find(f"{O}body")


def odt_lines(path: Path) -> list[str]:
    """Paragraphs and headings in their order, also from lists and tables, one line each."""
    out = []
    for e in body(path).iter():
        if e.tag in (T + "p", T + "h"): out += inner(e).replace("\xa0", " ").split("\n")
    return out


def ods_rows(path: Path) -> list[list]:
    """The first sheet: dates as dates, numbers as numbers, the rest as text; empty cells are None."""
    sheet = body(path).find(f".//{X}table"); rows = []
    for r in sheet.iter(X + "table-row"):
        row: list = []
        for c in r:
            if c.tag not in (X + "table-cell", X + "covered-table-cell"): continue
            kind = c.get(O + "value-type"); text = "\n".join(inner(p) for p in c.iter(T + "p")).strip(); x = dt.date.fromisoformat(c.get(O + "date-value")[:10]) if kind == "date" else float(c.get(O + "value")) if kind in ("float", "currency", "percentage") else text or None
            row += [x] * min(60, int(c.get(X + "number-columns-repeated", 1)))
        while row and row[-1] is None: row.pop()
        rows += [row] * min(60, int(r.get(X + "number-rows-repeated", 1)))
    while rows and not rows[-1]: rows.pop()
    return rows


def lines(path: Path) -> list[str]:
    """Any file somebody at this desk may have written, as lines; the cells of a table row stand side by side."""
    end = path.suffix.lower()
    try:
        if end in (".odt", ".ott"): return odt_lines(path)
        if end == ".ods": return ["  ".join(f"{x:%B} {x.day}, {x.year}" if isinstance(x, dt.date) else f"{x:g}" if isinstance(x, float) else str(x) for x in r if x is not None) for r in ods_rows(path)]
        if end in (".docx",): return ["".join(t.text or "" for t in p.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")) for p in ET.fromstring(zipfile.ZipFile(path).read("word/document.xml")).iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p")]
        if end in (".txt", ".md", ".csv", ""): return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except (KeyError, zipfile.BadZipFile, ET.ParseError, AttributeError): return []
    return []


def own_text(m) -> str:
    """What the writer of a mail has written, without the quoted mail below. The same rule as in desktop/serve.py."""
    b = m.get_body(("plain", "html")); text = b.get_content().replace("\r", "") if b else ""
    if b is not None and b.get_content_type() == "text/html": text = re.sub(r"<blockquote.*?</blockquote>", "", text, flags=re.S); text = re.sub(r"<[^>]+>", "", re.sub(r"<br\s*/?>|</p>|</div>", "\n", text))
    text = re.sub(r" \n(?=\S)", " ", text); return re.split(r"\n(?:On .{5,90}wrote:|[A-Z][\w .,<>@'-]+ wrote:|-{5,} ?Forwarded)", "\n" + text)[0].strip()


def mails(folder: Path) -> list[dict]:
    out = []
    for p in sorted(folder.glob("*.eml")): m = email.message_from_bytes(p.read_bytes(), policy=email.policy.default); out.append({"id": p.stem, "to": ", ".join(str(m[h]) for h in ("To", "Cc") if m[h]).lower(), "subject": str(m["Subject"] or ""), "text": own_text(m), "files": [a.get_filename() for a in m.iter_attachments()]})
    return out
