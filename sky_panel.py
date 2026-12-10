"""Оформлення бічної панелі «Небо сьогодні» (01.12.2026): арка-«вікно обсерваторії» вгорі й значки карток.

Лише вигляд. Положення Сонця й Місяця дає бібліотека (sky_today.sky); тут вони тільки наносяться на кільце
зодіаку, а форма Місяця береться з різниці їхніх довгот. Малюнок — <img> (st.html вирізає SVG).
"""
import base64
import html
import math
import random

import glyphs
from site_theme import var

SYMBOLS = "Segoe UI Symbol, Noto Sans Symbols 2, sans-serif"
WEEKDAYS = ["понеділок", "вівторок", "середа", "четвер", "п’ятниця", "субота", "неділя"]


def _uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode("utf-8")).decode("ascii")


def ring_point(lon, r, c=120):
    """Точка на кільці: 0° Овна ліворуч, далі проти годинникової стрілки (як у колі карти)."""
    a = math.radians(180 + lon)
    return round(c + r * math.cos(a), 2), round(c - r * math.sin(a), 2)


def lit_path(angle, r):
    """Освітлена частина Місяця (центр 0,0). angle — довгота Місяця мінус довгота Сонця: до 180° Місяць росте
    й світиться праворуч (як його видно з Північної півкулі), після 180° — ліворуч."""
    angle %= 360
    right = angle < 180
    k = math.cos(math.radians(angle))              # 1 — молодик, 0 — чверть, −1 — повня
    outer = 1 if right else 0
    inner = outer if k < 0 else 1 - outer          # межа світла: більше половини диска чи серп
    return f"M0 {-r}A{r} {r} 0 0 {outer} 0 {r}A{abs(k) * r:.2f} {r} 0 0 {inner} 0 {-r}Z"


def dial_svg(sun_lon, moon_lon):
    """Кільце зодіаку з позначками Сонця й Місяця; у центрі — Місяць у його сьогоднішній фазі."""
    gold, pearl, line = "#f4c873", "#f6eedc", "#e9d6b0"
    p = [f'<circle cx="120" cy="120" r="{r}" fill="none" stroke="{line}" stroke-width="{w}" stroke-opacity="{o}"/>'
         for r, w, o in ((116, 1.2, .75), (90, .8, .55), (62, .6, .3))]
    for i in range(72):                                              # поділки «приладу» через 5°
        (x1, y1), (x2, y2) = ring_point(i * 5, 116), ring_point(i * 5, 90 if i % 6 == 0 else 112.5)
        p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{line}" stroke-width=".7" '
                 f'stroke-opacity=".6"/>')
    for i, sign in enumerate(glyphs.SIGN.values()):
        x, y = ring_point(i * 30 + 15, 102)
        p.append(f'<text x="{x}" y="{y + 5:.1f}" text-anchor="middle" font-size="14" fill="{line}" '
                 f'font-family="{SYMBOLS}">{glyphs.g(sign)}</text>')
    for lon, color in ((sun_lon, gold), (moon_lon, pearl)):          # промінь від центру до позначки
        (x1, y1), (x2, y2) = ring_point(lon, 54), ring_point(lon, 70)
        p.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="1" '
                 f'stroke-dasharray="2 3" stroke-opacity=".8"/>')
    x, y = ring_point(sun_lon, 77)
    rays = "".join(f'<line x1="0" y1="-8" x2="0" y2="-11" transform="rotate({k * 45})"/>' for k in range(8))
    p.append(f'<g id="sun" transform="translate({x} {y})" stroke="{gold}" stroke-width="1.5" '
             f'stroke-linecap="round"><circle r="5" fill="{gold}"/><g class="pulse">{rays}</g></g>')
    x, y = ring_point(moon_lon, 77)
    p.append(f'<g id="moon" transform="translate({x} {y})"><circle class="pulse" r="9" fill="none" '
             f'stroke="{pearl}" stroke-width="1"/><circle r="5" fill="{pearl}"/></g>')
    craters = "".join(f'<circle cx="{a}" cy="{b}" r="{r}"/>' for a, b, r in
                      ((-14, -16, 9), (12, -20, 6), (16, 4, 10), (-18, 12, 7), (2, 22, 8), (-2, -2, 4),
                       (25, -10, 3)))
    p.append(f'<circle class="glow" cx="120" cy="120" r="60" fill="url(#halo)"/>'
             f'<g transform="translate(120 120)"><circle r="40" fill="#343a52"/>'
             f'<g fill="#272c42" fill-opacity=".7">{craters}</g>'
             f'<g clip-path="url(#lit)"><circle r="40" fill="url(#body)"/>'
             f'<g fill="#b59f78" fill-opacity=".38">{craters}</g></g>'
             f'<circle r="40" fill="none" stroke="{pearl}" stroke-opacity=".35" stroke-width=".8"/></g>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 240"><defs>'
            '<radialGradient id="halo"><stop offset=".6" stop-color="#f9e7bd" stop-opacity=".5"/>'
            '<stop offset="1" stop-color="#f9e7bd" stop-opacity="0"/></radialGradient>'
            '<radialGradient id="body" cx=".4" cy=".35"><stop offset="0" stop-color="#fffaf0"/>'
            '<stop offset="1" stop-color="#e3cfa4"/></radialGradient>'
            f'<clipPath id="lit"><path d="{lit_path(moon_lon - sun_lon, 40)}"/></clipPath></defs>'
            '<style>.glow{animation:g 7s ease-in-out infinite}.pulse{animation:p 4s ease-in-out infinite}'
            '@keyframes g{50%{opacity:.45}}@keyframes p{50%{opacity:.35}}'
            '@media (prefers-reduced-motion:reduce){.glow,.pulse{animation:none}}</style>'
            + "".join(p) + "</svg>")


def stars_svg():
    """Зорі у «вікні» й падаюча зірка раз на 16 секунд. Зерно фіксоване: небо щоразу те саме."""
    rnd = random.Random(12)
    p = []
    for i in range(70):
        cls = f' class="t" style="animation-delay:-{rnd.uniform(0, 5):.1f}s"' if i % 4 == 0 else ""
        p.append(f'<circle{cls} cx="{rnd.uniform(4, 256):.1f}" cy="{rnd.uniform(4, 190):.1f}" '
                 f'r="{rnd.choice((.6, .8, 1.1, 1.5))}" fill="#fff3d6" fill-opacity="{rnd.uniform(.45, .95):.2f}"/>')
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 300" preserveAspectRatio="xMidYMin slice">'
            '<style>.t{animation:t 5s ease-in-out infinite}.f{opacity:0;animation:f 16s linear 3s infinite}'
            '@keyframes t{50%{opacity:.2}}'
            '@keyframes f{0%{opacity:0;transform:translate(0,0)}1%{opacity:1}'
            '5%{opacity:0;transform:translate(-95px,60px)}100%{opacity:0;transform:translate(-95px,60px)}}'
            '@media (prefers-reduced-motion:reduce){.t,.f{animation:none}}</style>' + "".join(p) +
            '<line class="f" x1="225" y1="62" x2="247" y2="48" stroke="#fff3d6" stroke-width="1.4" '
            'stroke-linecap="round"/></svg>')


def hero_html(sky, weekday, date_text, phase, moon_text, sun_text):
    """Арка вгорі панелі: зорі, кільце з Місяцем, дата, фаза, знаки Місяця й Сонця."""
    e = html.escape
    alt = f"{phase}. Місяць {moon_text}, Сонце {sun_text}"
    return ('<div class="nc-dome">'
            f'<img class="nc-dome-stars" src="{_uri(stars_svg())}" alt="">'
            f'<img class="nc-dome-dial" src="{_uri(dial_svg(sky["sun_lon"], sky["moon_lon"]))}" alt="{e(alt)}">'
            f'<div class="nc-dome-text"><div class="nc-dome-day">{e(weekday)}</div>'
            f'<div class="nc-dome-date">{e(date_text)}</div><div class="nc-dome-phase">{e(phase)}</div>'
            f'<div class="nc-dome-signs"><span><i class="nc-dot-moon"></i>Місяць {e(moon_text)}</span>'
            f'<span><i class="nc-dot-sun"></i>Сонце {e(sun_text)}</span></div></div></div>')


# Лінійні значки карток: колір дає тема (маска), тому один малюнок підходить для світлої й темної.
ICONS = {
    "sky": '<path d="M11 4l1.800 6.200L19 12l-6.200 1.800L11 20l-1.800-6.200L3 12l6.200-1.800z"/><path d="M19 3v4M17 5h4"/>',
    "day": '<circle cx="12" cy="12" r="4"/><path d="M12 2.500v3M12 18.500v3M2.500 12h3M18.500 12h3M5.300 5.300l2.100 2.100'
           'M16.600 16.600l2.100 2.100M18.700 5.300l-2.100 2.100M7.400 16.600l-2.100 2.100"/>',
    "moon": '<path d="M20 14.500A8.500 8.500 0 1 1 9.500 4a7 7 0 0 0 10.500 10.500z"/>',
    "retro": '<path d="M4 5v5h5"/><path d="M4.600 10A8 8 0 1 1 4 13.500"/><circle cx="12" cy="12" r="1.600"/>',
}


def _icon_css():
    out = []
    for name, body in ICONS.items():
        uri = _uri('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="#000" '
                   f'stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">{body}</svg>')
        out.append(f'.nc-ico-{name}::before {{ -webkit-mask-image: url("{uri}"); mask-image: url("{uri}"); }}')
    return "\n".join(out)


_PATTERN = _uri('<svg xmlns="http://www.w3.org/2000/svg" width="240" height="320"><g fill="#b98a4e" '
                'stroke="#b98a4e" stroke-opacity=".28" fill-opacity=".5" stroke-width=".8">'
                '<path d="M30 60L70 40 108 66 150 52M170 210l26 34-40 30" fill="none"/>'
                + "".join(f'<circle cx="{x}" cy="{y}" r="{r}" stroke="none"/>' for x, y, r in
                          ((30, 60, 2), (70, 40, 1.6), (108, 66, 2), (150, 52, 1.6), (170, 210, 1.6),
                           (196, 244, 2), (156, 274, 1.6), (210, 110, 1), (50, 150, 1), (90, 290, 1.2),
                           (20, 230, 1), (130, 170, 1)))
                + '</g></svg>')

PANEL_CSS = f"""<style>
/* панель: ледь помітні сузір'я на тлі */
[data-testid="stSidebar"] {{ background-image: url("{_PATTERN}"); }}
/* смуга зі стрілкою не займає місця: стрілка — кругла кнопка в кутку біля арки, лишається на екрані */
[data-testid="stSidebarHeader"] {{ height: 0 !important; min-height: 0 !important; margin: 0 !important;
  padding: 0 !important; background: none; box-shadow: none; overflow: visible; }}
[data-testid="stSidebarCollapseButton"] {{ position: absolute; top: .55rem; right: 0; }}
[data-testid="stSidebarCollapseButton"] button {{ width: 2.1rem; height: 2.1rem; border-radius: 50%;
  background: {var("card")} !important; border: 1px solid {var("soft-line")} !important;
  box-shadow: 0 2px 8px rgba(0,0,0,.14); display: flex; align-items: center; justify-content: center; }}
[data-testid="stSidebarCollapseButton"] button:hover {{ border-color: {var("accent")} !important; }}
[data-testid="stSidebarUserContent"] {{ padding-top: .9rem !important; }}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {{ background: {var("sidebar")}; }}
/* «вікно обсерваторії» (09.12.2026, правка користувачки: компактніше, не арка, а прямокутник із заокругленими
   кутами): ліворуч кільце зодіаку з Місяцем, праворуч дата, фаза й знаки */
.nc-dome {{ position: relative; overflow: hidden; max-width: 300px; margin: 1.9rem auto .8rem; padding: 10px 12px;
  display: flex; align-items: center; gap: 12px; text-align: left; color: #fdf4e1; border-radius: 18px;
  background: linear-gradient(135deg, #12182b 0%, #24284a 42%, #51324a 76%, #8a4630 100%);
  border: 1px solid #c79a55; outline: 1px solid rgba(199,154,85,.45); outline-offset: 3px;
  box-shadow: 0 8px 22px rgba(40,24,16,.26), inset 0 0 34px rgba(0,0,0,.35); }}
.nc-dome-stars {{ position: absolute; inset: 0; width: 100% !important; height: 100% !important;
  max-width: none !important; object-fit: cover; pointer-events: none; }}
.nc-dome-dial {{ position: relative; display: block; flex: 0 0 106px; width: 106px !important; margin: 0; }}
.nc-dome-text {{ position: relative; min-width: 0; text-shadow: 0 1px 4px rgba(0,0,0,.55); }}
.nc-dome-day {{ font-family: 'IBM Plex Mono', ui-monospace, Consolas, monospace; font-size: .64rem;
  letter-spacing: .18em; text-transform: uppercase; color: #f7d690; }}
.nc-dome-date {{ font-size: 1.22rem; font-weight: 600; line-height: 1.2; }}
.nc-dome-phase {{ font-size: .88rem; color: #fbe6bb; }}
.nc-dome-signs {{ display: flex; flex-direction: column; gap: 0; margin-top: .25rem; font-size: .76rem; }}
.nc-dome-signs span {{ white-space: nowrap; }}
.nc-dome-signs i {{ display: inline-block; width: .5rem; height: .5rem; border-radius: 50%; margin-right: .35rem; }}
.nc-dot-moon {{ background: #f6eedc; }}
.nc-dot-sun {{ background: #f4c873; }}
/* картки: значок у колі, назва, підпис */
.nc-sky-block {{ transition: border-color .2s, box-shadow .2s; }}
.nc-sky-block:hover, .nc-sky-block[open] {{ border-color: {var("soft-line")}; box-shadow: 0 4px 14px rgba(0,0,0,.09); }}
.nc-sky-block > summary {{ gap: .65rem; padding: .6rem .75rem; }}
.nc-sky-block > summary:focus-visible {{ outline: 2px solid {var("accent")}; outline-offset: -2px; }}
.nc-sky-ico {{ flex: 0 0 2.1rem; height: 2.1rem; border-radius: 50%; display: grid; place-items: center;
  background: {var("soft")}; border: 1px solid {var("soft-line")}; transition: background .2s; }}
.nc-sky-ico::before {{ content: ""; width: 1.2rem; height: 1.2rem; background: {var("accent")};
  -webkit-mask-size: contain; mask-size: contain; -webkit-mask-repeat: no-repeat; mask-repeat: no-repeat;
  transition: background .2s; }}
.nc-sky-block[open] .nc-sky-ico {{ background: {var("accent")}; border-color: {var("accent")}; }}
.nc-sky-block[open] .nc-sky-ico::before {{ background: {var("card")}; }}
{_icon_css()}
.nc-sky-head {{ flex: 1; min-width: 0; line-height: 1.25; }}
.nc-sky-sub {{ display: block; margin-top: .1rem; font-size: .77rem; font-weight: 400; color: {var("muted")}; }}
/* календарі — рядки з тонкою лінією, думка дня — цитата */
.nc-sky-moon p + p:not(.nc-sky-note), .nc-sky-retro p + p:not(.nc-sky-note) {{
  border-top: 1px dashed {var("line")}; padding-top: .45rem; }}
.nc-sky-thought p {{ font-size: 1.02rem; font-style: italic; color: {var("ink")};
  border-left: 3px solid {var("accent")}; padding-left: .75rem; margin: .7rem 0; }}
.nc-sky-end {{ display: flex; align-items: center; gap: .7rem; margin: .5rem 0 0; color: {var("accent")}; }}
.nc-sky-end::before, .nc-sky-end::after {{ content: ""; flex: 1; height: 1px; background: {var("soft-line")}; }}
@media (prefers-reduced-motion: reduce) {{ .nc-sky-block, .nc-sky-ico, .nc-sky-ico::before {{ transition: none; }} }}
</style>"""

# Темна тема: небо арки глибше, захід — бурштиновий.
PANEL_DARK_CSS = """<style>
.nc-dome { background: linear-gradient(135deg, #080c14 0%, #131c30 42%, #2c2b3c 74%, #5f4426 100%);
  border-color: #a37f3f; outline-color: rgba(240,185,85,.28); box-shadow: 0 10px 26px rgba(0,0,0,.5),
  inset 0 0 40px rgba(0,0,0,.4); }
</style>"""
