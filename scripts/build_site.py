#!/usr/bin/env python3
"""
Builds the static site (docs/ - GitHub Pages serves this folder directly)
from the markdown entries + the running tracker.json dataset.

No framework dependency on purpose - keeps the pipeline resilient to
run unattended in CI without a fragile node_modules build step.
"""

import json
import re
from pathlib import Path

import markdown  # pip install markdown

REPO_ROOT = Path(__file__).resolve().parents[1]
ENTRIES_DIR = REPO_ROOT / "site" / "entries"
TEMPLATES_DIR = REPO_ROOT / "site" / "templates"
TRACKER_PATH = REPO_ROOT / "data" / "tracker.json"
OUT_DIR = REPO_ROOT / "docs"


def load_template(name: str) -> str:
    return (TEMPLATES_DIR / name).read_text()


def build_entry_pages(page_tpl: str) -> list[dict]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    entries_meta = []

    for md_path in sorted(ENTRIES_DIR.glob("*.md"), reverse=True):
        raw_md = md_path.read_text()
        title_match = re.search(r"^# (.+)$", raw_md, re.MULTILINE)
        title = title_match.group(1) if title_match else md_path.stem
        html_body = markdown.markdown(raw_md)

        page_html = page_tpl.replace("{{TITLE}}", title).replace("{{BODY}}", html_body)
        out_name = md_path.with_suffix(".html").name
        (OUT_DIR / out_name).write_text(page_html)

        entries_meta.append({"title": title, "file": out_name, "slug": md_path.stem})

    return entries_meta


def build_index(index_tpl: str, entries_meta: list[dict]) -> None:
    links = "\n".join(
        f'<li><a href="{e["file"]}">{e["title"]}</a></li>' for e in entries_meta
    )
    index_html = index_tpl.replace("{{ENTRY_LIST}}", links or "<li>No entries yet.</li>")
    (OUT_DIR / "index.html").write_text(index_html)


def main() -> None:
    page_tpl = load_template("entry.html")
    index_tpl = load_template("index.html")

    entries_meta = build_entry_pages(page_tpl)
    build_index(index_tpl, entries_meta)

    # copy tracker.json into docs/ so it's a queryable public dataset too -
    # this is part of what makes it "original value" rather than a rewrite.
    if TRACKER_PATH.exists():
        (OUT_DIR / "tracker.json").write_text(TRACKER_PATH.read_text())

    print(f"Built {len(entries_meta)} entries into {OUT_DIR}")


if __name__ == "__main__":
    main()
