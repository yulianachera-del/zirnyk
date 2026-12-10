"""Колесо карти в кольорах сайту.

Kerykeion малює колесо з кольорами, заданими змінними CSS. Тема «site» — це вбудована «classic»,
поверх якої додаємо власні значення змінних: м'які тони стихій, фіолетові лінії й підписи, а кольори
аспектів — ті самі, що на таймлайні транзитів (з'єднання, гармонійні, напружені). На розрахунок не впливає.
"""
import re

THEMES = {"site": "Кольори сайту", "classic": "Класична", "dark": "Темна", "black-and-white": "Чорно-біла"}

FIRE, EARTH, AIR, WATER = ("#f3cbb8", "#b8603f"), ("#ddd1b6", "#836c4a"), ("#cfdcee", "#4f74a3"), ("#bfdad4", "#3f7f78")
ELEMENTS = [FIRE, EARTH, AIR, WATER]          # Овен — вогонь, Телець — земля, Близнюки — повітря, Рак — вода…
CONJ, SOFT, HARD = "#7b5ea7", "#2a9d8f", "#d1495b"

VARIABLES = {
    "--kerykeion-chart-color-paper-0": "#2b2f3a",
    "--kerykeion-chart-color-paper-1": "#ffffff",
    "--kerykeion-color-base-200": "#f6f2fb",
    "--kerykeion-color-base-300": "#ebe4f4",
    "--kerykeion-modern-planet-ring": "#fbfaf7",
    "--kerykeion-modern-planet-ring-outer": "#f5f1fa",
    "--kerykeion-modern-house-ring": "#f1e5d3",
    "--kerykeion-modern-stroke": "#ddd3ec",
    "--kerykeion-modern-cusp": "#8c7fb0",
    "--kerykeion-modern-cusp-dim": "#d9d0ea",
    "--kerykeion-modern-cusp-dim-outer": "#d3c9e6",
    "--kerykeion-chart-color-zodiac-radix-ring-0": "#b9add6",
    "--kerykeion-chart-color-zodiac-radix-ring-1": "#b9add6",
    "--kerykeion-chart-color-zodiac-radix-ring-2": "#b9add6",
    "--kerykeion-chart-color-zodiac-transit-ring-0": "#9cc8c1",
    "--kerykeion-chart-color-zodiac-transit-ring-1": "#9cc8c1",
    "--kerykeion-chart-color-zodiac-transit-ring-2": "#9cc8c1",
    "--kerykeion-chart-color-zodiac-transit-ring-3": "#9cc8c1",
    "--kerykeion-chart-color-houses-radix-line": "#a397c6",
    "--kerykeion-chart-color-houses-transit-line": SOFT,
    "--kerykeion-chart-color-house-number": "#8a3f16",
    "--kerykeion-chart-color-first-house": "#8a3f16",
    "--kerykeion-chart-color-tenth-house": "#8a3f7a",
    "--kerykeion-chart-color-seventh-house": "#4f74a3",
    "--kerykeion-chart-color-fourth-house": "#3f3f55",
    "--kerykeion-chart-color-conjunction": CONJ,
    "--kerykeion-chart-color-trine": SOFT, "--kerykeion-chart-color-sextile": SOFT,
    "--kerykeion-chart-color-square": HARD, "--kerykeion-chart-color-opposition": HARD,
    "--kerykeion-chart-color-fire-percentage": FIRE[1], "--kerykeion-chart-color-earth-percentage": EARTH[1],
    "--kerykeion-chart-color-air-percentage": AIR[1], "--kerykeion-chart-color-water-percentage": WATER[1],
    "--kerykeion-chart-color-cardinal-percentage": "#8a3f16", "--kerykeion-chart-color-fixed-percentage": "#4f74a3",
    "--kerykeion-chart-color-mutable-percentage": "#3f7f78",
}
for i in range(12):
    soft, deep = ELEMENTS[i % 4]
    VARIABLES[f"--kerykeion-modern-zodiac-bg-{i}"] = soft
    VARIABLES[f"--kerykeion-chart-color-zodiac-bg-{i}"] = soft
    VARIABLES[f"--kerykeion-chart-color-zodiac-icon-{i}"] = deep

OVERRIDE = "<style>:root{" + "".join(f"{k}:{v};" for k, v in VARIABLES.items()) + "}</style>"


def drawer_theme(theme):
    """Тема для бібліотеки: «site» малюється як «classic», а кольори потім замінюються."""
    return "classic" if theme == "site" else theme


def apply(svg, theme):
    """Для теми «site» додає наші значення змінних одразу після стилів бібліотеки (пізніші — перемагають)."""
    if theme != "site":
        return svg
    match = re.search(r"</style>", svg)
    if not match:
        return svg
    return svg[:match.end()] + OVERRIDE + svg[match.end():]
