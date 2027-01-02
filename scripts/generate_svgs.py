"""
Generates a seamless, ultra-minimal pixel-terminal GitHub profile README
(both dark & light SVGs) for Ehtisham Husain (https://github.com/ehtishamhusain).

Matches the clean, borderless contribution-pixel aesthetic:
  1. hero     - 46x46 background-free Amber pixel portrait + pixel-block name
  2. about    - Seamless `git log --graph` commit timeline
  3. stack    - Minimal square icon tiles with clean spacing
  4. stats    - Stacked pixel-square bar charts + 10x5 waffle languages
  5. streak   - Full-width 52-week contribution heatmap + month labels
  6. projects - Sleek 2x2 repo cards with language dots (BiteShare = hunger/waste project)
  7. footer   - Minimal `git push origin main` sign-off bar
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
        "bg": "#0D1117",
        "card": "#11161D",
        "border": "#21262D",
        "rule": "#1F242C",
        "text": "#F0F6FC",
        "muted": "#8B949E",
        "dim": "#484F58",
        "accent": "#F59E0B",
        "accent2": "#D97706",
        "accent3": "#B45309",
        "accent_soft": "#2A1F0D",
        "teal": "#2DD4BF",
        "emerald": "#3FB950",
        "rose": "#F43F5E",
        "heat": ["#161B22", "#4A2E08", "#854D0E", "#D97706", "#FBBF24"],
    },
    "light": {
        "bg": "#FFFFFF",
        "card": "#FAF9F6",
        "border": "#D8D4CC",
        "rule": "#E7E4DE",
        "text": "#090B10",
        "muted": "#57534E",
        "dim": "#A8A29E",
        "accent": "#D97706",
        "accent2": "#B45309",
        "accent3": "#92400E",
        "accent_soft": "#FEF3C7",
        "teal": "#0F766E",
        "emerald": "#065F46",
        "rose": "#9F1239",
        "heat": ["#EFECE6", "#FDE68A", "#F59E0B", "#B45309", "#78350F"],
    },
}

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
    fallback = {
        "commits": 320,
        "prs": 18,
        "issues": 12,
        "stars": 14,
        "repos": 7,
        "languages": [
            ("TypeScript", 42, "#F59E0B"),
            ("Python", 28, "#D97706"),
            ("CSS", 14, "#B45309"),
            ("JavaScript", 10, "#92400E"),
            ("Other", 6, "#57534E"),
        ],
        "days": [],
        "total_contributions": 360,
        "current_streak": 12,
        "longest_streak": 28,
        "live": False,
    }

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
        for repo in repos_node["nodes"]:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                lang_totals[name] = lang_totals.get(name, 0) + edge["size"]

        total_bytes = sum(lang_totals.values()) or 1
        top_langs = sorted(lang_totals.items(), key=lambda x: x[1], reverse=True)[:5]
        palette = ["#FBBF24", "#F59E0B", "#D97706", "#B45309", "#78350F"]
        languages = [
            (name, max(1, round((sz / total_bytes) * 100)), palette[i % len(palette)])
            for i, (name, sz) in enumerate(top_langs)
        ]

        cal = user["contributionsCollection"]["contributionCalendar"]
        days = [
            (day["date"], int(day["contributionCount"]))
            for week in cal["weeks"]
            for day in week["contributionDays"]
        ]

        longest = running = 0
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


def svg_wrap(width: int, height: int, body: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img">
  <style>
    .mono {{ font-family: ui-monospace, SFMono-Regular, "JetBrains Mono", Menlo, Monaco, Consolas, monospace; }}
    .sans {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, Helvetica, Arial, sans-serif; }}
    @keyframes pop {{
      0% {{ opacity: 0; transform: scale(0.35); }}
      100% {{ opacity: 1; transform: scale(1); }}
    }}
    @keyframes fadeUp {{
      0% {{ opacity: 0; transform: translateY(7px); }}
      100% {{ opacity: 1; transform: translateY(0); }}
    }}
    .px {{ opacity: 0; animation: pop 0.42s cubic-bezier(0.16, 1, 0.3, 1) forwards; transform-box: fill-box; transform-origin: center; }}
    .fu {{ opacity: 0; animation: fadeUp 0.5s cubic-bezier(0.16, 1, 0.3, 1) forwards; }}
  </style>
  {body}
</svg>
"""


def section_header(x: int, y: int, label: str, cmd: str, t: dict, width: int = 920) -> str:
    return f"""
  <rect x="{x}" y="{y - 10}" width="10" height="10" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="{x + 18}" y="{y}" font-size="13" font-weight="800" fill="{t['text']}">{html.escape(label)}</text>
  <text class="mono" x="{x + 18 + len(label) * 9 + 14}" y="{y}" font-size="11.5" fill="{t['dim']}">{html.escape(cmd)}</text>
  <line x1="{x}" y1="{y + 12}" x2="{width - x}" y2="{y + 12}" stroke="{t['rule']}" stroke-width="1"/>
"""


def build_logo_mosaic(x0: int, y0: int, grid_size: int, cell: float, gap: float, is_dark: bool) -> str:
    rects = []
    if not LOGO_PATH.exists():
        return ""

    rgb_img = Image.open(LOGO_PATH).convert("RGB")
    w, h = rgb_img.size
    rgb_img = rgb_img.crop((int(w * 0.08), int(h * 0.02), int(w * 0.92), int(h * 0.88)))
    rgb_small = rgb_img.resize((grid_size, grid_size), Image.Resampling.LANCZOS)
    gray_img = ImageEnhance.Contrast(ImageOps.autocontrast(rgb_small.convert("L"), cutoff=1)).enhance(1.3)

    rgb_px = rgb_small.load()
    g_px = gray_img.load()

    corners = [
        rgb_px[1, 1], rgb_px[2, 2], rgb_px[1, 4],
        rgb_px[grid_size - 2, 1], rgb_px[grid_size - 3, 2], rgb_px[grid_size - 2, 4],
    ]
    wr = sum(c[0] for c in corners) / len(corners)
    wg = sum(c[1] for c in corners) / len(corners)
    wb = sum(c[2] for c in corners) / len(corners)

    cx = (grid_size - 1) / 2.0
    cy = (grid_size - 1) * 0.52

    dark_ramp = ["#1E1409", "#45270A", "#78350F", "#B45309", "#D97706", "#F59E0B", "#FBBF24", "#FEF3C7"]
    light_ramp = ["#090B10", "#3B2108", "#78350F", "#92400E", "#B45309", "#D97706", "#F59E0B", "#D6D3D1"]
    ramp = dark_ramp if is_dark else light_ramp

    for row in range(grid_size):
        for col in range(grid_size):
            r, g, b = rgb_px[col, row]
            lum = g_px[col, row] / 255.0

            nx = (col - cx) / (grid_size * 0.46)
            ny = (row - cy) / (grid_size * 0.54)
            edist = (nx * nx + ny * ny) ** 0.5

            is_above_shoulders = row < int(grid_size * 0.74)
            color_dist = ((r - wr) ** 2 + (g - wg) ** 2 + (b - wb) ** 2) ** 0.5
            is_wall = is_above_shoulders and (
                (color_dist < 56 and lum > 0.25)
                or (col < int(grid_size * 0.25) and row > int(grid_size * 0.12))
                or (col > int(grid_size * 0.76) and row > int(grid_size * 0.12))
            )
            if edist > 1.02 or is_wall:
                continue

            edge_alpha = 1.0 if edist < 0.80 else max(0.0, (1.02 - edist) / 0.22)
            if edge_alpha < 0.22:
                continue

            if is_dark:
                fill = "#2B1907" if lum < 0.13 else ramp[min(len(ramp) - 1, int(lum * len(ramp)))]
            else:
                fill = ramp[min(len(ramp) - 1, int((1.0 - lum) * len(ramp)))]

            x = round(x0 + col * (cell + gap), 2)
            y = round(y0 + row * (cell + gap), 2)
            op = round(edge_alpha * 0.98, 2)
            delay = round(0.008 * (row + col) * 0.45, 2)
            rects.append(
                f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="0.9" fill="{fill}" fill-opacity="{op}"/>'
            )
    return "\n  ".join(rects)


def build_hero(theme_name: str, t: dict) -> str:
    w, h = 920, 260
    is_dark = theme_name == "dark"
    mosaic = build_logo_mosaic(x0=18, y0=16, grid_size=46, cell=4.1, gap=0.8, is_dark=is_dark)

    word = "EHTISHAM"
    px_size, px_gap = 11.5, 2.2
    start_x, start_y = 278, 56
    rng = random.Random(7)
    word_rects = []
    for ci, ch in enumerate(word):
        for r, line in enumerate(FONT_5X7[ch]):
            for c, bit in enumerate(line):
                if bit != "1":
                    continue
                x = round(start_x + ci * (6 * (px_size + px_gap) - 1) + c * (px_size + px_gap), 2)
                y = round(start_y + r * (px_size + px_gap), 2)
                delay = round(0.12 + ci * 0.05 + rng.uniform(0, 0.2), 2)
                color = t["accent"] if r < 4 else t["accent2"]
                word_rects.append(
                    f'<rect class="px" style="animation-delay:{delay}s" x="{x}" y="{y}" width="{px_size}" height="{px_size}" rx="2" fill="{color}"/>'
                )

    bar_dots = []
    for i in range(44):
        bx = 278 + i * 14
        col = rng.choices(t["heat"], weights=[34, 20, 18, 16, 12])[0]
        delay = round(0.32 + i * 0.014, 2)
        bar_dots.append(
            f'<rect class="px" style="animation-delay:{delay}s" x="{bx}" y="220" width="10" height="10" rx="2" fill="{col}"/>'
        )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  <g>{mosaic}</g>
  <g>{''.join(word_rects)}</g>
  <text class="mono fu" style="animation-delay:0.48s" x="278" y="182" font-size="14" font-weight="700" fill="{t['text']}">AI &amp; Full-Stack Builder · Author · thelongcompile.in</text>
  <text class="mono fu" style="animation-delay:0.58s" x="278" y="203" font-size="11.5" fill="{t['muted']}">Notes from an ongoing build · Plain-English Python, MCP &amp; AI</text>
  <g>{''.join(bar_dots)}</g>
"""
    return svg_wrap(w, h, body)


def build_about(t: dict) -> str:
    w, h = 920, 240
    commits = [
        ("a7c2e19", "HEAD -> main", "launched redesigned thelongcompile.in with 37 guides & 2 books", "Now", t["accent"]),
        ("e4b108d", "", "shipped 12-part Python & Model Context Protocol (MCP) series", "2026", t["teal"]),
        ("9d3f5a2", "", "published Rewire Your Thinking & Echoes of the Heart on Kindle", "2026", t["rose"]),
        ("c2a8f71", "", "built BiteShare, a project for reducing hunger and food waste", "2026", t["emerald"]),
        ("7f1e3b4", "", "built Zen Study Planner & AI Handwritten Answer Evaluator", "2025", t["accent2"]),
        ("1b09d2c", "", "init: B.Tech AIML student exploring code, AI & clear writing", "Init", t["muted"]),
    ]

    rows = []
    y0, step = 68, 30
    rows.append(f'<line x1="28" y1="{y0}" x2="28" y2="{y0 + (len(commits) - 1) * step}" stroke="{t["accent3"]}" stroke-width="2" opacity="0.65"/>')
    for i, (sha, ref, msg, when, col) in enumerate(commits):
        y = y0 + i * step
        delay = round(0.08 + i * 0.08, 2)
        badge = ""
        mx = 104
        if ref:
            badge = (
                f'<rect x="102" y="{y - 10}" width="88" height="16" rx="3" fill="{t["accent_soft"]}" stroke="{t["accent"]}" stroke-width="0.9"/>'
                f'<text class="mono" x="146" y="{y + 1.5}" text-anchor="middle" font-size="9" font-weight="700" fill="{t["accent"]}">{html.escape(ref)}</text>'
            )
            mx = 202
        rows.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <circle cx="28" cy="{y - 3}" r="4.5" fill="{col}" stroke="{t['bg']}" stroke-width="1.5"/>
      <text class="mono" x="44" y="{y + 1}" font-size="11" font-weight="700" fill="{t['accent']}">{sha}</text>
      {badge}
      <text class="mono" x="{mx}" y="{y + 1}" font-size="11.5" fill="{t['text']}">{html.escape(msg)}</text>
      <text class="mono" x="898" y="{y + 1}" text-anchor="end" font-size="10.5" fill="{t['dim']}">{when}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  {section_header(20, 26, "about", "git log --graph", t, w)}
  {''.join(rows)}
"""
    return svg_wrap(w, h, body)


def build_stack(t: dict) -> str:
    w, h = 920, 188
    items = [
        ("PY", "Python", "#3776AB"),
        ("TS", "TypeScript", "#3178C6"),
        ("JS", "JavaScript", "#EAB308"),
        ("NX", "Next.js", "#F0F6FC"),
        ("RE", "React", "#38BDF8"),
        ("TW", "Tailwind", "#14B8A6"),
        ("SB", "Supabase", "#10B981"),
        ("PG", "Postgres", "#3B82F6"),
        ("CF", "Cloudflare", "#F97316"),
        ("MD", "MDX", "#D97706"),
        ("MC", "MCP", "#0F766E"),
        ("GT", "Git", "#F05032"),
    ]
    tiles = []
    cols = 6
    tw, th = 136, 56
    gx, gy = 13, 12
    sx, sy = 20, 56
    for i, (abbr, name, col) in enumerate(items):
        r, c = divmod(i, cols)
        x = sx + c * (tw + gx)
        y = sy + r * (th + gy)
        delay = round(0.04 + i * 0.04, 2)
        fg = "#090B10" if col in ("#F0F6FC", "#EAB308") else "#FFFFFF"
        tiles.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="8" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
      <rect x="{x + 12}" y="{y + 12}" width="32" height="32" rx="6" fill="{col}"/>
      <text class="mono" x="{x + 28}" y="{y + 32}" text-anchor="middle" font-size="11" font-weight="800" fill="{fg}">{abbr}</text>
      <text class="sans" x="{x + 54}" y="{y + 32}" font-size="12" font-weight="700" fill="{t['text']}">{html.escape(name)}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  {section_header(20, 26, "stack", "ls ~/stack | wc -l  12", t, w)}
  {''.join(tiles)}
"""
    return svg_wrap(w, h, body)


def build_stats_and_langs(t: dict, data: dict) -> str:
    w, h = 920, 224
    bars = [
        ("commits", data["commits"]),
        ("PRs", data["prs"]),
        ("issues", data["issues"]),
        ("stars", data["stars"]),
        ("repos", data["repos"]),
    ]
    max_val = max(max(v for _, v in bars), 1)

    # Stacked contribution-pixel bar columns (exact reel signature!)
    bar_svgs = []
    max_rows = 12
    for i, (label, val) in enumerate(bars):
        bx = 42 + i * 96
        n_rows = max(1, round((val / max_val) * max_rows))
        top_y = 178 - n_rows * 10
        bar_svgs.append(
            f'<text class="mono fu" style="animation-delay:{round(0.15 + i * 0.08, 2)}s" x="{bx + 24}" y="{top_y - 10}" text-anchor="middle" font-size="13" font-weight="800" fill="{t["text"]}">{val:,}</text>'
        )
        for rr in range(n_rows):
            ry = 168 - rr * 10
            # Gradient from burnt amber at bottom to bright honey gold at peak
            frac = rr / max(max_rows - 1, 1)
            col = t["heat"][1] if frac < 0.25 else t["heat"][2] if frac < 0.55 else t["heat"][3] if frac < 0.8 else t["heat"][4]
            delay = round(0.12 + i * 0.07 + rr * 0.025, 2)
            bar_svgs.append(
                f'<rect class="px" style="animation-delay:{delay}s" x="{bx}" y="{ry}" width="48" height="7" rx="1.5" fill="{col}"/>'
            )
        bar_svgs.append(
            f'<text class="mono" x="{bx + 24}" y="198" text-anchor="middle" font-size="10.5" fill="{t["muted"]}">{label}</text>'
        )

    # Right side: 10x5 waffle grid languages
    langs = data["languages"][:5]
    colors = []
    for _, pct, col in langs:
        colors.extend([col] * max(1, round(pct / 2)))
    colors = (colors + [t["heat"][0]] * 50)[:50]

    waffle = []
    wx0, wy0 = 576, 68
    for idx, col in enumerate(colors):
        r, c = divmod(idx, 10)
        delay = round(0.08 + (r + c) * 0.025, 2)
        waffle.append(
            f'<rect class="px" style="animation-delay:{delay}s" x="{wx0 + c * 17}" y="{wy0 + r * 17}" width="13" height="13" rx="2" fill="{col}"/>'
        )

    legend = []
    for i, (name, pct, col) in enumerate(langs):
        ly = 80 + i * 23
        legend.append(
            f'<rect x="762" y="{ly - 9}" width="9" height="9" rx="2" fill="{col}"/>'
            f'<text class="mono" x="777" y="{ly}" font-size="11" font-weight="600" fill="{t["text"]}">{html.escape(name)}</text>'
            f'<text class="mono" x="898" y="{ly}" text-anchor="end" font-size="10.5" fill="{t["muted"]}">{pct}%</text>'
        )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  <rect x="20" y="16" width="10" height="10" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="38" y="26" font-size="13" font-weight="800" fill="{t['text']}">stats</text>
  <line x1="20" y1="38" x2="540" y2="38" stroke="{t['rule']}" stroke-width="1"/>
  {''.join(bar_svgs)}

  <rect x="576" y="16" width="10" height="10" rx="2" fill="{t['accent']}"/>
  <text class="mono" x="594" y="26" font-size="13" font-weight="800" fill="{t['text']}">languages</text>
  <line x1="576" y1="38" x2="900" y2="38" stroke="{t['rule']}" stroke-width="1"/>
  {''.join(waffle)}
  {''.join(legend)}
"""
    return svg_wrap(w, h, body)


def build_streak(t: dict, data: dict) -> str:
    w, h = 920, 174
    days = data["days"][-52 * 7 :]
    heat = t["heat"]
    cells = []
    sx, sy, step = 48, 66, 13
    for i, (_, cnt) in enumerate(days):
        week, dow = divmod(i, 7)
        col = heat[0] if cnt == 0 else heat[1] if cnt <= 1 else heat[2] if cnt <= 3 else heat[3] if cnt <= 6 else heat[4]
        delay = round(min(0.01 * week, 0.58), 2)
        cells.append(
            f'<rect class="px" style="animation-delay:{delay}s" x="{sx + week * step}" y="{sy + dow * step}" width="10" height="10" rx="2" fill="{col}"/>'
        )

    months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    ml = "".join(
        f'<text class="mono" x="{sx + int(i * 4.33) * step}" y="58" font-size="9.5" fill="{t["dim"]}">{m}</text>'
        for i, m in enumerate(months)
    )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  {section_header(20, 26, "streak", "last 52 weeks", t, w)}
  {ml}
  <text class="mono" x="20" y="88" font-size="9.5" fill="{t['dim']}">Mon</text>
  <text class="mono" x="20" y="114" font-size="9.5" fill="{t['dim']}">Wed</text>
  <text class="mono" x="20" y="140" font-size="9.5" fill="{t['dim']}">Fri</text>
  <g>{''.join(cells)}</g>

  <line x1="738" y1="54" x2="738" y2="156" stroke="{t['rule']}" stroke-width="1"/>
  <text class="mono" x="760" y="78" font-size="24" font-weight="800" fill="{t['accent']}">{data['total_contributions']:,}</text>
  <text class="mono" x="760" y="94" font-size="10" fill="{t['muted']}">contributions</text>

  <text class="mono" x="760" y="122" font-size="15" font-weight="800" fill="{t['text']}">{data['current_streak']} days</text>
  <text class="mono" x="760" y="136" font-size="10" fill="{t['muted']}">current streak</text>

  <text class="mono" x="760" y="156" font-size="10.5" font-weight="700" fill="{t['accent2']}">longest: {data['longest_streak']} days</text>
"""
    return svg_wrap(w, h, body)


def build_projects(t: dict) -> str:
    w, h = 920, 278
    cards = [
        ("thelongcompile.in", "Private", "Editorial home for Python, MCP (12-part), Git & LLM guides, 2 Kindle books, and a quiet builder journal.", "TypeScript", "#F59E0B"),
        ("biteshare.in", "Private", "Project dedicated to reducing hunger and food waste via live proximity maps and verified pickup PINs.", "TypeScript", "#10B981"),
        ("zen-study-planner", "Public", "Calm study workspace with Pomodoro focus timers, spaced-repetition flashcards, and AI-generated quizzes.", "JavaScript", "#2DD4BF"),
        ("ai-answer-evaluator", "R&D", "Handwritten exam script grading pipeline combining multi-layer OCR extraction with semantic NLP scoring.", "Python", "#F43F5E"),
    ]
    cw, ch = 432, 100
    card_svgs = []
    for i, (name, vis, desc, lang, dot_col) in enumerate(cards):
        r, c = divmod(i, 2)
        x = 20 + c * (cw + 16)
        y = 56 + r * (ch + 14)
        delay = round(0.08 + i * 0.08, 2)
        words = desc.split()
        lines, cur = [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 <= 58:
                cur = f"{cur} {wd}".strip()
            else:
                lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
        ls = "".join(
            f'<text class="sans" x="{x + 16}" y="{y + 48 + li * 16}" font-size="11.5" fill="{t["muted"]}">{html.escape(ln)}</text>'
            for li, ln in enumerate(lines[:2])
        )
        card_svgs.append(
            f"""<g class="fu" style="animation-delay:{delay}s">
      <rect x="{x}" y="{y}" width="{cw}" height="{ch}" rx="8" fill="{t['card']}" stroke="{t['border']}" stroke-width="1"/>
      <rect x="{x + 16}" y="{y + 17}" width="8" height="8" rx="1.5" fill="{dot_col}"/>
      <text class="mono" x="{x + 32}" y="{y + 25}" font-size="12.5" font-weight="800" fill="{t['text']}">{html.escape(name)}</text>
      <rect x="{x + cw - 66}" y="{y + 13}" width="50" height="16" rx="8" fill="none" stroke="{t['border']}" stroke-width="1"/>
      <text class="mono" x="{x + cw - 41}" y="{y + 24.5}" text-anchor="middle" font-size="9" fill="{t['muted']}">{html.escape(vis)}</text>
      {ls}
      <circle cx="{x + 21}" cy="{y + 84}" r="4" fill="{dot_col}"/>
      <text class="mono" x="{x + 31}" y="{y + 88}" font-size="10" fill="{t['dim']}">{lang}</text>
    </g>"""
        )

    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  {section_header(20, 26, "projects", "gh repo list --featured", t, w)}
  {''.join(card_svgs)}
"""
    return svg_wrap(w, h, body)


def build_footer(t: dict) -> str:
    w, h = 920, 48
    body = f"""
  <rect width="{w}" height="{h}" fill="{t['bg']}"/>
  <line x1="20" y1="8" x2="900" y2="8" stroke="{t['rule']}" stroke-width="1"/>
  <rect x="20" y="24" width="8" height="8" rx="1.5" fill="{t['accent']}"/>
  <text class="mono" x="36" y="32" font-size="11.5" font-weight="700" fill="{t['text']}">git push origin main</text>
  <text class="mono" x="900" y="32" text-anchor="end" font-size="10.5" fill="{t['dim']}">Everything up-to-date · notes from an ongoing build</text>
"""
    return svg_wrap(w, h, body)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    data = fetch_github_data()
    print(f"Generating seamless pixel-terminal SVGs (live={data['live']})...")

    for mode, theme in THEMES.items():
        (ASSETS / f"hero-{mode}.svg").write_text(build_hero(mode, theme), encoding="utf-8")
        (ASSETS / f"about-{mode}.svg").write_text(build_about(theme), encoding="utf-8")
        (ASSETS / f"stack-{mode}.svg").write_text(build_stack(theme), encoding="utf-8")
        (ASSETS / f"stats-{mode}.svg").write_text(build_stats_and_langs(theme, data), encoding="utf-8")
        (ASSETS / f"streak-{mode}.svg").write_text(build_streak(theme, data), encoding="utf-8")
        (ASSETS / f"projects-{mode}.svg").write_text(build_projects(theme), encoding="utf-8")
        (ASSETS / f"footer-{mode}.svg").write_text(build_footer(theme), encoding="utf-8")

    print("Done! Generated 14 seamless animated SVGs in assets/.")


if __name__ == "__main__":
    main()
