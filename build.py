#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-command pipeline: Markdown notes -> cards.json/cards.md -> review.html + notes.html (+ optional .apkg).

Usage:
  python build.py                  # Build into tools/out/
  python build.py --sync-docs      # Build and sync docs/index.html + docs/review.html
  python build.py --skip-anki      # Skip md2anki .apkg export
"""
from __future__ import annotations

import argparse
import pathlib
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
TOOLS = ROOT / "tools"
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

from build_notes_html import build_notes  # noqa: E402
from build_review_html import build_review  # noqa: E402
from notes_to_cards import build_cards, resolve_content_dir  # noqa: E402


def export_anki(out_dir: pathlib.Path) -> bool:
    """Export cards.md to notes.apkg if md2anki is installed."""
    md2anki_bin = shutil.which("md2anki")
    if not md2anki_bin:
        print("[md2anki] skipped (md2anki CLI not found; install via `pip install -r requirements.txt`)")
        return False
    cmd = [md2anki_bin, str(out_dir / "cards.md"), "-o-anki", str(out_dir / "notes.apkg")]
    subprocess.run(cmd, cwd=ROOT, check=True)
    print(f"[md2anki] exported -> {out_dir / 'notes.apkg'}")
    return True


def run_pipeline(
    content_dir: pathlib.Path | None = None,
    out_dir: pathlib.Path = TOOLS / "out",
    sync_docs: bool = False,
    skip_anki: bool = False,
) -> dict[str, object]:
    """Run the full build pipeline in-process and return build metrics."""
    t0 = time.perf_counter()
    src_dir = content_dir or resolve_content_dir(ROOT)

    cards_payload = build_cards(content_dir=src_dir, out_dir=out_dir)
    review_path = build_review(out_dir=out_dir)
    notes_path = build_notes(content_dir=src_dir, out_dir=out_dir)

    anki_exported = False
    if not skip_anki:
        anki_exported = export_anki(out_dir)

    if sync_docs:
        docs_dir = ROOT / "docs"
        docs_dir.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(notes_path, docs_dir / "index.html")
        shutil.copyfile(review_path, docs_dir / "review.html")
        print(f"[sync_docs] updated {docs_dir / 'index.html'} and {docs_dir / 'review.html'}")

    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
    print(f"\n[done] {cards_payload['book_count']} books, {len(cards_payload['cards'])} cards in {elapsed_ms} ms")
    return {
        "books": cards_payload["book_count"],
        "cards": len(cards_payload["cards"]),
        "anki_exported": anki_exported,
        "elapsed_ms": elapsed_ms,
        "out_dir": str(out_dir),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build reading journal, SM-2 review app, and Anki deck.")
    parser.add_argument("--content-dir", type=pathlib.Path, default=None, help="Directory containing Markdown notes")
    parser.add_argument("--out-dir", type=pathlib.Path, default=TOOLS / "out", help="Output directory")
    parser.add_argument("--sync-docs", action="store_true", help="Copy generated HTML into docs/ for GitHub Pages")
    parser.add_argument("--skip-anki", action="store_true", help="Skip md2anki .apkg generation")
    args = parser.parse_args(argv)

    run_pipeline(
        content_dir=args.content_dir,
        out_dir=args.out_dir,
        sync_docs=args.sync_docs,
        skip_anki=args.skip_anki,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
