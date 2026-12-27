#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Read out/cards.json -> generate self-contained out/review.html with SM-2 spaced repetition."""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "out"

TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Book-to-Garden · SM-2 Spaced Repetition Review</title>
<meta name="description" content="Interactive SM-2 spaced repetition flashcards generated directly from Markdown reading notes. Zero backend, localStorage progress, keyboard shortcuts.">
<meta property="og:title" content="Book-to-Garden · SM-2 Spaced Repetition Review">
<meta property="og:description" content="Flip-card spaced repetition powered by SM-2 with live interval previews and local progress persistence.">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tom61-bl.github.io/book-to-garden/review.html">
<meta property="og:image" content="https://tom61-bl.github.io/book-to-garden/assets/preview-garden.png">
<meta name="twitter:card" content="summary_large_image">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@500;600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg:#0f1219; --bg-glow:#1c2436; --card:#181c27; --card-border:#2a3042;
    --ink:#f0f2f7; --sub:#9aa3b5; --muted:#636b7d;
    --accent:#e8652a; --accent-soft:rgba(232,101,42,.16);
    --again:#e55b69; --hard:#e0a342; --good:#34c48a; --easy:#5b9cf5;
    --serif:"Cormorant Garamond","Noto Serif SC",Georgia,serif;
    --sans:"Inter",-apple-system,"Segoe UI","PingFang SC","Microsoft YaHei",sans-serif;
  }
  * { box-sizing:border-box; margin:0; padding:0; }
  html, body { max-width:100%; overflow-x:hidden; }
  body {
    font-family:var(--sans);
    background:radial-gradient(1100px 560px at 50% -10%, var(--bg-glow), var(--bg));
    color:var(--ink); min-height:100vh; display:flex; flex-direction:column; align-items:center;
    padding:0 16px 40px; -webkit-font-smoothing:antialiased;
  }
  .topbar {
    width:100%; max-width:740px; display:flex; justify-content:space-between; align-items:center;
    gap:12px; padding:18px 0; border-bottom:1px solid rgba(255,255,255,.08); margin-bottom:20px; flex-wrap:wrap;
  }
  .brand { font-family:var(--serif); font-size:22px; font-weight:600; color:var(--ink); text-decoration:none; }
  .brand span { color:var(--accent); }
  .nav-pills { display:flex; gap:6px; flex-wrap:wrap; }
  .nav-pills a {
    font-size:12.5px; color:var(--sub); text-decoration:none; padding:6px 12px;
    border-radius:8px; border:1px solid transparent; transition:.15s;
  }
  .nav-pills a:hover { color:var(--ink); background:rgba(255,255,255,.06); }
  .nav-pills a.active { color:var(--ink); background:var(--accent-soft); border-color:rgba(232,101,42,.35); }

  .toolbar {
    width:100%; max-width:740px; display:flex; justify-content:space-between; align-items:center;
    gap:12px; margin-bottom:14px; flex-wrap:wrap;
  }
  .filter-select {
    background:var(--card); color:var(--ink); border:1px solid var(--card-border);
    border-radius:10px; padding:8px 12px; font-size:13px; font-family:var(--sans); outline:none;
    max-width:100%;
  }
  .filter-select:focus { border-color:var(--accent); }
  .stats { display:flex; gap:14px; font-size:12.5px; color:var(--sub); flex-wrap:wrap; }
  .stats strong { color:var(--ink); font-weight:600; }

  .progress-wrap { width:100%; max-width:740px; height:5px; background:rgba(255,255,255,.08); border-radius:99px; overflow:hidden; margin-bottom:20px; }
  .progress-fill { height:100%; width:0%; background:linear-gradient(90deg,var(--accent),var(--good)); transition:width .35s ease; }

  .deck { width:100%; max-width:740px; min-height:350px; perspective:1400px; cursor:pointer; }
  .flipper { position:relative; width:100%; min-height:350px; transition:transform .5s cubic-bezier(.2,.7,.3,1); transform-style:preserve-3d; }
  .deck.flipped .flipper { transform:rotateY(180deg); }
  .face {
    position:absolute; inset:0; backface-visibility:hidden; border-radius:20px; padding:34px 32px;
    background:var(--card); border:1px solid var(--card-border); box-shadow:0 20px 60px rgba(0,0,0,.45);
    display:flex; flex-direction:column; justify-content:center; overflow-y:auto;
  }
  .face.back { transform:rotateY(180deg); }
  .tag-row { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; gap:8px; }
  .tag {
    display:inline-block; font-size:11px; color:var(--accent); background:var(--accent-soft);
    padding:4px 10px; border-radius:99px; letter-spacing:.8px; text-transform:uppercase; font-weight:600;
  }
  .ease-pill { font-size:11px; color:var(--muted); }
  .q { font-family:var(--serif); font-size:28px; line-height:1.45; font-weight:600; word-break:break-word; }
  .a { font-size:17px; line-height:1.8; color:var(--ink); word-break:break-word; }
  .src { margin-top:20px; font-size:12.5px; color:var(--sub); }
  .hint { margin-top:24px; font-size:12px; color:var(--muted); text-align:center; }

  .actions {
    width:100%; max-width:740px; display:grid; grid-template-columns:repeat(4,1fr);
    gap:10px; margin-top:20px; transition:opacity .2s ease;
  }
  .actions.hidden { opacity:.25; pointer-events:none; }
  button.grade-btn {
    border:none; border-radius:12px; padding:13px 8px; font-size:14px; font-weight:600; color:#fff;
    cursor:pointer; transition:transform .12s, filter .15s; font-family:var(--sans);
    display:flex; flex-direction:column; align-items:center; gap:3px;
  }
  button.grade-btn:hover { filter:brightness(1.12); transform:translateY(-1px); }
  button.grade-btn small { font-size:11px; font-weight:400; opacity:.88; }
  .again { background:var(--again); } .hard { background:var(--hard); }
  .good { background:var(--good); } .easy { background:var(--easy); }

  .done {
    text-align:center; padding:56px 24px; background:var(--card); border:1px solid var(--card-border);
    border-radius:20px; width:100%;
  }
  .done .big { font-size:48px; margin-bottom:12px; }
  .done-actions { margin-top:22px; display:flex; gap:10px; justify-content:center; flex-wrap:wrap; }
  .btn-reset {
    background:var(--accent); color:#fff; border:none; padding:10px 20px; border-radius:10px;
    font-size:13px; font-weight:600; cursor:pointer; font-family:var(--sans);
  }
  .btn-link {
    background:transparent; color:var(--ink); border:1px solid var(--card-border); padding:10px 20px;
    border-radius:10px; font-size:13px; text-decoration:none;
  }
  .footer-hint { margin-top:18px; font-size:12px; color:var(--muted); text-align:center; }
  kbd { background:#262c3d; border:1px solid #394057; border-radius:4px; padding:1px 6px; font-size:11px; color:var(--ink); }

  @media (max-width: 600px) {
    .face { padding:24px 20px; }
    .q { font-size:23px; }
    .a { font-size:15.5px; }
    .actions { grid-template-columns:repeat(2,1fr); }
    .deck, .flipper { min-height:310px; }
  }
</style>
</head>
<body>
  <header class="topbar">
    <a class="brand" href="garden.html">Book<span>-to-</span>Garden</a>
    <nav class="nav-pills">
      <a href="garden.html">知识花园</a>
      <a href="index.html">阅读杂志</a>
      <a href="review.html" class="active">SM-2 复习</a>
      <a href="demo.html">单书 Demo</a>
    </nav>
  </header>

  <div class="toolbar">
    <select id="bookFilter" class="filter-select" aria-label="按书籍筛选">
      <option value="__all__">全部书籍</option>
    </select>
    <div class="stats" id="stats"></div>
  </div>

  <div class="progress-wrap"><div class="progress-fill" id="progressFill"></div></div>

  <div class="deck" id="deck" role="button" tabindex="0" aria-label="翻转卡片">
    <div class="flipper" id="flipper">
      <div class="face front">
        <div class="tag-row"><span class="tag" id="tag">概念</span><span class="ease-pill" id="easePill"></span></div>
        <div class="q" id="question"></div>
        <div class="hint">点击卡片或按 <kbd>Space</kbd> 翻面查看答案</div>
      </div>
      <div class="face back">
        <div class="tag-row"><span class="tag">答案</span><span class="ease-pill" id="backMeta"></span></div>
        <div class="a" id="answer"></div>
        <div class="src" id="source"></div>
      </div>
    </div>
  </div>

  <div class="actions hidden" id="actions">
    <button class="grade-btn again" data-g="0"><span>再来一次</span><small id="ivl-0">&lt;10m · 1</small></button>
    <button class="grade-btn hard" data-g="3"><span>困难</span><small id="ivl-3">1d · 2</small></button>
    <button class="grade-btn good" data-g="4"><span>良好</span><small id="ivl-4">1d · 3</small></button>
    <button class="grade-btn easy" data-g="5"><span>简单</span><small id="ivl-5">3d · 4</small></button>
  </div>
  <div class="footer-hint">快捷键：<kbd>Space</kbd> 翻面 · <kbd>1</kbd>-<kbd>4</kbd> 评分 · <kbd>R</kbd> 重置进度</div>

<script>
const CARDS = __CARDS_JSON__;
const KEY = "review_srs_state_v1";
let state = JSON.parse(localStorage.getItem(KEY) || "{}");
let queue = [], idx = 0, sessionTotal = 0, selectedBook = "__all__", isFlipped = false;

function today(){ return Math.floor(Date.now() / 86400000); }
function getSRS(c){ return Object.assign({due: today(), ivl: 0, reps: 0, ease: 2.5}, state[c.id] || {}); }

function nextSM2(s, g){
  let ivl = s.ivl, reps = s.reps, ease = s.ease;
  if (g === 0){ ivl = 0; reps = 0; ease = Math.max(1.3, +(ease - 0.2).toFixed(2)); }
  else {
    reps += 1;
    if (g === 3){ ease = Math.max(1.3, +(ease - 0.15).toFixed(2)); ivl = ivl <= 0 ? 1 : Math.max(1, Math.round(ivl * 1.2)); }
    else if (g === 4){ ivl = ivl <= 0 ? 1 : (ivl === 1 ? 3 : Math.round(ivl * ease)); }
    else if (g === 5){ ivl = ivl <= 0 ? 3 : Math.round(ivl * ease * 1.3); ease = +(ease + 0.15).toFixed(2); }
  }
  return {due: today() + ivl, ivl, reps, ease};
}

function fmtIvl(d){ return d <= 0 ? "今天重学" : (d === 1 ? "1 天后" : d + " 天后"); }

function initBookFilter(){
  const sel = document.getElementById("bookFilter");
  const books = [...new Set(CARDS.cards.map(c => c.source))];
  books.forEach(b => {
    const opt = document.createElement("option");
    opt.value = b; opt.textContent = "《" + b + "》";
    sel.appendChild(opt);
  });
  sel.addEventListener("change", () => { selectedBook = sel.value; buildQueue(); });
}

function buildQueue(){
  const t = today();
  const pool = selectedBook === "__all__" ? CARDS.cards : CARDS.cards.filter(c => c.source === selectedBook);
  queue = pool.filter(c => getSRS(c).due <= t).sort((a,b) => getSRS(a).due - getSRS(b).due);
  idx = 0;
  sessionTotal = queue.length;
  render();
}

function updateStats(){
  const pool = selectedBook === "__all__" ? CARDS.cards : CARDS.cards.filter(c => c.source === selectedBook);
  const mastered = pool.filter(c => getSRS(c).ivl >= 3).length;
  const remaining = Math.max(0, queue.length - idx);
  document.getElementById("stats").innerHTML =
    `<span>待复习 <strong>${remaining}</strong></span><span>已掌握 <strong>${mastered}/${pool.length}</strong></span>`;
  const pct = sessionTotal > 0 ? Math.min(100, Math.round((idx / sessionTotal) * 100)) : 100;
  document.getElementById("progressFill").style.width = pct + "%";
}

function render(){
  updateStats();
  const deck = document.getElementById("deck");
  const actions = document.getElementById("actions");
  isFlipped = false;
  deck.classList.remove("flipped");
  actions.classList.add("hidden");

  if (idx >= queue.length){
    deck.innerHTML = `<div class="done">
      <div class="big">🌱</div>
      <div style="font-family:var(--serif);font-size:28px;font-weight:600">今日复习完成</div>
      <div class="hint" style="margin-top:8px">SM-2 已按记忆曲线排好下次复习日期</div>
      <div class="done-actions">
        <button class="btn-reset" id="resetBtn">重学全部卡片 (R)</button>
        <a class="btn-link" href="garden.html">返回知识花园 →</a>
      </div>
    </div>`;
    const rb = document.getElementById("resetBtn");
    if (rb) rb.onclick = (e) => { e.stopPropagation(); resetAll(); };
    return;
  }

  // Restore card markup if coming back from done screen
  if (!document.getElementById("question")){
    deck.innerHTML = `<div class="flipper" id="flipper">
      <div class="face front">
        <div class="tag-row"><span class="tag" id="tag">概念</span><span class="ease-pill" id="easePill"></span></div>
        <div class="q" id="question"></div>
        <div class="hint">点击卡片或按 <kbd>Space</kbd> 翻面查看答案</div>
      </div>
      <div class="face back">
        <div class="tag-row"><span class="tag">答案</span><span class="ease-pill" id="backMeta"></span></div>
        <div class="a" id="answer"></div>
        <div class="src" id="source"></div>
      </div>
    </div>`;
  }

  const c = queue[idx], s = getSRS(c);
  document.getElementById("tag").textContent = c.type === "quote" ? "金句" : "概念";
  document.getElementById("easePill").textContent = `EF ${s.ease.toFixed(2)} · 第 ${s.reps} 次`;
  document.getElementById("backMeta").textContent = `${idx + 1} / ${queue.length}`;
  document.getElementById("question").textContent = c.front;
  document.getElementById("answer").textContent = c.back;
  document.getElementById("source").textContent = "来源：《" + c.source + "》";

  [0, 3, 4, 5].forEach((g, i) => {
    const next = nextSM2(s, g);
    document.getElementById("ivl-" + g).textContent = `${fmtIvl(next.ivl)} · ${i + 1}`;
  });
}

function flip(){
  if (idx >= queue.length) return;
  isFlipped = !isFlipped;
  document.getElementById("deck").classList.toggle("flipped", isFlipped);
  document.getElementById("actions").classList.toggle("hidden", !isFlipped);
}

function grade(g){
  if (idx >= queue.length || !isFlipped) return;
  const c = queue[idx], s = getSRS(c);
  state[c.id] = nextSM2(s, g);
  localStorage.setItem(KEY, JSON.stringify(state));
  if (g === 0){ queue.push(c); sessionTotal += 1; }
  idx++;
  render();
}

function resetAll(){
  state = {};
  localStorage.removeItem(KEY);
  buildQueue();
}

document.getElementById("deck").addEventListener("click", flip);
document.querySelectorAll("#actions button").forEach(b =>
  b.addEventListener("click", () => grade(parseInt(b.dataset.g, 10))));

document.addEventListener("keydown", e => {
  if (e.target && e.target.tagName === "SELECT") return;
  if (e.code === "Space"){ e.preventDefault(); flip(); }
  else if (e.key === "1") grade(0);
  else if (e.key === "2") grade(3);
  else if (e.key === "3") grade(4);
  else if (e.key === "4") grade(5);
  else if (e.key.toLowerCase() === "r") resetAll();
});

initBookFilter();
buildQueue();
</script>
</body>
</html>
"""


def build_review(out_dir: pathlib.Path = OUT) -> pathlib.Path:
    """Generate review.html from out_dir/cards.json."""
    cards_path = out_dir / "cards.json"
    if not cards_path.exists():
        raise FileNotFoundError(f"Missing {cards_path}; run notes_to_cards.py first.")
    data = json.loads(cards_path.read_text(encoding="utf-8"))
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    html_out = TEMPLATE.replace("__CARDS_JSON__", payload)
    target = out_dir / "review.html"
    target.write_text(html_out, encoding="utf-8")
    print(f"[build_review_html] {len(data['cards'])} cards -> {target} ({len(html_out)} bytes)")
    return target


def main() -> None:
    build_review()


if __name__ == "__main__":
    main()
