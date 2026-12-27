#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Automated test suite and repository guardrails for book-to-garden."""
from __future__ import annotations

import json
import pathlib
import re
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import build  # noqa: E402
from build_notes_html import build_notes, render_md  # noqa: E402
from build_review_html import build_review  # noqa: E402
from notes_to_cards import (  # noqa: E402
    DECK_UUID,
    build_cards,
    extract_cards,
    parse_frontmatter,
    stable_uuid,
)
from sm2 import MIN_EASE, CardState, is_due, preview_intervals, review_card  # noqa: E402


# ---------------------------------------------------------------------------
# 1. Frontmatter & card extraction tests
# ---------------------------------------------------------------------------


def test_parse_frontmatter_inline_and_multiline_lists():
    sample = (
        "---\r\n"
        "title: 思考，快与慢\r\n"
        "author: 丹尼尔·卡尼曼\r\n"
        "tags:\r\n"
        "  - book\r\n"
        "  - psychology\r\n"
        "rating: 5\r\n"
        "---\r\n"
        "# Body\r\n"
    )
    meta, body = parse_frontmatter(sample)
    assert meta["title"] == "思考，快与慢"
    assert meta["author"] == "丹尼尔·卡尼曼"
    assert meta["tags"] == ["book", "psychology"]
    assert meta["rating"] == "5"
    assert body.strip() == "# Body"


def test_parse_frontmatter_inline_bracket_list():
    sample = "---\ntitle: Demo\ntags: [book, learning]\n---\nHello"
    meta, body = parse_frontmatter(sample)
    assert meta["tags"] == ["book", "learning"]
    assert body == "Hello"


def test_extract_cards_all_three_patterns():
    body = """
## 关键概念

### 锚定效应
先出现的数字会成为锚。
*（可挖空：先出现的数字）*

> [!quote] 金句
> 我们对自己了解得越少，就越自信。

- 问：大脑分成哪两个系统？答：系统1与系统2。
"""
    cards = extract_cards("思考，快与慢", body)
    types = [c["type"] for c in cards]
    assert types == ["qa", "qa", "quote"]
    assert cards[0]["front"] == "什么是「锚定效应」？"
    assert "可挖空" not in cards[0]["back"]
    assert cards[1]["front"] == "大脑分成哪两个系统？"
    assert cards[1]["back"] == "系统1与系统2。"
    assert "我们对自己了解得越少" in cards[2]["back"]


def test_stable_uuid_is_deterministic_and_valid_format():
    u1 = stable_uuid("Book A", "Question 1")
    u2 = stable_uuid(" Book A ", "Question 1 ")
    u3 = stable_uuid("Book A", "Question 2")
    assert u1 == u2
    assert u1 != u3
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", u1)
    assert re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", DECK_UUID)


# ---------------------------------------------------------------------------
# 2. SM-2 spaced repetition engine tests
# ---------------------------------------------------------------------------


def test_sm2_progression_good_easy_hard_again():
    s0 = CardState(due=100, ivl=0, reps=0, ease=2.5)
    assert is_due(s0, 100)

    # First Good -> 1 day
    s1 = review_card(s0, 4, today_day=100)
    assert (s1.ivl, s1.reps, s1.due) == (1, 1, 101)
    assert not is_due(s1, 100)

    # Second Good -> 3 days
    s2 = review_card(s1, 4, today_day=101)
    assert (s2.ivl, s2.reps, s2.due) == (3, 2, 104)

    # Third Good -> round(3 * 2.5) = 8 days
    s3 = review_card(s2, 4, today_day=104)
    assert s3.ivl == round(3 * 2.5)
    assert s3.reps == 3

    # Easy increases ease & extends interval
    s4 = review_card(s3, 5, today_day=112)
    assert s4.ease == 2.65
    assert s4.ivl > s3.ivl

    # Again resets interval & reps and lowers ease
    s5 = review_card(s4, 0, today_day=130)
    assert (s5.ivl, s5.reps, s5.due) == (0, 0, 130)
    assert s5.ease == 2.45


def test_sm2_ease_floor_and_invalid_grade():
    s = CardState(due=0, ivl=2, reps=2, ease=1.35)
    s_again = review_card(s, 0, today_day=10)
    assert s_again.ease == MIN_EASE

    s_hard = review_card(s, 3, today_day=10)
    assert s_hard.ease == MIN_EASE
    assert s_hard.ivl >= 1

    with pytest.raises(ValueError):
        review_card(s, 2, today_day=10)


def test_sm2_preview_intervals_has_all_grades():
    previews = preview_intervals(CardState())
    assert set(previews.keys()) == {0, 3, 4, 5}
    assert previews[0] == 0
    assert previews[3] == 1
    assert previews[4] == 1
    assert previews[5] == 3


# ---------------------------------------------------------------------------
# 3. HTML generation & end-to-end pipeline tests
# ---------------------------------------------------------------------------


def test_render_md_escapes_html_and_builds_concept_cards():
    md = "## Section\n\n### <script>alert(1)</script>\nSafe **bold** text.\n"
    rendered = render_md(md, lambda title, concepts: "")
    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered
    assert "<strong>bold</strong>" in rendered
    assert 'class="concept"' in rendered


def test_build_pipeline_small_fixture_and_no_unreplaced_tokens(tmp_path: pathlib.Path):
    content_dir = tmp_path / "content"
    content_dir.mkdir()
    (content_dir / "index.md").write_text("---\ntitle: Index\n---\n# Index\n", encoding="utf-8")
    (content_dir / "tiny.md").write_text(
        "---\ntitle: Tiny Book\nauthor: Author\n---\n"
        "# Tiny Book\n\n## Core\n\n### Single Concept\nExplanation here.\n",
        encoding="utf-8",
    )

    out_dir = tmp_path / "out"
    metrics = build.run_pipeline(content_dir=content_dir, out_dir=out_dir, skip_anki=True)
    assert metrics["books"] == 1
    assert metrics["cards"] == 1

    notes_html = (out_dir / "notes.html").read_text(encoding="utf-8")
    review_html = (out_dir / "review.html").read_text(encoding="utf-8")
    cards_json = json.loads((out_dir / "cards.json").read_text(encoding="utf-8"))

    assert "__BOOKS__" not in notes_html
    assert "__CARDS_JSON__" not in review_html
    assert len(cards_json["cards"]) == 1
    assert 'property="og:title"' in notes_html
    assert 'property="og:title"' in review_html


def test_real_content_pipeline_end_to_end(tmp_path: pathlib.Path):
    out_dir = tmp_path / "out"
    metrics = build.run_pipeline(out_dir=out_dir, skip_anki=True)
    assert metrics["books"] >= 7
    assert metrics["cards"] >= 50
    assert (out_dir / "cards.md").exists()
    assert (out_dir / "cards.json").exists()
    assert (out_dir / "notes.html").exists()
    assert (out_dir / "review.html").exists()


# ---------------------------------------------------------------------------
# 4. Repository guardrails (machine-checked rules)
# ---------------------------------------------------------------------------


def test_repo_guardrails_license_no_quartz_bloat_and_docs_metadata():
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "MIT License" in license_text
    assert "WITHOUT WARRANTY OF ANY KIND, EXPRESS OR" in license_text
    assert "IN NO EVENT SHALL THE" in license_text

    # Prevent vendored upstream Quartz bloat from returning
    assert not (ROOT / "quartz" / "quartz" / "util" / "emojimap.json").exists()

    # All published docs pages must include responsive viewport and Open Graph tags
    for page in ("index.html", "review.html", "garden.html", "demo.html"):
        html_text = (ROOT / "docs" / page).read_text(encoding="utf-8")
        assert 'name="viewport"' in html_text, f"{page} missing viewport meta"
        assert 'property="og:title"' in html_text, f"{page} missing og:title"
        assert 'property="og:image"' in html_text, f"{page} missing og:image"
