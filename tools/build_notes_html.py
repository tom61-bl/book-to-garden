#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render Markdown reading notes into a self-contained Soft Editorial HTML reader.
Features: concept retrieval accordions, per-section mini-quizzes, end-of-book quiz,
mobile book switcher, reading progress bar, and Open Graph metadata.
"""
from __future__ import annotations

import html
import json
import pathlib
import random
import re
from typing import Callable

try:
    from notes_to_cards import parse_frontmatter, resolve_content_dir
except ImportError:  # pragma: no cover - package import fallback
    from tools.notes_to_cards import parse_frontmatter, resolve_content_dir

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "out"


def inline(s: str) -> str:
    s = html.escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    return s


def render_md(md: str, section_quiz: Callable[[str, list[str]], str]) -> str:
    """Render note markdown to HTML, injecting section_quiz at the end of sections."""
    md = md.replace("\r\n", "\n")
    out: list[str] = []
    in_ul = False
    cur_concept_open = False
    cur_section: str | None = None
    cur_section_concepts: list[str] = []

    def close_ul() -> None:
        nonlocal in_ul
        if in_ul:
            out.append("</ul>")
            in_ul = False

    def close_concept() -> None:
        nonlocal cur_concept_open
        if cur_concept_open:
            out.append("</div></div>")
            cur_concept_open = False

    def flush_section_quiz() -> None:
        nonlocal cur_section_concepts
        if cur_section and len(cur_section_concepts) >= 2:
            snippet = section_quiz(cur_section, cur_section_concepts)
            if snippet:
                out.append(snippet)
        cur_section_concepts = []

    lines = md.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i].rstrip()
        m = re.match(r"^>\s*\[!(summary|quote|tip|note)\]\s*(.*)$", line)
        if m:
            close_ul()
            close_concept()
            kind = m.group(1)
            buf = [m.group(2)]
            while i + 1 < len(lines) and re.match(r"^>\s?", lines[i + 1]):
                i += 1
                buf.append(re.sub(r"^>\s?", "", lines[i]).strip())
            text = inline(" ".join(x for x in buf if x))
            label = {"summary": "精华", "quote": "金句", "tip": "提示", "note": "笔记"}[kind]
            cls = "callout " + ("callout-quote" if kind == "quote" else "callout-summary")
            qmark = '<div class="qmark">&#8220;</div>' if kind == "quote" else ""
            out.append(f'<div class="{cls}"><span class="callout-label">{label}</span>{qmark}<p>{text}</p></div>')
            i += 1
            continue
        if line.startswith("### "):
            close_ul()
            close_concept()
            title = inline(line[4:])
            raw_title = re.sub(r"[*_`]", "", line[4:]).strip()
            cur_section_concepts.append(raw_title)
            out.append(
                f'<div class="concept" onclick="this.classList.toggle(\'open\')">'
                f'<div class="concept-head"><span class="concept-tag">CONCEPT</span>'
                f'<h3>{title}</h3>'
                f'<span class="concept-reveal">回忆 / 显示答案</span></div>'
                f'<div class="concept-body">'
            )
            cur_concept_open = True
            i += 1
            continue
        if line.startswith("## "):
            close_ul()
            close_concept()
            flush_section_quiz()
            cur_section = re.sub(r"[*_`]", "", line[3:]).strip()
            out.append(f"<h2>{inline(line[3:])}</h2>")
            i += 1
            continue
        if line.startswith("# "):
            close_ul()
            close_concept()
            flush_section_quiz()
            cur_section = None
            out.append(f"<h1>{inline(line[2:])}</h1>")
            i += 1
            continue
        if re.match(r"^[-*] ", line):
            if not in_ul:
                out.append("<ul>")
                in_ul = True
            out.append(f"<li>{inline(re.sub(r'^[-*] ', '', line))}</li>")
            i += 1
            continue
        if line == "":
            close_ul()
            i += 1
            continue
        close_ul()
        out.append(f"<p>{inline(line)}</p>")
        i += 1

    close_ul()
    close_concept()
    flush_section_quiz()
    return "\n".join(out)


def _sample_distractors(all_fronts: list[str], exclude_q: str, rng: random.Random, k: int = 3) -> list[str]:
    candidates = [f for f in all_fronts if f != exclude_q]
    if not candidates:
        return []
    return rng.sample(candidates, min(k, len(candidates)))


def build_section_quiz_factory(
    book_quiz: list[dict[str, str]],
    all_fronts: list[str],
    rng: random.Random,
) -> Callable[[str, list[str]], str]:
    """Return a section_quiz callable that yields one mini-quiz per ## section."""
    pool = list(book_quiz)
    rng.shuffle(pool)
    idx = [0]

    def make(section_title: str, concepts: list[str]) -> str:
        if idx[0] >= len(pool):
            return ""
        item = pool[idx[0]]
        idx[0] += 1
        wrong = _sample_distractors(all_fronts, item["q"], rng, k=3)
        opts = [item["a"]] + wrong
        rng.shuffle(opts)
        opts_json = html.escape(json.dumps(opts, ensure_ascii=False), quote=True)
        return (
            f'<div class="mini-quiz">'
            f'<div class="mini-quiz-label">本节小测 · {html.escape(section_title)}</div>'
            f'<div class="mini-quiz-q">{html.escape(item["q"])}</div>'
            f'<div class="mini-quiz-opts" data-answer="{html.escape(item["a"], quote=True)}" data-opts="{opts_json}">'
            + "".join(f'<button class="mini-opt">{html.escape(o)}</button>' for o in opts)
            + '</div><div class="mini-quiz-fb" style="display:none"></div>'
            f'</div>'
        )

    return make


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Reading Journal · Book-to-Garden</title>
<meta name="description" content="Soft editorial reading journal with active-recall concept accordions, section mini-quizzes, and SM-2 spaced repetition.">
<meta property="og:title" content="Reading Journal · Book-to-Garden">
<meta property="og:description" content="Turn Markdown reading notes into an editorial reading journal, digital garden, and SM-2 flashcards.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tom61-bl.github.io/book-to-garden/">
<meta property="og:image" content="https://tom61-bl.github.io/book-to-garden/assets/preview-garden.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Work+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  :root{--paper:#F2EEDF;--paper-2:#ECE6D2;--ink:#2A241B;--ink-soft:#5C5345;--pink:#E1A4C2;--lemon:#D6DD63;--blush:#E8C9B6;--sage:#B7C7A8;--accent:#E8652A;
    --serif:"Cormorant Garamond","Noto Serif SC",Georgia,serif;--sans:"Work Sans","PingFang SC","Microsoft YaHei",sans-serif;}
  *{box-sizing:border-box;margin:0;padding:0}
  html,body{max-width:100%;overflow-x:hidden}
  body{font-family:var(--sans);background:var(--paper);color:var(--ink);font-weight:300;-webkit-font-smoothing:antialiased}
  .read-progress{position:fixed;top:0;left:0;height:3px;width:0;background:var(--accent);z-index:200;transition:width .1s}
  .mobile-bar{display:none;position:sticky;top:0;z-index:100;background:rgba(242,238,223,.95);backdrop-filter:blur(10px);border-bottom:1px solid rgba(42,36,27,.14);padding:12px 16px;gap:10px;align-items:center;justify-content:space-between}
  .mobile-bar .m-brand{font-family:var(--serif);font-size:20px;font-weight:600;white-space:nowrap}
  .mobile-bar select{flex:1;max-width:56%;padding:7px 10px;border:1px solid rgba(42,36,27,.2);border-radius:8px;background:#fff;color:var(--ink);font-family:var(--sans);font-size:13px}
  .mobile-bar a{font-size:12px;padding:7px 10px;background:var(--lemon);color:var(--ink);text-decoration:none;border-radius:8px;font-weight:500;white-space:nowrap}
  .app{display:flex;min-height:100vh}
  .sidebar{width:270px;flex-shrink:0;border-right:1px solid rgba(42,36,27,.15);padding:44px 28px;position:sticky;top:0;height:100vh;display:flex;flex-direction:column}
  .brand{font-family:var(--serif);font-size:28px;font-weight:500;line-height:1}
  .brand small{display:block;font-size:10px;letter-spacing:3px;text-transform:uppercase;color:var(--ink-soft);margin-top:10px}
  .swatches{display:flex;gap:8px;margin-top:18px}
  .swatches i{width:16px;height:16px;border-radius:50%;display:block}
  .rule{height:1px;background:rgba(42,36,27,.18);margin:24px 0}
  .nav{display:flex;flex-direction:column;gap:2px;overflow:auto;flex:1}
  .nav a{padding:9px 0;color:var(--ink-soft);text-decoration:none;font-size:16px;cursor:pointer;border-bottom:1px solid transparent;transition:.2s;font-family:var(--serif)}
  .nav a:hover{color:var(--ink)}
  .nav a.active{color:var(--ink);border-bottom-color:var(--pink);font-weight:600}
  .side-actions{display:flex;flex-direction:column;gap:8px;margin-top:20px}
  .review-btn{padding:12px 0;text-align:center;background:var(--lemon);color:var(--ink);text-decoration:none;font-size:11px;letter-spacing:2px;text-transform:uppercase;font-weight:600;border-radius:8px;transition:.2s}
  .review-btn:hover{background:var(--ink);color:var(--paper)}
  .garden-btn{padding:10px 0;text-align:center;border:1px solid rgba(42,36,27,.22);color:var(--ink);text-decoration:none;font-size:11px;letter-spacing:1.5px;text-transform:uppercase;font-weight:500;border-radius:8px;transition:.2s}
  .garden-btn:hover{border-color:var(--ink);background:rgba(42,36,27,.05)}
  .content{flex:1;padding:64px 6vw;max-width:880px}
  .book-head{margin-bottom:48px}
  .book-head .author{font-size:11px;letter-spacing:2px;text-transform:uppercase;color:var(--ink-soft);margin-bottom:14px}
  .book-head h1{font-family:var(--serif);font-size:50px;line-height:1.08;font-weight:500;letter-spacing:-.01em}
  .book-head .meta-line{height:3px;width:76px;background:var(--pink);margin-top:24px}
  .content h2{font-family:var(--serif);font-size:30px;font-weight:600;margin:52px 0 20px}
  .content p{font-size:16px;line-height:1.95;color:var(--ink);margin:18px 0}
  .content p:first-of-type::first-letter{font-family:var(--serif);font-size:66px;float:left;line-height:.85;padding:6px 12px 0 0;font-weight:500}
  .content ul{margin:18px 0;list-style:none}
  .content li{font-size:15px;line-height:1.9;color:var(--ink);padding:10px 0 10px 24px;position:relative;border-bottom:1px dashed rgba(42,36,27,.2)}
  .content li:before{content:"\2014";position:absolute;left:0;color:var(--pink)}
  .concept{background:rgba(255,255,255,.6);border-radius:16px;padding:0;margin:22px 0;cursor:pointer;transition:.2s;border:1px solid rgba(42,36,27,.08)}
  .concept:hover{border-color:rgba(42,36,27,.2)}
  .concept-head{padding:18px 24px;display:flex;align-items:baseline;gap:12px;flex-wrap:wrap}
  .concept-tag{font-size:10px;letter-spacing:3px;text-transform:uppercase;color:var(--ink-soft)}
  .concept h3{font-family:var(--serif);font-size:20px;font-weight:600;flex:1}
  .concept-reveal{font-size:11px;letter-spacing:1px;color:var(--accent);text-transform:uppercase;font-weight:500}
  .concept-body{display:none;padding:0 24px 20px}
  .concept.open .concept-body{display:block}
  .concept.open .concept-reveal{color:#4A9E5C}
  .concept-body p{margin:6px 0;font-size:15.5px;line-height:1.85}
  .callout{margin:44px 0;padding:36px 28px;text-align:center}
  .callout-label{font-size:10px;letter-spacing:3px;text-transform:uppercase;color:var(--ink-soft)}
  .callout-summary p{font-family:var(--serif);font-size:22px;line-height:1.6;margin:16px 0 0;font-style:italic}
  .callout-quote{border-top:1px solid rgba(42,36,27,.2);border-bottom:1px solid rgba(42,36,27,.2)}
  .callout-quote .qmark{font-family:var(--serif);font-size:76px;line-height:.4;color:var(--blush);margin-bottom:16px}
  .callout-quote p{font-family:var(--serif);font-size:30px;line-height:1.35;font-weight:500;font-style:italic;margin:0}
  strong{font-weight:600}
  .quiz{margin:60px 0 0;padding:32px;background:var(--paper-2);border-radius:20px}
  .quiz-title{font-family:var(--serif);font-size:24px;font-weight:600;margin-bottom:6px}
  .quiz-sub{font-size:12px;color:var(--ink-soft);letter-spacing:1px;margin-bottom:24px}
  .quiz-q{margin-bottom:22px}
  .quiz-q .qq{font-family:var(--serif);font-size:18px;margin-bottom:12px}
  .quiz-opts{display:flex;flex-direction:column;gap:8px}
  .quiz-opt{padding:11px 16px;border:1px solid rgba(42,36,27,.2);border-radius:10px;cursor:pointer;font-size:14px;transition:.15s;background:transparent;text-align:left;color:var(--ink);font-family:var(--sans)}
  .quiz-opt:hover{border-color:var(--ink)}
  .quiz-opt.right{background:var(--sage);border-color:var(--sage)}
  .quiz-opt.wrong{background:var(--pink);border-color:var(--pink)}
  .quiz-opt:disabled{cursor:default;opacity:.85}
  .quiz-score{margin-top:18px;font-family:var(--serif);font-size:18px;color:var(--ink-soft)}
  .mini-quiz{margin:28px 0 8px;padding:20px 24px;background:rgba(255,255,255,.65);border-left:3px solid var(--lemon);border-radius:0 12px 12px 0}
  .mini-quiz-label{font-size:10px;letter-spacing:2px;text-transform:uppercase;color:var(--ink-soft);margin-bottom:8px}
  .mini-quiz-q{font-family:var(--serif);font-size:17px;margin-bottom:12px;line-height:1.5}
  .mini-quiz-opts{display:flex;flex-direction:column;gap:6px}
  .mini-opt{padding:9px 14px;border:1px solid rgba(42,36,27,.18);border-radius:8px;cursor:pointer;font-size:13.5px;text-align:left;background:transparent;color:var(--ink);font-family:var(--sans);transition:.15s}
  .mini-opt:hover{border-color:var(--ink)}
  .mini-opt.right{background:var(--sage);border-color:var(--sage);color:var(--ink)}
  .mini-opt.wrong{background:var(--pink);border-color:var(--pink)}
  .mini-opt:disabled{cursor:default;opacity:.9}
  .mini-quiz-fb{margin-top:10px;font-size:13px;color:var(--ink-soft);font-style:italic}
  @media(max-width:760px){
    .mobile-bar{display:flex}
    .sidebar{display:none}
    .content{padding:32px 18px 64px;max-width:100%}
    .book-head h1{font-size:34px}
    .callout{padding:24px 16px}
    .callout-quote p{font-size:22px}
    .quiz{padding:22px 18px}
  }
</style>
</head>
<body>
<div class="read-progress" id="readProgress"></div>
<div class="mobile-bar">
  <span class="m-brand">Journal</span>
  <select id="mobileNav" aria-label="切换书籍"></select>
  <a href="garden.html">知识花园</a>
</div>
<div class="app">
  <aside class="sidebar">
    <div class="brand">Reading Journal<small>笔记 · 读书笔记</small></div>
    <div class="swatches"><i style="background:var(--pink)"></i><i style="background:var(--lemon)"></i><i style="background:var(--blush)"></i></div>
    <div class="rule"></div>
    <nav class="nav" id="nav"></nav>
    <div class="side-actions">
      <a class="review-btn" href="review.html">SM-2 Review Cards</a>
      <a class="garden-btn" href="garden.html">Knowledge Garden</a>
    </div>
  </aside>
  <main class="content" id="main"></main>
</div>
<script>
const BOOKS = __BOOKS__;
const nav = document.getElementById("nav"), mobileNav = document.getElementById("mobileNav"), main = document.getElementById("main");
function show(id){
  const b = BOOKS.find(x=>x.id===id) || BOOKS[0];
  if(!b) return;
  document.querySelectorAll(".nav a").forEach(a=>a.classList.toggle("active", a.dataset.id===b.id));
  if(mobileNav) mobileNav.value = b.id;
  main.innerHTML = `<div class="book-head"><div class="author">${b.author}</div><h1>${b.title}</h1><div class="meta-line"></div></div>` + b.html + quizHtml(b);
  window.scrollTo(0,0);
  bindQuiz(b);
  bindMiniQuiz();
}
function bindMiniQuiz(){
  document.querySelectorAll(".mini-quiz").forEach(mq=>{
    const ans = mq.querySelector(".mini-quiz-opts").dataset.answer;
    const fb = mq.querySelector(".mini-quiz-fb");
    mq.querySelectorAll(".mini-opt").forEach(btn=>{
      btn.onclick=()=>{
        mq.querySelectorAll(".mini-opt").forEach(x=>{x.disabled=true; if(x.textContent===ans) x.classList.add("right");});
        if(btn.textContent!==ans) btn.classList.add("wrong");
        fb.style.display="block";
        fb.textContent = btn.textContent===ans ? "✓ 答对了" : "✗ 正确答案：" + ans;
      };
    });
  });
}
function quizHtml(b){
  if(!b.quiz || !b.quiz.length) return "";
  return `<div class="quiz"><div class="quiz-title">小测一下</div><div class="quiz-sub">先别翻回去，凭印象选 —— 这才是真正的记忆</div>` +
    b.quiz.map((q,i)=>`<div class="quiz-q" data-i="${i}"><div class="qq">${i+1}. ${q.q}</div><div class="quiz-opts">` +
      q.opts.map(o=>`<button class="quiz-opt" data-a="${o===q.a}">${o}</button>`).join("") +
      `</div></div>`).join("") +
    `<div class="quiz-score" id="qs-${b.id}"></div></div>`;
}
function bindQuiz(b){
  document.querySelectorAll(".quiz-q").forEach(q=>{
    q.querySelectorAll(".quiz-opt").forEach(btn=>{
      btn.onclick=()=>{
        q.querySelectorAll(".quiz-opt").forEach(x=>{x.disabled=true; if(x.dataset.a==="true") x.classList.add("right");});
        if(btn.dataset.a!=="true") btn.classList.add("wrong");
        const done=document.querySelectorAll(".quiz-q .quiz-opt.right:not(.wrong)").length;
        const all=document.querySelectorAll(".quiz-q").length;
        const el=document.getElementById("qs-"+b.id);
        if(done===all) el.textContent = all===3 ? "全对，这本书你吃透了 \u2726" : `答对 ${done} / ${all}`;
      };
    });
  });
}
window.addEventListener("scroll", ()=>{
  const h = document.documentElement.scrollHeight - window.innerHeight;
  const pct = h > 0 ? Math.min(100, (window.scrollY / h) * 100) : 0;
  document.getElementById("readProgress").style.width = pct + "%";
});
BOOKS.forEach(b=>{
  const a=document.createElement("a"); a.dataset.id=b.id; a.textContent=b.title; a.onclick=()=>show(b.id);
  nav.appendChild(a);
  const opt=document.createElement("option"); opt.value=b.id; opt.textContent=b.title;
  mobileNav.appendChild(opt);
});
mobileNav.addEventListener("change", ()=>show(mobileNav.value));
if(BOOKS.length) show(BOOKS[0].id);
</script>
</body>
</html>
"""


def build_notes(
    content_dir: pathlib.Path | None = None,
    out_dir: pathlib.Path = OUT,
    seed: int = 42,
) -> pathlib.Path:
    """Build self-contained notes.html from Markdown notes and cards.json."""
    src_dir = content_dir or resolve_content_dir()
    out_dir.mkdir(parents=True, exist_ok=True)

    books: list[dict] = []
    for f in sorted(src_dir.glob("*.md")):
        if f.name.lower() == "index.md":
            continue
        text = f.read_text(encoding="utf-8")
        meta, _ = parse_frontmatter(text)
        books.append({
            "id": f.stem,
            "title": str(meta.get("title") or f.stem),
            "author": str(meta.get("author") or ""),
        })

    cards_path = out_dir / "cards.json"
    cards_data = json.loads(cards_path.read_text(encoding="utf-8")) if cards_path.exists() else {"cards": []}
    all_cards = cards_data.get("cards", [])
    all_fronts = list({c["front"] for c in all_cards})

    by_book: dict[str, list[dict]] = {}
    for c in all_cards:
        if c.get("type") == "qa":
            by_book.setdefault(c["source"], []).append(c)

    rng = random.Random(seed)
    for b in books:
        pool_cards = by_book.get(b["title"], [])
        quiz_items = [
            {"q": c["front"], "a": c["back"].split("。")[0][:60]}
            for c in pool_cards
        ]
        rng.shuffle(quiz_items)
        b["quiz_pool"] = quiz_items[:8]

        final_quiz = []
        for item in quiz_items[:3]:
            wrong = _sample_distractors(all_fronts, item["q"], rng, k=3)
            opts = [item["a"]] + wrong
            rng.shuffle(opts)
            final_quiz.append({"q": item["q"], "a": item["a"], "opts": opts})
        b["quiz"] = final_quiz

    for idx_b, b in enumerate(books):
        factory = build_section_quiz_factory(b["quiz_pool"], all_fronts, random.Random(seed + idx_b + 1))
        md_text = (src_dir / f"{b['id']}.md").read_text(encoding="utf-8")
        _, body = parse_frontmatter(md_text)
        b["html"] = render_md(body, factory)

    payload = json.dumps(books, ensure_ascii=False).replace("</", "<\\/")
    rendered = TEMPLATE.replace("__BOOKS__", payload)
    target = out_dir / "notes.html"
    target.write_text(rendered, encoding="utf-8")
    print(f"[build_notes_html] {len(books)} books -> {target} ({len(rendered)} bytes)")
    return target


def main() -> None:
    build_notes()


if __name__ == "__main__":
    main()
