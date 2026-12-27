#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extraction layer: parse Markdown reading notes in content/ (or quartz/content/)
  -> tools/out/cards.md    (input for md2anki -> .apkg)
  -> tools/out/cards.json  (input for web SM-2 review app & reading journal)

Supported note conventions:
  frontmatter: title / author / tags (inline or YAML list)
  ### Concept Name  -> Q&A card ("什么是「Concept Name」？" + following body)
  - 问：… 答：…     -> Q&A card
  > [!quote]        -> Quote recall card
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import re
from typing import Any

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "out"
DECK_UUID = "583813da-5766-4cb8-b39f-ae0337e00001"


def resolve_content_dir(root: pathlib.Path = ROOT) -> pathlib.Path:
    """Prefer top-level content/, falling back to quartz/content/ for compatibility."""
    primary = root / "content"
    if primary.is_dir():
        return primary
    legacy = root / "quartz" / "content"
    if legacy.is_dir():
        return legacy
    raise FileNotFoundError(f"No content directory found at {primary} or {legacy}")


def stable_uuid(*parts: str) -> str:
    """Generate a deterministic UUID string from normalized key parts."""
    normalized = "||".join(p.strip() for p in parts)
    h = hashlib.md5(normalized.encode("utf-8")).hexdigest()
    return f"{h[0:8]}-{h[8:12]}-{h[12:16]}-{h[16:20]}-{h[20:32]}"


def parse_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse simple YAML frontmatter (supports CRLF, inline lists, and block lists)."""
    text = text.replace("\r\n", "\n")
    m = re.match(r"^---\n(.*?)\n---\n?", text, re.S)
    meta: dict[str, Any] = {}
    body = text
    if not m:
        return meta, body

    current_list_key: str | None = None
    for raw_line in m.group(1).splitlines():
        line = raw_line.rstrip()
        if not line.strip():
            continue
        list_item = re.match(r"^\s+-\s+(.*)$", line)
        if list_item and current_list_key is not None:
            meta[current_list_key].append(list_item.group(1).strip().strip("'\""))
            continue

        kv = re.match(r"^(\w+):\s*(.*)$", line)
        if kv:
            k, v = kv.group(1), kv.group(2).strip()
            if v == "":
                meta[k] = []
                current_list_key = k
            elif v.startswith("[") and v.endswith("]"):
                meta[k] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
                current_list_key = None
            else:
                meta[k] = v.strip("'\"")
                current_list_key = None
        else:
            current_list_key = None

    body = text[m.end():]
    return meta, body


def extract_cards(book: str, body: str) -> list[dict[str, str]]:
    """Extract concept Q&A, explicit Q&A, and quote cards from a note body."""
    body = body.replace("\r\n", "\n")
    cards: list[dict[str, str]] = []

    # 1) ### Concept Name -> Q&A
    for sec in re.split(r"(?:^|\n)### ", body)[1:]:
        head, _, rest = sec.partition("\n")
        title = head.strip()
        rest = re.split(r"\n## |\n# ", rest)[0]
        ans = re.sub(r"\*\s*（可挖空：[^）]*）\*", "", rest).strip()
        if title and ans:
            cards.append({"type": "qa", "front": f"什么是「{title}」？", "back": ans, "source": book})

    # 2) - 问：… 答：…
    for m in re.finditer(r"^[-*]\s*问：(.+?)\s*答：(.+?)(?=\n[-*]|\n##|\n#|\Z)", body, re.M | re.S):
        front = re.sub(r"\s+", " ", m.group(1)).strip()
        back = re.sub(r"\s+", " ", m.group(2)).strip()
        if front and back:
            cards.append({"type": "qa", "front": front, "back": back, "source": book})

    # 3) > [!quote] quote callout (supports multi-line blockquotes)
    for m in re.finditer(r"^>\s*\[!quote\][^\n]*\n((?:>\s*[^\n]*(?:\n|$))+)", body, re.M):
        lines = [re.sub(r"^>\s?", "", ln).strip() for ln in m.group(1).splitlines()]
        quote_text = " ".join(ln for ln in lines if ln)
        if quote_text:
            cards.append({
                "type": "quote",
                "front": f"金句出自《{book}》，原文是哪一句？",
                "back": quote_text,
                "source": book,
            })

    return cards


def build_cards(
    content_dir: pathlib.Path | None = None,
    out_dir: pathlib.Path = OUT,
    skip_index: bool = True,
) -> dict[str, Any]:
    """Read all notes in content_dir and emit cards.md + cards.json to out_dir."""
    src_dir = content_dir or resolve_content_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    all_cards: list[dict[str, str]] = []
    seen_ids: set[str] = set()
    md_lines = [f"# 读书笔记合集 ({DECK_UUID})", ""]
    book_count = 0

    for md in sorted(src_dir.glob("*.md")):
        if skip_index and md.name.lower() == "index.md":
            continue
        book_count += 1
        meta, body = parse_frontmatter(md.read_text(encoding="utf-8"))
        book = str(meta.get("title") or md.stem)
        for c in extract_cards(book, body):
            cid = stable_uuid(book, c["front"], c["back"] if c["type"] == "quote" else "")
            if cid in seen_ids:
                continue
            seen_ids.add(cid)
            c["id"] = cid
            all_cards.append(c)
            md_lines.append(f"## {c['front']} ({c['id']})")
            md_lines.append(c["back"])
            md_lines.append("")

    payload = {"deck": "读书笔记", "book_count": book_count, "cards": all_cards}
    (out_dir / "cards.md").write_text("\n".join(md_lines), encoding="utf-8")
    (out_dir / "cards.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"[notes_to_cards] {book_count} books, {len(all_cards)} cards -> {out_dir}/cards.md + cards.json")
    return payload


def main() -> None:
    build_cards()


if __name__ == "__main__":
    main()
