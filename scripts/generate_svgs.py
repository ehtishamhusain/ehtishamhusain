"""
Generates animated pixel-square GitHub profile SVGs (both dark & light themes)
for Ehtisham Husain (https://github.com/ehtishamhusain) in The Long Compile's
signature Obsidian / Alabaster / Amber Gold / Teal palette.

When run inside GitHub Actions with GITHUB_TOKEN set, fetches live GitHub
stats, languages, and contribution heatmap automatically via GraphQL.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import random
import urllib.request
from pathlib import Path
from PIL import Image, ImageEnhance, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
LOGO_PATH = ASSETS / "portrait-source.png"

USERNAME = os.getenv("GITHUB_USERNAME", "ehtishamhusain")
TOKEN = os.getenv("GITHUB_TOKEN", "")

THEMES = {
    "dark": {
        "bg": "#090B10",
        "panel": "#0F1219",
        "border": "#222733",
        "text": "#FAF9F6",
        "muted": "#9CA3AF",
        "dim": "#4B5563",
        "accent": "#F59E0B",
        "accent2": "#D97706",
        "accent3": "#B45309",
        "accent_soft": "#2A1F0D",
        "teal": "#14B8A6",
        "rose": "#F43F5E",
        "emerald": "#10B981",
        "grid_empty": "#171B24",
        "heat": ["#171B24", "#4A320C", "#854D0E", "#D97706", "#FBBF24"],
    },
    "light": {
        "bg": "#FAF9F6",
        "panel": "#FFFFFF",
        "border": "#E5E2DC",
        "text": "#090B10",
        "muted": "#57534E",
        "dim": "#A8A29E",
        "accent": "#D97706",
        "accent2": "#B45309",
        "accent3": "#92400E",
        "accent_soft": "#FEF3C7",
        "teal": "#0F766E",
        "rose": "#9F1239",
        "emerald": "#065F46",
        "grid_empty": "#EFECE6",
        "heat": ["#EFECE6", "#FDE68A", "#F59E0B", "#B45309", "#78350F"],
    },
}

# 5x7 crisp pixel font for hero name
FONT_5X7 = {
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "I": ["11111", "00100", "00100", "00100", "00100", "00100", "11111"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
}


def fetch_github_data() -> dict:
    """Fetch live GitHub stats & contributions via GraphQL when token exists."""
    fallback = {
        "commits": 320,
        "prs": 18,
        "issues": 12,
        "stars": 14,
        "repos": 7,
        "languages": [
            ("TypeScript", 42, "#3178C6"),
            ("Python", 28, "#D97706"),
            ("CSS", 14, "#0F766E"),
            ("JavaScript", 10, "#F59E0B"),
            ("Other", 6, "#9F1239"),
        ],
        "days": [],
        "total_contributions": 360,
        "current_streak": 12,
        "longest_streak": 28,
        "live": False,
    }

    # Build a deterministic subtle contribution grid fallback for offline preview
    rng = random.Random(42)
    today = dt.date.today()
    start = today - dt.timedelta(days=52 * 7 - 1)
    for i in range(52 * 7):
        d = start + dt.timedelta(days=i)
        c = rng.choices([0, 1, 3, 5, 8], weights=[52, 20, 14, 9, 5])[0]
        fallback["days"].append((d.isoformat(), c))

    if not TOKEN:
        return fallback

    query = """
    query($login: String!) {
      user(login: $login) {
        repositories(first: 100, ownerAffiliations: OWNER, isFork: false) {
          totalCount
          nodes {
            stargazerCount
            languages(first: 6, orderBy: {field: SIZE, direction: DESC}) {
              edges {
                size
                node { name color }
              }
            }
          }
        }
        pullRequests { totalCount }
        issues { totalCount }
        contributionsCollection {
          totalCommitContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
              }
            }
          }
        }
      }
    }
    """

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": "ehtishamhusain-profile-generator",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode())
        user = payload.get("data", {}).get("user")
        if not user:
            return fallback

        repos_node = user["repositories"]
        stars = sum(n["stargazerCount"] for n in repos_node["nodes"])
        lang_totals: dict[str, int] = {}
        lang_colors: dict[str, str] = {}
        for repo in repos_node["nodes"]:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                lang_totals[name] = lang_totals.get(name, 0) + edge["size"]
                lang_colors[name] = edge["node"].get("color") or "#D97706"

        total_bytes = sum(lang_totals.values()) or 1
        top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:5]
        languages = [
            (name, max(1, round((sz / total_bytes) * 100)), lang_colors[name])
            for name, sz in top_langs
        ]

        cal = user["contributionsCollection"]["contributionCalendar"]
        days = []
        for week in cal["weeks"]:
            for day in week["contributionDays"]:
                days.append((day["date"], int(day["contributionCount"])))

        # Compute streaks
        longest = 0
        running = 0
        for _, cnt in days:
            if cnt > 0:
                running += 1
                longest = max(longest, running)
            else:
                running = 0

        current = 0
        for _, cnt in reversed(days):
            if cnt > 0:
                current += 1
            elif current == 0:
                continue
            else:
                break

        return {
            "commits": int(user["contributionsCollection"]["totalCommitContributions"]),
            "prs": int(user["pullRequests"]["totalCount"]),
            "issues": int(user["issues"]["totalCount"]),
            "stars": int(stars),
            "repos": int(repos_node["totalCount"]),
            "languages": languages or fallback["languages"],
            "days": days,
            "total_contributions": int(cal["totalContributions"]),
            "current_streak": current,
            "longest_streak": longest,
            "live": True,
        }
    except Exception as exc:
        print(f"Warning: GraphQL fetch failed ({exc}); using fallback stats.")
        return fallback


def svg_wrap(width: int, height: int, body: str, extra_css: str = "") -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Helvetica, Arial, sans-serif; }}
    @keyframes pop {{
      0% {{ opacity: 0; transform: scale(0.3); }}
      100% {{ opacity: 1; transform: scale(1); }}
    }}
    @keyframes fadeUp {{
      0% {{ opacity: 0; transform: translateY(8px); }}
      100% {{ opacity: 1; transform: translateY(0); }}
    }}
    @keyframes growY {{
      0% {{ transform: scaleY(0); }}
      100% {{ transform: scaleY(1); }}
    }}
    @keyframes pulse {{
      0%, 100% {{ opacity: 1; }}
      50% {{ opacity: 0.45; }}
    }}
    .px {{ opacity: 0; animation: pop 0.45s cubic-bezier(0.16, 1, 0.3, 1) forwards; transform-box: fill-box; transform-origin: center; }}
    .fu {{ opacity: 0; animation: fadeUp 0.55s cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
    .bar {{ transform-box: fill-box; transform-origin: bottom center; animation: growY 0.8s cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
    .dot-pulse {{ animation: pulse 2.2s ease-in-out infinite; }}
    {extra_css}
  </style>
  {body}
</svg>
"""


def build_logo_mosaic(x0: int, y0: int, grid_size: int, cell: int, gap: int, theme: dict, is_dark: bool) -> str:
    """Convert portrait-source.png into an animated duotone Amber square pixel portrait."""
    rects = []
    if LOGO_PATH.exists():
        img = Image.open(LOGO_PATH).convert("L")
        img = ImageOps.autocontrast(img, cutoff=2)
        img = ImageEnhance.Contrast(img).enhance(1.38)
        img = img.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
        px = img.load()

        # Rich 7-step duotone Amber Gold ramps (inspired by the contribution-pixel portrait style)
        dark_ramp = [
            "#0D0F14",  # deepest shadow
            "#22180A",  # dark warm bronze
            "#4A2D09",  # deep amber
            "#7C420A",  # burnt amber
            "#B45309",  # warm amber
            "#D97706",  # bright amber gold
            "#F59E0B",  # honey gold
            "#FDE68A",  # warm cream highlight
        ]
        light_ramp = [
            "#1C1308",  # deepest espresso shadow
            "#452709",  # dark bronze
            "#78350F",  # deep amber
            "#92400E",  # warm amber
            "#B45309",  # golden amber
            "#D97706",  # bright amber
            "#F59E0B",  # soft gold
            "#FAF9F6",  # alabaster highlight
        ]
        ramp = dark_ramp if is_dark else light_ramp

        for row in range(grid_size):
            for col in range(grid_size):
                # Subtle rounded-square frame mask
                val = px[col, row] / 255.0
                idx = min(len(ramp) - 1, int(val * len(ramp)))
                fill = ramp[idx]
                delay = round(0.015 * (row + col) * 0.45, 2)
                x = x0 + col * (cell + gap)
                y = y0 + row * (cell + gap)
                # Slightly shrink deepest shadow pixels on dark background for depth
                if is_dark and idx == 0:
                    continue
                rects.append(
                    f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="1.2" fill="{fill}"/>'
                )
    return "\n  ".join(rects)


def build_hero(theme_name: str, t: dict) -> str:
    w, h = 920, 270
    is_dark = theme_name == "dark"
    mosaic = build_logo_mosaic(x0=32, y0=30, grid_size=30, cell=5.8, gap=1.2, theme=t, is_dark=is_dark)

    # Pixel-block text: "EHTISHAM"
    word = "EHTISHAM"
    px_size = 10
    px_gap = 2
    start_x = 278
    start_y = 66
    word_rects = []
    rng = random.Random(7)
    for ci, ch in enumerate(word):
        glyph = FONT_5X7[ch]
        for r, line in enumerate(glyph):
            for c, bit in enumerate(line):
                if bit != "1":
                    continue
                x = start_x + ci * (6 * (px_size + px_gap) - 1) + c * (px_size + px_gap)
                y = start_y + r * (px_size + px_gap)
                delay = round(0.15 + ci * 0.06 + rng.uniform(0, 0.22), 2)
                color = t["accent"] if (r == 0 and ci % 2 == 0) else t["accent2"] if r >= 5 else t["accent"]
                word_rects.append(
                    f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{px_size}" height="{px_size}" rx="2" fill="{color}"/>'
                )

    # Decorative quiet pixel shimmer along top-right
    accent_dots = []
    for r in range(3):
        for c in range(14):
            if rng.random() > 0.62:
                x = 710 + c * 12
                y = 28 + r * 12
                col = rng.choice([t["accent"], t["accent2"], t["teal"], t["grid_empty"]])
                delay = round(0.2 + rng.uniform(0, 0.6), 2)
                accent_dots.append(
                    f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="8" height="8" rx="1.5" fill="{col}" opacity="0.72"/>'
                )

    body = f"""
  <rect width="{w}" height="{h}" rx="18" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="0" y="0" width="{w}" height="3" rx="1.5" fill="{t['accent']}"/>

  <!-- Pixel-mosaic emblem -->
  <g>{mosaic}</g>

  <!-- Subtle corner decorative pixels -->
  <g>{''.join(accent_dots)}</g>

  <!-- Status eyebrow -->
  <circle class="dot-pulse" cx="284" cy="40" r="4" fill="{t['emerald']}"/>
  <text class="mono fu" style="animation-delay:0.1s" x="296" y="44" font-size="11" font-weight="700" letter-spacing="1.8" fill="{t['muted']}">NOTES FROM AN ONGOING BUILD</text>

  <!-- Pixel-block name -->
  <g>{''.join(word_rects)}</g>

  <!-- Tagline -->
  <text class="sans fu" style="animation-delay:0.55s" x="278" y="182" font-size="17" font-weight="700" fill="{t['text']}">AI &amp; Full-Stack Builder  ·  Author  ·  B.Tech AIML</text>
  <text class="mono fu" style="animation-delay:0.68s" x="278" y="208" font-size="12.5" fill="{t['muted']}">Plain-English Python, MCP, LLMs &amp; thoughtful software.</text>

  <!-- Bottom mini pill badges -->
  <g class="fu" style="animation-delay:0.8s">
    <rect x="278" y="224" width="150" height="24" rx="12" fill="{t['accent_soft']}" stroke="{t['accent']}" stroke-width="1"/>
    <text class="mono" x="353" y="240" text-anchor="middle" font-size="10.5" font-weight="700" fill="{t['accent']}">thelongcompile.in</text>

    <rect x="440" y="224" width="118" height="24" rx="12" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1"/>
    <text class="mono" x="499" y="240" text-anchor="middle" font-size="10.5" font-weight="700" fill="{t['teal']}">biteshare.in</text>

    <rect x="570" y="224" width="124" height="24" rx="12" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1"/>
    <text class="mono" x="632" y="240" text-anchor="middle" font-size="10.5" font-weight="600" fill="{t['muted']}">7 repos · 2 books</text>
  </g>
"""
    return svg_wrap(w, h, body)


def build_about(t: dict) -> str:
    w, h = 920, 290
    commits = [
        ("a7c2e19", "HEAD -> main", "Launched redesigned thelongcompile.in with 37 guides & books", "2026", t["accent"]),
        ("e4b108d", "", "Shipped 12-part Python & Model Context Protocol (MCP) series", "2026", t["teal"]),
        ("9d3f5a2", "", "Published Rewire Your Thinking & Echoes of the Heart on Kindle", "2026", t["rose"]),
        ("c2a8f71", "", "Built BiteShare to reduce hunger and surplus food waste", "2026", t["emerald"]),
        ("7f1e3b4", "", "Developed AI Handwritten Answer Evaluator & Zen Study Planner", "2025", t["accent2"]),
        ("1b09d2c", "", "Init: B.Tech AIML student exploring code, AI & clear writing", "Now", t["muted"]),
    ]

    rows = []
    y_start = 82
    row_h = 33
    line_bottom = y_start + (len(commits) - 1) * row_h
    rows.append(
        f'<line x1="48" y1="{y_start}" x2="48" y2="{line_bottom}" stroke="{t["border"]}" stroke-width="2"/>'
    )
    for idx, (sha, ref, msg, date, col) in enumerate(commits):
        y = y_start + idx * row_h
        delay = round(0.12 + idx * 0.1, 2)
        ref_svg = ""
        msg_x = 128
        if ref:
            ref_svg = (
                f'<rect x="124" y="{y - 11}" width="92" height="17" rx="4" fill="{t["accent_soft"]}" stroke="{t["accent"]}" stroke-width="0.9"/>'
                f'<text class="mono" x="170" y="{y + 1}" text-anchor="middle" font-size="9.5" font-weight="700" fill="{t["accent"]}">{html.escape(ref)}</text>'
            )
            msg_x = 228
        rows.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <circle cx="48" cy="{y - 3}" r="5.5" fill="{col}" stroke="{t['bg']}" stroke-width="2"/>
      <text class="mono" x="64" y="{y + 1}" font-size="11.5" font-weight="700" fill="{t['accent']}">{sha}</text>
      {ref_svg}
      <text class="mono" x="{msg_x}" y="{y + 1}" font-size="12" fill="{t['text']}">{html.escape(msg)}</text>
      <text class="mono" x="886" y="{y + 1}" text-anchor="end" font-size="10.5" fill="{t['dim']}">{date}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <!-- Header bar -->
  <rect x="0" y="0" width="{w}" height="42" rx="16" fill="{t['bg']}"/>
  <rect x="0" y="26" width="{w}" height="16" fill="{t['bg']}"/>
  <line x1="0" y1="42" x2="{w}" y2="42" stroke="{t['border']}" stroke-width="1"/>
  <rect x="20" y="15" width="12" height="12" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="42" y="25" font-size="12.5" font-weight="800" fill="{t['text']}">about</text>
  <text class="mono" x="92" y="25" font-size="11.5" fill="{t['dim']}">git log --graph --oneline</text>
  {''.join(rows)}
"""
    return svg_wrap(w, h, body)


def build_stack(t: dict) -> str:
    w, h = 920, 210
    items = [
        ("PY", "Python", "#3776AB"),
        ("TS", "TypeScript", "#3178C6"),
        ("JS", "JavaScript", "#D97706"),
        ("NX", "Next.js", "#0F766E"),
        ("RE", "React", "#0284C7"),
        ("TW", "Tailwind", "#0D9488"),
        ("SB", "Supabase", "#10B981"),
        ("PG", "PostgreSQL", "#4169E1"),
        ("CF", "Cloudflare", "#F38020"),
        ("MD", "MDX", "#B45309"),
        ("MC", "MCP", "#0F766E"),
        ("GT", "Git", "#F05032"),
    ]
    tiles = []
    cols = 6
    tw, th = 134, 58
    gx, gy = 14, 14
    sx, sy = 26, 62
    for i, (abbr, name, badge_col) in enumerate(items):
        r, c = divmod(i, cols)
        x = sx + c * (tw + gx)
        y = sy + r * (th + gy)
        delay = round(0.06 + i * 0.045, 2)
        tiles.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="10" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <rect x="{x + 12}" y="{y + 13}" width="32" height="32" rx="7" fill="{badge_col}"/>
      <text class="mono" x="{x + 28}" y="{y + 33}" text-anchor="middle" font-size="11" font-weight="800" fill="#FFFFFF">{abbr}</text>
      <text class="sans" x="{x + 54}" y="{y + 33}" font-size="12.5" font-weight="700" fill="{t['text']}">{html.escape(name)}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="0" y="0" width="{w}" height="42" rx="16" fill="{t['bg']}"/>
  <rect x="0" y="26" width="{w}" height="16" fill="{t['bg']}"/>
  <line x1="0" y1="42" x2="{w}" y2="42" stroke="{t['border']}" stroke-width="1"/>
  <rect x="20" y="15" width="12" height="12" rx="2" fill="{t['teal']}"/>
  <text class="mono" x="42" y="25" font-size="12.5" font-weight="800" fill="{t['text']}">stack</text>
  <text class="mono" x="92" y="25" font-size="11.5" fill="{t['dim']}">ls ~/stack | wc -l  -&gt;  {len(items)}</text>
  {''.join(tiles)}
"""
    return svg_wrap(w, h, body)


def build_stats_and_langs(t: dict, data: dict) -> str:
    w, h = 920, 236
    # Left panel: square-block bar chart stats
    bars = [
        ("commits", data["commits"], t["accent"]),
        ("PRs", data["prs"], t["teal"]),
        ("issues", data["issues"], t["accent2"]),
        ("stars", data["stars"], t["rose"]),
        ("repos", data["repos"], t["emerald"]),
    ]
    max_val = max(max(v for _, v, _ in bars), 1)

    bar_svgs = []
    for i, (label, val, col) in enumerate(bars):
        bx = 44 + i * 96
        bar_h = max(14, int((val / max_val) * 102))
        by = 178 - bar_h
        delay = round(0.15 + i * 0.08, 2)
        bar_svgs.append(
            f"""<g>
      <text class="mono fu" style="animation-delay:{delay + 0.2}s" x="{bx + 24}" y="{by - 8}" text-anchor="middle" font-size="12.5" font-weight="800" fill="{t['text']}">{val:,}</text>
      <rect class="bar" style="animation-delay:{delay}s" x="{bx}" y="{by}" width="48" height="{bar_h}" rx="4" fill="{col}"/>
      <text class="mono" x="{bx + 24}" y="200" text-anchor="middle" font-size="10.5" fill="{t['muted']}">{label}</text>
    </g>"""
        )

    # Right panel: waffle grid languages
    langs = data["languages"][:5]
    # Build 50 cells (10 x 5)
    cells_colors = []
    for _, pct, col in langs:
        n = max(1, round(pct / 2))
        cells_colors.extend([col] * n)
    cells_colors = (cells_colors + [t["grid_empty"]] * 50)[:50]

    waffle = []
    wx0, wy0 = 568, 66
    for idx, col in enumerate(cells_colors):
        r, c = divmod(idx, 10)
        x = wx0 + c * 18
        y = wy0 + r * 18
        delay = round(0.08 + (r + c) * 0.03, 2)
        waffle.append(
            f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="14" height="14" rx="2.5" fill="{col}"/>'
        )

    legend = []
    for i, (name, pct, col) in enumerate(langs):
        ly = 78 + i * 24
        legend.append(
            f"""<rect x="762" y="{ly - 9}" width="10" height="10" rx="2" fill="{col}"/>
      <text class="mono" x="778" y="{ly}" font-size="11" font-weight="600" fill="{t['text']}">{html.escape(name)}</text>
      <text class="mono" x="894" y="{ly}" text-anchor="end" font-size="11" fill="{t['muted']}">{pct}%</text>"""
        )

    live_tag = "live · github api" if data.get("live") else "snapshot · auto-updates on push"

    body = f"""
  <!-- Left Card: Stats -->
  <rect x="0" y="0" width="530" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="20" y="18" width="12" height="12" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="40" y="28" font-size="12.5" font-weight="800" fill="{t['text']}">stats</text>
  <text class="mono" x="508" y="28" text-anchor="end" font-size="10" fill="{t['dim']}">{live_tag}</text>
  <line x1="20" y1="42" x2="510" y2="42" stroke="{t['border']}" stroke-width="1"/>
  {''.join(bar_svgs)}

  <!-- Right Card: Languages Waffle -->
  <rect x="546" y="0" width="374" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="566" y="18" width="12" height="12" rx="2" fill="{t['rose']}"/>
  <text class="mono" x="586" y="28" font-size="12.5" font-weight="800" fill="{t['text']}">languages</text>
  <line x1="566" y1="42" x2="900" y2="42" stroke="{t['border']}" stroke-width="1"/>
  {''.join(waffle)}
  {''.join(legend)}
"""
    return svg_wrap(w, h, body)


def build_streak(t: dict, data: dict) -> str:
    w, h = 920, 178
    days = data["days"][-52 * 7 :]
    heat = t["heat"]
    cells = []
    sx, sy = 44, 62
    step = 13
    for i, (_, cnt) in enumerate(days):
        week, dow = divmod(i, 7)
        if cnt == 0:
            col = heat[0]
        elif cnt <= 1:
            col = heat[1]
        elif cnt <= 3:
            col = heat[2]
        elif cnt <= 6:
            col = heat[3]
        else:
            col = heat[4]
        x = sx + week * step
        y = sy + dow * step
        delay = round(min(0.012 * week, 0.65), 2)
        cells.append(
            f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="10" height="10" rx="2" fill="{col}"/>'
        )

    body = f"""
  <rect width="{w}" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="20" y="18" width="12" height="12" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="40" y="28" font-size="12.5" font-weight="800" fill="{t['text']}">streak</text>
  <text class="mono" x="96" y="28" font-size="11" fill="{t['dim']}">last 52 weeks</text>
  <line x1="20" y1="42" x2="900" y2="42" stroke="{t['border']}" stroke-width="1"/>

  <!-- Day labels -->
  <text class="mono" x="20" y="84" font-size="9.5" fill="{t['dim']}">Mon</text>
  <text class="mono" x="20" y="110" font-size="9.5" fill="{t['dim']}">Wed</text>
  <text class="mono" x="20" y="136" font-size="9.5" fill="{t['dim']}">Fri</text>

  <!-- Contribution grid -->
  <g>{''.join(cells)}</g>

  <!-- Right summary column -->
  <line x1="736" y1="58" x2="736" y2="154" stroke="{t['border']}" stroke-width="1"/>
  <text class="mono" x="758" y="76" font-size="22" font-weight="800" fill="{t['accent']}">{data['total_contributions']:,}</text>
  <text class="mono" x="758" y="92" font-size="10" fill="{t['muted']}">contributions</text>

  <text class="mono" x="758" y="120" font-size="15" font-weight="800" fill="{t['text']}">{data['current_streak']} days</text>
  <text class="mono" x="758" y="134" font-size="10" fill="{t['muted']}">current streak</text>

  <text class="mono" x="758" y="156" font-size="10.5" font-weight="700" fill="{t['teal']}">longest: {data['longest_streak']} days</text>
"""
    return svg_wrap(w, h, body)


def build_projects(t: dict) -> str:
    w, h = 920, 294
    cards = [
        (
            "thelongcompile.in",
            "PRIVATE · LIVE",
            "Editorial home for plain-English Python, MCP (12-part), Git, and LLM guides, 2 Kindle books & a quiet builder journal.",
            "Next.js · TypeScript · MDX · Supabase · Cloudflare",
            t["accent"],
        ),
        (
            "biteshare.in",
            "PRIVATE · LIVE",
            "A project dedicated to reducing hunger and food waste by connecting surplus food with communities via live maps & PIN handoff.",
            "Next.js · TypeScript · Supabase Realtime · Leaflet",
            t["emerald"],
        ),
        (
            "zen-study-planner",
            "PUBLIC · LIVE",
            "Calm cognitive workspace combining Pomodoro deep-focus timers, spaced-repetition flashcards & AI-generated quizzes.",
            "React · Next.js · Tailwind CSS · AI",
            t["teal"],
        ),
        (
            "ai-answer-evaluator",
            "R&D · PYTHON",
            "Handwritten exam script grading pipeline combining multi-layer OCR extraction with semantic NLP scoring against rubrics.",
            "Python · OCR · NLP · Deep Learning",
            t["rose"],
        ),
    ]

    card_svgs = []
    cw, ch = 426, 108
    for i, (name, badge, desc, stack, col) in enumerate(cards):
        r, c = divmod(i, 2)
        x = 24 + c * (cw + 20)
        y = 58 + r * (ch + 16)
        delay = round(0.1 + i * 0.08, 2)
        # Word-wrap description manually at ~54 chars
        words = desc.split()
        lines, cur = [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 <= 56:
                cur = f"{cur} {wd}".strip()
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        lines = lines[:2]
        line_svg = "".join(
            f'<text class="sans" x="{x + 18}" y="{y + 52 + li * 16}" font-size="11.5" fill="{t["muted"]}">{html.escape(ln)}</text>'
            for li, ln in enumerate(lines)
        )
        card_svgs.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="12" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1"/>
      <rect x="{x}" y="{y + 12}" width="3.5" height="{ch - 24}" rx="1.5" fill="{col}"/>
      <text class="mono" x="{x + 18}" y="{y + 28}" font-size="13.5" font-weight="800" fill="{t['text']}">{html.escape(name)}</text>
      <text class="mono" x="{x + cw - 16}" y="{y + 27}" text-anchor="end" font-size="9.5" font-weight="700" fill="{col}">{html.escape(badge)}</text>
      {line_svg}
      <text class="mono" x="{x + 18}" y="{y + 92}" font-size="10" fill="{t['dim']}">{html.escape(stack)}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" rx="16" fill="{t['panel']}" stroke="{t['border']}" stroke-width="1.5"/>
  <rect x="0" y="0" width="{w}" height="42" rx="16" fill="{t['bg']}"/>
  <rect x="0" y="26" width="{w}" height="16" fill="{t['bg']}"/>
  <line x1="0" y1="42" x2="{w}" y2="42" stroke="{t['border']}" stroke-width="1"/>
  <rect x="20" y="15" width="12" height="12" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="42" y="25" font-size="12.5" font-weight="800" fill="{t['text']}">projects</text>
  <text class="mono" x="116" y="25" font-size="11.5" fill="{t['dim']}">gh repo list --featured</text>
  {''.join(card_svgs)}
"""
    return svg_wrap(w, h, body)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    data = fetch_github_data()
    print(f"Generating SVGs (live GitHub API = {data['live']})...")

    for mode, theme in THEMES.items():
        (ASSETS / f"hero-{mode}.svg").write_text(build_hero(mode, theme), encoding="utf-8")
        (ASSETS / f"about-{mode}.svg").write_text(build_about(theme), encoding="utf-8")
        (ASSETS / f"stack-{mode}.svg").write_text(build_stack(theme), encoding="utf-8")
        (ASSETS / f"stats-{mode}.svg").write_text(build_stats_and_langs(theme, data), encoding="utf-8")
        (ASSETS / f"streak-{mode}.svg").write_text(build_streak(theme, data), encoding="utf-8")
        (ASSETS / f"projects-{mode}.svg").write_text(build_projects(theme), encoding="utf-8")

    print("Done! Generated 12 animated SVGs in assets/.")


if __name__ == "__main__":
    main()
