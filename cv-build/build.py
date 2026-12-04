#!/usr/bin/env python3
"""Genera la página web y los 3 CV en PDF a partir de cv.json.

Uso:  python cv-build/build.py            (páginas + PDFs)
      python cv-build/build.py --no-pdf   (solo páginas y HTML de los CV)

Salidas: index.html, portfolio.html y downloads/*.pdf
"""
import html
import json
import re
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, Undefined

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "cv-build"
OUT_TMP = BUILD / ".out"

PDFS = [
    ("cv_extended.html.j2", "en", "Cala-Moreno_CV_Extended_2026_EN.pdf"),
    ("cv_extended.html.j2", "es", "CV_Academico_Extendido_2026.pdf"),
    ("cv_executive.html.j2", "en", "Cala-Moreno_CV_Executive_2026_EN.pdf"),
]
PAGES = ["index.html", "portfolio.html"]

URL_RE = re.compile(r"(https?://[^\s<]+[^\s<.,;)])")


def md(text):
    """Texto -> HTML seguro: **negrita**, *cursiva* y enlaces automáticos."""
    if text is None:
        return ""
    t = html.escape(str(text), quote=False)
    t = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", t)
    t = re.sub(r"\*(.+?)\*", r"<em>\1</em>", t)
    t = URL_RE.sub(r'<a href="\1">\1</a>', t)
    return t


def strip_md(text):
    return re.sub(r"\*+", "", text or "")


def pub_link(p):
    if p.get("doi"):
        return "https://doi.org/" + p["doi"]
    return p.get("url")


def cite(p, lang):
    """Cita APA de una publicación (usa 'cite' si viene escrita a mano)."""
    if p.get("cite"):
        c = p["cite"]
        return c[lang] if isinstance(c, dict) else c
    title = p["title"].rstrip(".")
    head = f"{p['authors']} ({p['year']}). {title}." if p.get("authors") else f"{title}. ({p['year']})."
    src = f"*{p['journal']}*"
    if p.get("volume"):
        src += f", *{p['volume']}*"
        if p.get("issue"):
            src += f"({p['issue']})"
    elif p.get("issue"):
        src += f", ({p['issue']})"
    if p.get("pages"):
        src += f", {p['pages']}"
    out = f"{head} {src}."
    if p.get("label"):
        out = out.replace(f"{title}.", f"{title} [{p['label'][lang]}].", 1)
    link = pub_link(p)
    if link:
        out += f" {link}"
    return out


def load():
    data = json.loads((ROOT / "cv.json").read_text(encoding="utf-8"))
    pubs = data["publications"]
    for p in pubs:
        if p.get("type") not in ("peer_reviewed", "conference_paper"):
            sys.exit(f"Publicación con type inválido: {p.get('title')}")
        if not p.get("authors") and not p.get("cite"):
            print(f"AVISO: faltan los autores de «{p['title']}»", file=sys.stderr)
    # más recientes primero (el orden dentro de un mismo año se respeta)
    pubs.sort(key=lambda p: -int(p["year"]))
    data["peer_reviewed"] = [p for p in pubs if p["type"] == "peer_reviewed"]
    data["new_conference_papers"] = [p for p in pubs if p["type"] == "conference_paper"]
    data["metrics"]["peer_reviewed"] = len(data["peer_reviewed"])
    data["primary_email"] = next(e["address"] for e in data["emails"] if e.get("primary"))
    data["other_emails"] = [e["address"] for e in data["emails"] if not e.get("primary")]
    return data


def env():
    e = Environment(
        loader=FileSystemLoader(BUILD / "templates"),
        undefined=Undefined,
        autoescape=False,
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    e.filters["md"] = md
    e.filters["plain"] = strip_md
    e.filters["esc"] = lambda s: html.escape(str(s))
    e.globals["cite"] = cite
    e.globals["pub_link"] = pub_link
    return e


def main():
    data = load()
    e = env()
    fonts = (BUILD / "fonts").as_uri()

    for page in PAGES:
        out = e.get_template(page + ".j2").render(cv=data)
        (ROOT / page).write_text(out, encoding="utf-8")
        print("ok", page)

    OUT_TMP.mkdir(exist_ok=True)
    html_files = []
    for tpl, lang, pdf in PDFS:
        out = e.get_template(tpl).render(cv=data, L=lang, fonts=fonts)
        f = OUT_TMP / (Path(pdf).stem + ".html")
        f.write_text(out, encoding="utf-8")
        html_files.append((f, ROOT / "downloads" / pdf))

    if "--no-pdf" in sys.argv:
        return

    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page()
        for src, dst in html_files:
            page.goto(src.as_uri(), wait_until="networkidle")
            page.pdf(path=str(dst), format="A4", print_background=True, prefer_css_page_size=True)
            print("ok", dst.relative_to(ROOT))
        browser.close()


if __name__ == "__main__":
    main()
