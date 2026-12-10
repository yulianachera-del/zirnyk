"""Астрологічні значки (☉ ♄ ♈ …) біля назв у заголовках. Лише оформлення: на розрахунок і тексти не впливає.

Після кожного значка стоїть невидимий символ U+FE0E: він просить Windows малювати знак як шрифтовий символ,
а не як кольоровий емодзі.
"""
import html
import re

import natal_core as nc

TEXT = "︎"
PLANET = {"Sun": "☉", "Moon": "☽", "Mercury": "☿", "Venus": "♀", "Mars": "♂", "Jupiter": "♃", "Saturn": "♄",
          "Uranus": "♅", "Neptune": "♆", "Pluto": "♇", "Mean_North_Lunar_Node": "☊", "Chiron": "⚷",
          "Mean_Lilith": "⚸"}
SIGN = {"Ari": "♈", "Tau": "♉", "Gem": "♊", "Can": "♋", "Leo": "♌", "Vir": "♍", "Lib": "♎", "Sco": "♏",
        "Sag": "♐", "Cap": "♑", "Aqu": "♒", "Pis": "♓"}
ASPECT = {"conjunction": "☌", "sextile": "⚹", "square": "□", "trine": "△", "opposition": "☍"}

# Назви знаків у тих формах, що трапляються в заголовках: «Скорпіон», «у Скорпіоні», «Скорпіона».
SIGN_FORMS = {
    "Ari": ["Овен", "Овні", "Овна"], "Tau": ["Телець", "Тельці", "Тельця"],
    "Gem": ["Близнюки", "Близнюках", "Близнюків"], "Can": ["Рак", "Раку", "Рака"],
    "Leo": ["Лев", "Леві", "Лева"], "Vir": ["Діва", "Діві", "Діви"], "Lib": ["Терези", "Терезах", "Терезів"],
    "Sco": ["Скорпіон", "Скорпіоні", "Скорпіона"], "Sag": ["Стрілець", "Стрільці", "Стрільця"],
    "Cap": ["Козеріг", "Козерозі", "Козерога"], "Aqu": ["Водолій", "Водолії", "Водолія"],
    "Pis": ["Риби", "Рибах", "Риб"],
}

_LETTER = "А-Яа-яІіЇїЄєҐґ'ʼA-Za-z"
_WORDS = {nc.PLANET_UK[p]: g for p, g in PLANET.items()}
_WORDS.update({form: SIGN[s] for s, forms in SIGN_FORMS.items() for form in forms})
_PATTERN = re.compile(rf"(?<![{_LETTER}])(" + "|".join(sorted(map(re.escape, _WORDS), key=len, reverse=True))
                      + rf")(?![{_LETTER}])")
_GLYPHS = set(PLANET.values()) | set(SIGN.values())


def g(symbol):
    return symbol + TEXT


def planet(key):
    """Значок планети або порожній рядок (в Асцендента й MC значка немає — вони підписані назвою)."""
    return g(PLANET[key]) if key in PLANET else ""


def decorate(title):
    """«Сонце у Близнюках, 8-й дім» → «☉︎ Сонце у ♊︎ Близнюках, 8-й дім»."""
    return _PATTERN.sub(lambda m: f"{g(_WORDS[m.group(1)])} {m.group(1)}", title)


def decorate_html(title):
    """Те саме для HTML: значок у власному <span>, щоб узяти для нього символьний шрифт."""
    return _PATTERN.sub(lambda m: f'<span class="glyph">{g(_WORDS[m.group(1)])}</span> {m.group(1)}',
                        html.escape(title))


def plain(text):
    """Прибирає значки — щоб порівнювати оформлений заголовок з початковим."""
    for glyph in _GLYPHS:
        text = text.replace(g(glyph) + " ", "")
    return text
