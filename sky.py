"""Зоряне небо під сайтом: зорі, скупчення, туманності, Чумацький Шлях і сузір'я, що повільно рухаються.

Лише оформлення (до розрахунків карти не має стосунку): малюнки генеруються тут же з фіксованим «зерном»,
тож небо щоразу однакове. Для світлої теми — ранкове пастельне небо з фіолетовими й золотими зорями,
для темної — нічне. Усе рухається дуже повільно; з системним «зменшити рух» — нерухоме.

Шари (позаду всього вмісту, не перехоплюють кліків):
  .stApp                         — тло: градієнт неба;
  .stApp::before                 — дрібні й середні зорі, плитки, що безшовно дрейфують по діагоналі;
  .stApp::after                  — туманності, Чумацький Шлях і сузір'я, ледь помітно «дихають»;
  [stAppViewContainer]::before   — яскраві зорі зі скупченнями, що мерехтять.
"""
import base64
import math
import random

TILE, BIG_TILE = 360, 720            # розміри плиток зір (менша вкладається в більшу — дрейф безшовний)
SKY_W, SKY_H = 1600, 1000            # полотно сузір'їв

# Стилізовані обриси відомих сузір'їв (декоративні, не астрономічні координати): точки 0–100 і з'єднання.
CONSTELLATIONS = {
    "Велика Ведмедиця": ([(0, 12), (14, 8), (26, 14), (38, 18), (42, 32), (60, 34), (62, 18)],
                         [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 3)]),
    "Кассіопея": ([(0, 10), (12, 26), (24, 14), (36, 28), (50, 12)], [(0, 1), (1, 2), (2, 3), (3, 4)]),
    "Оріон": ([(10, 0), (34, 4), (16, 26), (22, 28), (28, 30), (8, 54), (36, 56), (22, -10)],
              [(0, 7), (7, 1), (0, 2), (1, 4), (2, 3), (3, 4), (2, 5), (4, 6)]),
    "Лебідь": ([(30, 0), (30, 20), (30, 44), (30, 62), (6, 16), (54, 22)],
               [(0, 1), (1, 2), (2, 3), (4, 1), (1, 5)]),
    "Ліра": ([(10, 0), (14, 14), (26, 16), (22, 32), (10, 30)], [(0, 1), (1, 2), (2, 3), (3, 4), (4, 1)]),
    "Лев": ([(0, 30), (10, 20), (18, 8), (30, 4), (40, 12), (44, 26), (64, 34), (88, 30), (66, 46)],
            [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 5)]),
}
PLACES = {"Велика Ведмедиця": (120, 110, 3.2), "Кассіопея": (1180, 80, 3.0), "Оріон": (260, 560, 3.4),
          "Лебідь": (1320, 470, 3.2), "Ліра": (820, 260, 2.6), "Лев": (720, 720, 3.0)}
PLEIADES = [(0, 0), (8, -4), (15, 2), (6, 9), (20, 10), (12, 15), (-4, 12)]   # скупчення «Стожари»

PALETTE = {
    "light": {
        "sky": "#f3ede2",
        "stars": ["#9a4a1c", "#b0703c", "#7a6650", "#c08a3e"], "small_op": (0.18, 0.4), "big_op": (0.3, 0.55),
        "line": "#9a4a1c", "line_op": 0.14, "node": "#9a4a1c", "glow": "#c08a3e",
        "nebulae": ["rgba(230,214,190,.45)", "rgba(236,220,198,.35)", "rgba(226,206,180,.35)",
                    "rgba(232,218,196,.3)"],
        "milky": "rgba(255,250,240,.35)",
    },
    "dark": {
        "sky": "#161b22",
        "stars": ["#ffffff", "#dfe6ee", "#cfe0ff", "#f2d79b"], "small_op": (0.25, 0.6), "big_op": (0.45, 0.85),
        "line": "#f2b84b", "line_op": 0.14, "node": "#e8ecf2", "glow": "#f2b84b",
        "nebulae": ["rgba(40,52,70,.35)", "rgba(60,48,30,.18)", "rgba(30,50,60,.2)",
                    "rgba(36,44,60,.25)"],
        "milky": "rgba(200,210,230,.04)",
    },
}


def _data_uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def _star(x, y, r, color, opacity, tile):
    """Кружечок-зоря; біля краю плитки — ще й копія з протилежного боку, щоб шов не було видно."""
    out = []
    for dx in (0, -tile, tile):
        for dy in (0, -tile, tile):
            cx, cy = x + dx, y + dy
            if -r <= cx <= tile + r and -r <= cy <= tile + r:
                out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.2f}" fill="{color}" '
                           f'fill-opacity="{opacity:.2f}"/>')
    return "".join(out)


def _sparkle(x, y, r, color, opacity):
    """Чотирипроменева «іскра» — для найяскравіших зір."""
    s = r * 3.2
    return (f'<path d="M{x:.1f} {y - s:.1f}Q{x:.1f} {y:.1f} {x + s:.1f} {y:.1f}Q{x:.1f} {y:.1f} {x:.1f} {y + s:.1f}'
            f'Q{x:.1f} {y:.1f} {x - s:.1f} {y:.1f}Q{x:.1f} {y:.1f} {x:.1f} {y - s:.1f}Z" fill="{color}" '
            f'fill-opacity="{opacity:.2f}"/>')


def small_stars(theme, seed=7):
    p, rnd = PALETTE[theme], random.Random(seed)
    body = "".join(_star(rnd.uniform(0, TILE), rnd.uniform(0, TILE), rnd.choice((0.45, 0.6, 0.75, 0.9, 1.1)),
                         rnd.choice(p["stars"]), rnd.uniform(*p["small_op"]), TILE) for _ in range(110))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{TILE}" height="{TILE}">{body}</svg>'


def big_stars(theme, seed=11):
    """Яскраві зорі, «іскри» й скупчення — плитка BIG_TILE."""
    p, rnd = PALETTE[theme], random.Random(seed)
    parts = []
    for _ in range(26):
        x, y = rnd.uniform(0, BIG_TILE), rnd.uniform(0, BIG_TILE)
        parts.append(_star(x, y, rnd.uniform(1.2, 1.9), rnd.choice(p["stars"]), rnd.uniform(*p["big_op"]),
                           BIG_TILE))
    for _ in range(7):
        x, y = rnd.uniform(30, BIG_TILE - 30), rnd.uniform(30, BIG_TILE - 30)
        parts.append(_sparkle(x, y, rnd.uniform(1.6, 2.4), p["glow"], rnd.uniform(*p["big_op"])))
    for _ in range(3):                                  # скупчення: густа хмарка дрібних зір
        cx, cy = rnd.uniform(80, BIG_TILE - 80), rnd.uniform(80, BIG_TILE - 80)
        for _ in range(34):
            a, d = rnd.uniform(0, 2 * math.pi), abs(rnd.gauss(0, 18))
            parts.append(_star(cx + d * math.cos(a), cy + d * math.sin(a), rnd.uniform(0.35, 0.9),
                               rnd.choice(p["stars"]), rnd.uniform(*p["small_op"]), BIG_TILE))
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{BIG_TILE}" height="{BIG_TILE}">{"".join(parts)}</svg>'


def constellations(theme):
    p = PALETTE[theme]
    parts = []
    for name, (points, edges) in CONSTELLATIONS.items():
        ox, oy, k = PLACES[name]
        pts = [(ox + x * k, oy + y * k) for x, y in points]
        for a, b in edges:
            parts.append(f'<line x1="{pts[a][0]:.1f}" y1="{pts[a][1]:.1f}" x2="{pts[b][0]:.1f}" y2="{pts[b][1]:.1f}" '
                         f'stroke="{p["line"]}" stroke-opacity="{p["line_op"]}" stroke-width="1" '
                         f'stroke-linecap="round"/>')
        for x, y in pts:
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.1" fill="{p["node"]}" fill-opacity=".75"/>'
                         f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5" fill="{p["node"]}" fill-opacity=".12"/>')
    ox, oy = 1010, 140                                  # Стожари
    for x, y in PLEIADES:
        parts.append(f'<circle cx="{ox + x * 1.6:.1f}" cy="{oy + y * 1.6:.1f}" r="1.7" fill="{p["node"]}" '
                     f'fill-opacity=".8"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{SKY_W}" height="{SKY_H}">'
            f'{"".join(parts)}</svg>')


def sky_css(theme):
    """CSS шарів неба для теми. Вміст сайту — над небом; шари не перехоплюють кліків."""
    p = PALETTE[theme]
    n = p["nebulae"]
    nebulae = (f"radial-gradient(38% 30% at 14% 22%, {n[0]}, transparent 70%),"
               f"radial-gradient(30% 26% at 86% 18%, {n[1]}, transparent 70%),"
               f"radial-gradient(34% 30% at 78% 78%, {n[2]}, transparent 70%),"
               f"radial-gradient(28% 24% at 22% 82%, {n[3]}, transparent 70%),"
               f"linear-gradient(122deg, transparent 30%, {p['milky']} 46%, transparent 62%)")
    return f"""
.stApp {{ background: {p["sky"]} fixed; }}
.stApp::before, .stApp::after, [data-testid="stAppViewContainer"]::before {{
  content: ""; position: fixed; pointer-events: none; will-change: transform; }}
.stApp::before {{ top: 0; left: 0; width: calc(100% + {BIG_TILE}px); height: calc(100% + {BIG_TILE}px); z-index: 0;
  background-image: url("{_data_uri(small_stars(theme))}"); background-size: {TILE}px {TILE}px;
  animation: ncSkyDrift 420s linear infinite; }}
.stApp::after {{ inset: -6%; z-index: 0;
  background-image: url("{_data_uri(constellations(theme))}"), {nebulae};
  background-size: {SKY_W}px {SKY_H}px, 100% 100%, 100% 100%, 100% 100%, 100% 100%, 100% 100%;
  animation: ncSkyBreathe 90s ease-in-out infinite alternate; }}
[data-testid="stAppViewContainer"] {{ z-index: 1; background: transparent; }}
[data-testid="stAppViewContainer"]::before {{ top: 0; left: 0; width: calc(100% + {BIG_TILE}px);
  height: calc(100% + {BIG_TILE}px); z-index: -1;
  background-image: url("{_data_uri(big_stars(theme))}"); background-size: {BIG_TILE}px {BIG_TILE}px;
  animation: ncSkyDrift 300s linear infinite, ncSkyTwinkle 6s ease-in-out infinite alternate; }}
@keyframes ncSkyDrift {{ to {{ transform: translate3d(-{BIG_TILE}px, -{BIG_TILE}px, 0); }} }}
@keyframes ncSkyBreathe {{ from {{ transform: translate3d(0, 0, 0) scale(1); }}
  to {{ transform: translate3d(-30px, -18px, 0) scale(1.04); }} }}
@keyframes ncSkyTwinkle {{ from {{ opacity: 1; }} to {{ opacity: .55; }} }}
@media (prefers-reduced-motion: reduce) {{
  .stApp::before, .stApp::after, [data-testid="stAppViewContainer"]::before {{ animation: none !important; }}
}}
"""
