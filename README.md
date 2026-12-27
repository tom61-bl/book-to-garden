<div align="center">

# 📖 book-to-garden

**Turn Markdown reading notes into an interactive Digital Garden, Editorial Reading Journal, SM-2 Flashcard Web App, and Anki `.apkg` Deck — in one command.**

*把 Markdown 读书笔记，一键变成交互式知识花园 + 杂志风阅读页 + SM-2 翻牌复习站 + Anki 卡组。*

<p>
  <a href="https://tom61-bl.github.io/book-to-garden/garden.html"><strong>🌱 Live Digital Garden</strong></a>
  &nbsp;·&nbsp;
  <a href="https://tom61-bl.github.io/book-to-garden/review.html"><strong>🃏 SM-2 Flashcards</strong></a>
  &nbsp;·&nbsp;
  <a href="https://tom61-bl.github.io/book-to-garden/"><strong>📖 Reading Journal</strong></a>
  &nbsp;·&nbsp;
  <a href="https://tom61-bl.github.io/book-to-garden/demo.html"><strong>✨ Single-Book Demo</strong></a>
</p>

<p>
  <a href="https://github.com/tom61-bl/book-to-garden/actions/workflows/ci.yml"><img src="https://github.com/tom61-bl/book-to-garden/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="MIT License">
  <img src="https://img.shields.io/badge/python-3.10+-3776AB.svg" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/spaced--repetition-SM--2-4A9E5C.svg" alt="SM-2">
  <img src="https://img.shields.io/badge/zero--backend-static%20HTML-E8652A.svg" alt="Static HTML">
</p>

<img src="docs/assets/preview-garden.png" alt="book-to-garden interactive digital garden preview" width="960">

</div>

---

## Why book-to-garden? / 为什么做这个

Reading notes usually fail at three points: **written and forgotten** (passive Markdown files), **read without recall** (no retrieval practice), and **never reviewed** (no spaced repetition).

`book-to-garden` turns a single folder of plain Markdown notes (`content/*.md`) into four learning artifacts with **zero backend and sub-100ms builds**:

| Artifact / 产物 | Experience / 体验 | Cognitive Principle / 认知科学原理 |
|---|---|---|
| 🌱 **Digital Garden** (`docs/garden.html`) | Book wall, concept table, SVG knowledge graph, cloze blanks, mastery tracking, multi-level quiz game | Active construction + contextual cloze |
| 📖 **Reading Journal** (`docs/index.html`) | Soft editorial typography, collapsible concept accordions, per-section mini-quizzes | Retrieval practice + testing effect |
| 🃏 **SM-2 Review App** (`docs/review.html`) | Dark-mode 3D flip cards, live SM-2 interval previews, book filter, `localStorage` persistence, keyboard shortcuts | Spaced repetition (SM-2) |
| 📦 **Anki Deck** (`tools/out/notes.apkg`) | Deterministic UUIDs (re-build without duplicates), ready to double-click into Anki | Long-term retention |

---

## Architecture / 架构

```mermaid
flowchart LR
  MD["content/*.md\n(Frontmatter + ### Concepts + Q&A + Quotes)"] --> EXT["tools/notes_to_cards.py\nDeterministic UUID Extraction"]
  EXT --> JSON["tools/out/cards.json"]
  EXT --> CMD["tools/out/cards.md"]
  JSON --> NOTES["tools/build_notes_html.py\n-> notes.html (Reading Journal)"]
  JSON --> REV["tools/build_review_html.py\n+ tools/sm2.py\n-> review.html (SM-2 Web App)"]
  CMD --> ANKI["md2anki (optional)\n-> notes.apkg (Anki Deck)"]
  NOTES --> PAGES["docs/ (GitHub Pages)\nindex.html · review.html · garden.html · demo.html"]
  REV --> PAGES
```

---

## Quick Start / 快速开始

No Node.js required for the core Python pipeline.

```bash
# 1. Clone the repo
git clone https://github.com/tom61-bl/book-to-garden.git
cd book-to-garden

# 2. Build Reading Journal + SM-2 Review App (runs in ~50ms)
python build.py --skip-anki

# Optional: also export Anki .apkg (requires md2anki)
pip install -r requirements.txt
python build.py --sync-docs
```

Outputs in `tools/out/` (and synced to `docs/` with `--sync-docs`):
- `tools/out/notes.html` — Soft editorial reading journal
- `tools/out/review.html` — SM-2 spaced repetition flashcard web app
- `tools/out/cards.json` & `tools/out/cards.md` — Structured card data
- `tools/out/notes.apkg` — Standard Anki deck (when `md2anki` is installed)

Run the automated test suite & repository guardrails:

```bash
pip install pytest
pytest -v
```

---

## Markdown Note Format / 笔记格式约定

Drop any `.md` file into `content/`:

```markdown
---
title: Thinking, Fast and Slow
author: Daniel Kahneman
tags:
  - book
  - psychology
---

# Thinking, Fast and Slow

> [!summary] One-line essence

### Anchoring Effect
An initial number biases subsequent judgments even when completely irrelevant.

- 问：卡尼曼把大脑分成哪两个系统？答：系统 1（快/直觉）与系统 2（慢/推理）。

> [!quote]
> Nothing in life is as important as you think it is, while you are thinking about it.
```

| Syntax / 写法 | Generated Output / 自动产出 |
|---|---|
| `### Concept` + paragraph | Q&A flashcard + collapsible concept accordion |
| `- 问：… 答：…` | Explicit Q&A flashcard |
| `> [!quote]` | Quote recall card + editorial pull-quote |
| `> [!summary]` | Editorial summary callout |

Card UUIDs are deterministically hashed from `(book, question)`, so rebuilding never creates duplicate cards in Anki.

---

## Project Structure / 目录结构

```text
book-to-garden/
├─ content/                 # Your Markdown reading notes (7 sample books included)
├─ tools/
│  ├─ sm2.py                # Pure-Python SM-2 spaced repetition engine
│  ├─ notes_to_cards.py     # Markdown -> cards.json + cards.md (deterministic UUIDs)
│  ├─ build_notes_html.py   # -> Soft editorial Reading Journal (notes.html)
│  └─ build_review_html.py  # -> SM-2 Flashcard Web App (review.html)
├─ docs/                    # GitHub Pages deployment (garden.html, demo.html, index.html, review.html)
├─ tests/                   # pytest suite (parser, SM-2, HTML pipeline, repo guardrails)
├─ .github/workflows/ci.yml # Automated CI (pytest + build verification)
├─ build.py                 # Single-command in-process build pipeline
└─ LICENSE                  # MIT
```

---

## License

[MIT](LICENSE) © 2026 tom61-bl
