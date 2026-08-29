#!/usr/bin/env python3
"""YouTube weekly topic scout → static HTML (LittleBoatTan-inspired layout)."""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from datetime import date
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
DATA.mkdir(exist_ok=True)

QUERIES = [
    "ytsearch18:AI cat shorts",
    "ytsearch18:cat mouse AI shorts",
    "ytsearch18:funny animal shorts viral",
    "ytsearch15:貓咪 shorts",
    "ytsearch15:台灣 熱門 短影音",
    "ytsearch12:AI generated shorts 2026",
]

TOPICS = [
    ("貓咪／動物搞笑", r"cat|kitten|dog|puppy|animal|貓咪|貓|狗|萌寵|寵物"),
    ("貓鼠／陷阱 Loop", r"mouse|rat|trap|tom and jerry|貓鼠|老鼠|捕獸"),
    ("AI 生成／深偽", r"\bai\b|sora|kling|midjourney|generated|deepfake|人工智慧|生成"),
    ("失敗／整人", r"fail|prank|crash|regret|整人|失敗"),
    ("美食／ASMR", r"food|asmr|eat|cook|美食|吃播"),
    ("理財／搞錢", r"money|rich|passive|賺錢|搞錢|被動|理財|財富"),
    ("音樂／KPOP", r"kpop|mv|song|音樂|韓團"),
    ("遊戲", r"game|minecraft|fortnite|遊戲|楓之谷"),
]


def fetch() -> list[dict]:
    seen = set()
    rows = []
    for q in QUERIES:
        cmd = [
            sys.executable, "-m", "yt_dlp", "--no-check-certificate",
            "--flat-playlist", "--playlist-end", "18", "-J", q,
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
        if r.returncode != 0:
            continue
        try:
            data = json.loads(r.stdout)
        except json.JSONDecodeError:
            continue
        for e in data.get("entries") or []:
            if not e or not e.get("id") or e["id"] in seen:
                continue
            seen.add(e["id"])
            rows.append({
                "id": e["id"],
                "title": e.get("title") or "",
                "views": e.get("view_count") or 0,
                "duration": e.get("duration"),
                "channel": e.get("channel") or e.get("uploader") or "",
                "q": q,
            })
    return rows


def topic_of(title: str) -> str:
    t = title.lower()
    for name, pat in TOPICS:
        if re.search(pat, t, re.I):
            return name
    return "其他"


def fmt_views(n: int) -> str:
    if n >= 100_000_000:
        return f"{n/1e8:.1f} 億"
    if n >= 10_000:
        return f"{n/1e4:.1f} 萬"
    return f"{n:,}"


def fmt_dur(d) -> str:
    if not d:
        return "—"
    d = int(d)
    if d < 60:
        return f"{d}s"
    return f"{d//60}:{d%60:02d}"


def build_html(rows: list[dict], when: str) -> str:
    for r in rows:
        r["topic"] = topic_of(r["title"])
        r["short"] = isinstance(r.get("duration"), (int, float)) and r["duration"] <= 90
    buckets = defaultdict(list)
    for r in rows:
        buckets[r["topic"]].append(r)
    for k in buckets:
        buckets[k].sort(key=lambda x: x["views"], reverse=True)

    ranked = sorted(buckets.items(), key=lambda kv: sum(x["views"] for x in kv[1]), reverse=True)
    top = sorted(rows, key=lambda x: x["views"], reverse=True)[:12]
    shorts = [r for r in rows if r["short"]]
    shorts.sort(key=lambda x: x["views"], reverse=True)

    def cards(items, n=6):
        html = []
        for r in items[:n]:
            html.append(
                f'<a class="vid" href="https://www.youtube.com/watch?v={escape(r["id"])}" target="_blank" rel="noopener">'
                f'<div class="ttl">{escape(r["title"][:90])}</div>'
                f'<div class="meta">{fmt_views(r["views"])} 次 · {fmt_dur(r["duration"])} · {escape(r["channel"][:28])}</div>'
                f"</a>"
            )
        return "\n".join(html) or "<p class='muted'>本週此類樣本不足</p>"

    topic_blocks = []
    for i, (name, items) in enumerate(ranked, 1):
        topic_blocks.append(
            f'<section class="block"><div class="num">{i:02d}</div><div>'
            f"<h3>{escape(name)}</h3><p class='muted'>{len(items)} 支樣本 · 累計觀看 {fmt_views(sum(x['views'] for x in items))}</p>"
            f'<div class="list">{cards(items)}</div></div></section>'
        )

    return f"""<!DOCTYPE html>
<html lang="zh-TW">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>本週 YouTube 爆款探巡 · {when}</title>
<link href="https://fonts.googleapis.com/css2?family=Noto+Sans+TC:wght@400;500;700;900&display=swap" rel="stylesheet">
<style>
  :root{{
    --bg:#f6f6f6; --ink:#343232; --orange:#e15d3a; --yellow:#ffe300;
    --blue:#4387e6; --paper:#fff; --muted:#6b6b6b;
  }}
  *{{box-sizing:border-box;margin:0;padding:0}}
  body{{font-family:'Noto Sans TC',sans-serif;background:var(--bg);color:var(--ink);line-height:1.65}}
  .hero{{background:#2d2d2d;color:#fff;padding:36px 18px 28px;text-align:center}}
  .hero .tag{{display:inline-block;background:var(--yellow);color:#111;font-weight:700;padding:4px 12px;border-radius:999px;font-size:13px}}
  .hero h1{{font-size:clamp(28px,5vw,44px);font-weight:900;margin:14px 0 8px;letter-spacing:-.02em}}
  .hero p{{opacity:.85;max-width:640px;margin:0 auto}}
  .cta{{display:inline-block;margin-top:16px;background:var(--orange);color:#fff;text-decoration:none;font-weight:700;padding:12px 22px;border-radius:8px}}
  .wrap{{max-width:920px;margin:0 auto;padding:8px 16px 72px}}
  .pains{{background:#fff;border-radius:12px;padding:22px;margin:22px 0}}
  .pains li{{margin:8px 0;list-style:none}}
  .grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:18px 0}}
  @media(max-width:700px){{.grid{{grid-template-columns:1fr}}}}
  .stat{{background:#fff;border-radius:12px;padding:16px;text-align:center}}
  .stat b{{display:block;font-size:28px;color:var(--orange)}}
  .block{{display:flex;gap:14px;background:#fff;border-radius:12px;padding:18px;margin:12px 0}}
  .num{{font-size:28px;font-weight:900;color:var(--orange);min-width:48px}}
  .list .vid{{display:block;padding:10px 0;border-bottom:1px solid #eee;text-decoration:none;color:inherit}}
  .ttl{{font-weight:700}}
  .meta,.muted{{color:var(--muted);font-size:13px}}
  h2{{font-size:26px;font-weight:900;margin:28px 0 10px}}
  .warn{{background:#fff3e8;border-left:4px solid var(--orange);padding:14px 16px;border-radius:8px;margin:16px 0}}
  footer{{text-align:center;color:var(--muted);font-size:12px;margin-top:40px}}
</style>
</head>
<body>
<header class="hero">
  <div class="tag">WEEKLY SCOUT · {when}</div>
  <h1>本週 YouTube<br>爆款探巡器</h1>
  <p>掃描 AI 動物短片、台灣熱門短影音等關鍵字目前排在前面的片子，歸成主題。不是官方排行榜，是探巡快照。</p>
  <a class="cta" href="#topics">看本週主題 ↓</a>
</header>
<div class="wrap">
  <div class="pains">
    <p style="font-weight:800;margin-bottom:8px">你是不是也遇到</p>
    <ul>
      <li>❌ 每週都在拍，卻不知道現在什麼題材在衝？</li>
      <li>❌ 看完 Tiny Miner／老高教學，還是找不到「本週能跟」的鉤子？</li>
      <li>❌ 手動滑首頁太慢，想先看主題再動手？</li>
    </ul>
    <p style="margin-top:10px">這頁把搜尋結果收成主題卡。Mochi／Nibbles 只拿<strong>近錯過、Loop、動物鉤子</strong>，不要 1:1 抄畫面。</p>
  </div>

  <div class="grid">
    <div class="stat"><b>{len(rows)}</b>本週樣本</div>
    <div class="stat"><b>{len(buckets)}</b>個主題桶</div>
    <div class="stat"><b>{len(shorts)}</b>支 ≤90 秒</div>
  </div>

  <h2>觀看最高（全樣本）</h2>
  <div class="pains">{cards(top, 8)}</div>

  <h2>偏短片（≤90 秒）</h2>
  <div class="pains">{cards(shorts, 8)}</div>

  <h2 id="topics">本週主題排行</h2>
  {''.join(topic_blocks)}

  <div class="warn">
    <strong>怎麼用：</strong>主題是給靈感，不是叫你複製第一名的畫面。標示生成式 AI、不要兒童向、角色定裝再動。數字含歷年累積爆款，解讀時看標題新不新。
  </div>
</div>
<footer>探巡器 · louis83023 · 資料來自 YouTube 搜尋快照 · 非官方熱門榜<br>
本機重跑：<code>python scout.py</code></footer>
</body>
</html>
"""


def main():
    raw_path = DATA / "raw.jsonl"
    cache = Path(os.environ.get("USERPROFILE", "")) / "AppData/Local/hermes/cache/yt-scout/raw.jsonl"
    if cache.exists() and not (len(sys.argv) > 1 and sys.argv[1] == "--refresh"):
        rows = [json.loads(l) for l in cache.read_text(encoding="utf-8").splitlines() if l.strip()]
        print("loaded cache", len(rows))
    else:
        print("fetching…")
        rows = fetch()
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
        raw_path.write_text(cache.read_text(encoding="utf-8"), encoding="utf-8")
        print("fetched", len(rows))
    if not rows:
        raise SystemExit("no rows")
    when = date.today().isoformat()
    html = build_html(rows, when)
    (ROOT / "index.html").write_text(html, encoding="utf-8")
    print("wrote", ROOT / "index.html")


if __name__ == "__main__":
    main()
