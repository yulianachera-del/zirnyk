"""«Доми вашої карти»: для кожного з 12 домів — опис, знак на куспіді, планети в домі й управитель дому.

Усі дані беруться з порахованої бібліотекою карти: знак куспіда — з об'єкта дому, дім планети — з самої планети.
Тексти — у texts_houses_chart.py.
"""
import natal_core as nc
import why as W
import interpret as it
from chart_base import RULER_MODERN, RULER_TRADITIONAL, NAME
from interpret_texts import (
    HOUSES_INTRO, HOUSES_LEVELS, HOUSE_ABOUT, HOUSE_ENTRY, CUSP_LINE, EMPTY_HOUSE, HOUSE_PLANETS_ONE,
    HOUSE_PLANETS_FEW, HOUSE_PLANETS_MANY, RULER_LINE, RULER_TRAD_LINE, RULER_TRAD_SAME, RULER_FALLBACK,
    RULER_IN_HOUSE, SIGN_STYLE, HOUSE_AREA, STRONG_ONE, STRONG_MANY, HOUSE_LIFE, PLANET_ADDS_FIRST,
    PLANET_ADDS_NEXT, PLANETS_SAME_SIGN, INTERCEPTED_LINE, INTERCEPTED_TWO,
)
from texts_detail import PLANET_GIFT
import texts_houses_art as HA
import texts_practice as PR

MANY_PLANETS = 3   # стільки планет у домі — «одна з найнасиченіших сфер» (як скупчення в «Основі карти»)

# Помітність дому: Сонце й Місяць — по 2 бали, інші планети — по 1, кутовий дім (1, 4, 7, 10) — ще 1 бал.
ANGULAR = {1, 4, 7, 10}
LUMINARIES = {"sun", "moon"}
STRONG_SCORE = 3   # від 3 балів — сильний дім (виділений заголовок); менше — звичайний


def cusp_sign(subject, house):
    return getattr(subject, f"{nc.HOUSE_ATTRS[house - 1]}_house").sign


def planets_in_house(subject, house):
    """Планети (з 10 основних), які бібліотека поставила в цей дім, у звичному порядку."""
    return [attr for attr in it.TEN if it._house_number(getattr(subject, attr)) == house]


def house_score(house, inside):
    return sum(2 if a in LUMINARIES else 1 for a in inside) + (1 if house in ANGULAR else 0)


def house_level(house, inside):
    return "strong" if house_score(house, inside) >= STRONG_SCORE else "normal"


def join_names(names):
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " і " + names[-1]


def ruler_text(house, ruler_house):
    texts = RULER_IN_HOUSE.get(house)
    if texts and ruler_house in texts:
        return texts[ruler_house]
    return RULER_FALLBACK.format(area=HOUSE_AREA[ruler_house])


def empty_house_text(subject, house):
    """Варіанти по черзі: перший порожній дім карти — перша фраза, другий — друга і т. д."""
    before = sum(1 for h in range(1, house) if not planets_in_house(subject, h))
    return EMPTY_HOUSE[before % len(EMPTY_HOUSE)]


def cusp_lon(subject, house):
    return getattr(subject, f"{nc.HOUSE_ATTRS[(house - 1) % 12]}_house").abs_pos


def intercepted_signs(subject, house):
    """Знаки, що цілком лежать усередині дому (між його куспідом і куспідом наступного) — з довгот бібліотеки."""
    start, end = cusp_lon(subject, house), cusp_lon(subject, house % 12 + 1)
    width = (end - start) % 360
    out = []
    for k in range(12):
        offset = (30 * k - start) % 360          # де починається знак k, рахуючи від куспіда
        if 0 < offset and offset + 30 < width:
            out.append(it.SIGN_ORDER[k])
    return sorted(out, key=lambda s: (it.SIGN_ORDER.index(s) * 30 - start) % 360)


def intercepted_text(subject, signs):
    """Речення про перехоплені знаки (один або два) та їхніх сучасних управителів."""
    info = []
    for sign in signs:
        ruler = RULER_MODERN[sign]
        r = getattr(subject, ruler)
        info.append(dict(sign=nc.SIGNS_UK[sign], style=SIGN_STYLE[sign], planet=NAME[ruler],
                         sign_loc=it.SIGN_LOC[r.sign], house=it._house_number(r)))
    if len(info) != 2:                # один знак; три й більше бувають лише на полярних широтах
        text = " ".join(INTERCEPTED_LINE.format(**x) for x in info)
    else:
        a, b = info
        text = INTERCEPTED_TWO.format(sign1=a["sign"], sign2=b["sign"], planet1=a["planet"], planet2=b["planet"],
                                      sign_loc1=a["sign_loc"], sign_loc2=b["sign_loc"], house1=a["house"],
                                      house2=b["house"])
    return it.euphony(text)


def planets_adds(subject, inside):
    """«Сонце в Близнюках приносить сюди волю…, Меркурій у Близнюках — думки й слова і …»."""
    signs = [getattr(subject, a).sign for a in inside]
    same = len(inside) > 1 and len(set(signs)) == 1     # усі в одному знаку — знак називаємо раз
    parts = []
    for i, attr in enumerate(inside):
        template = PLANET_ADDS_FIRST if i == 0 else PLANET_ADDS_NEXT
        part = template.format(planet=NAME[attr], sign_loc="" if same else it.SIGN_LOC[signs[i]],
                               gift=PLANET_GIFT[attr])
        parts.append(" ".join(part.split()))
    text = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", а " + parts[-1]
    lead = (PLANETS_SAME_SIGN[len(inside) == 2].format(sign_loc=it.SIGN_LOC[signs[0]]) + " ") if same else ""
    return it.euphony(lead + text + ".")


def _lower_first(text):
    return text[0].lower() + text[1:] if text else text


def first_sentence(text):
    """Перше речення загального опису дому — для режиму «Коротко»."""
    head = text.split(". ", 1)[0]
    return head if head.endswith(".") else head + "."


def empty_short(subject, house):
    before = sum(1 for h in range(1, house) if not planets_in_house(subject, h))
    return HA.EMPTY[before % len(HA.EMPTY)]


def house_item(subject, house):
    """Дім у практичній манері (29.11.2026): загальний опис — лише «Повністю» (у «Коротко» — одне речення),
    далі — про людину, і окремо «Що можна зробити:»."""
    sign = cusp_sign(subject, house)
    life, _, practical = HOUSE_LIFE[house][it.ELEMENT[sign]].partition(" Практично: ")
    full_intro = HOUSE_ABOUT[house] + " " + CUSP_LINE.format(sign=nc.SIGNS_UK[sign], entry=HOUSE_ENTRY[house],
                                                             style=SIGN_STYLE[sign])
    cusp = (HA.CUSP_DOT.format(sign=nc.SIGNS_UK[sign], life=life) if ":" in life
            else HA.CUSP.format(sign=nc.SIGNS_UK[sign], life=_lower_first(life)))
    intercepted = intercepted_signs(subject, house)
    if intercepted:
        cusp += " " + intercepted_text(subject, intercepted)
    paragraphs = [full_intro, first_sentence(HOUSE_ABOUT[house]), cusp]
    modes = ["full", "short", ""]
    steps = [(HA.STEP_CUSP.format(sign=nc.SIGNS_UK[sign]), _lower_first(practical.strip()))] if practical else []

    inside = planets_in_house(subject, house)
    if not inside:
        planets_par = empty_short(subject, house)
    else:
        if len(inside) == 1:
            a = inside[0]
            planets_par = HA.PLANETS_ONE.format(planet=NAME[a], loc=it.SIGN_LOC[getattr(subject, a).sign],
                                                gift=PLANET_GIFT[a])
        elif len(inside) >= MANY_PLANETS:
            planets_par = (HA.PLANETS_MANY.format(count=HA.PLANETS_COUNT.get(len(inside), f"{len(inside)} планет"))
                           + " " + planets_adds(subject, inside))
        else:
            adds = planets_adds(subject, inside)
            planets_par = (adds.replace("Обидві планети стоять", "Тут стоять дві планети, обидві", 1)
                           if adds.startswith("Обидві планети стоять") else HA.PLANETS_FEW + " " + adds)
        for attr in inside:
            if attr in PR.HOUSE_STEP:
                steps.append((HA.STEP_PLANET.format(planet=NAME[attr], house=house),
                              PR.HOUSE_STEP[attr][house] + "."))
    paragraphs.append(planets_par)
    modes.append("")

    modern, trad = RULER_MODERN[sign], RULER_TRADITIONAL[sign]
    p = getattr(subject, modern)
    p_house = it._house_number(p)
    if p_house == house:
        ruler_par = HA.RULER_SAME.format(planet=NAME[modern], house=p_house, text=ruler_text(house, p_house))
    else:
        ruler_par = HA.RULER.format(planet=NAME[modern], sign_loc=it.SIGN_LOC[p.sign], house=p_house,
                                    text=ruler_text(house, p_house))
        if p_house:
            steps.append((HA.STEP_RULER.format(house=p_house), HA.RULER_STEP[p_house]))
    rulers = [modern]
    if trad != modern:
        q = getattr(subject, trad)
        q_house = it._house_number(q)
        if q_house == p_house:
            ruler_par += " " + HA.RULER_TRAD_SAME.format(planet=NAME[trad], sign_loc=it.SIGN_LOC[q.sign], house=q_house)
        else:
            ruler_par += " " + HA.RULER_TRAD.format(planet=NAME[trad], sign_loc=it.SIGN_LOC[q.sign], house=q_house,
                                                    text=ruler_text(house, q_house))
        rulers.append(trad)
    paragraphs.append(ruler_par)
    modes.append("")

    paragraphs = [it.euphony(x) for x in paragraphs]
    steps = [(it.euphony(f"{k}.")[:-1], it.euphony(v)) for k, v in steps]
    full = [x for x, m in zip(paragraphs, modes) if m != "short"]
    text = " ".join(full) + (" Що можна зробити: " + " ".join(f"{k}: {v}" for k, v in steps) if steps else "")
    return {"title": f"{house}-й дім — {nc.SIGNS_UK[sign]}", "text": text, "paragraphs": paragraphs,
            "para_modes": modes, "steps": steps,
            "house": house, "sign": sign, "planets": inside, "rulers": rulers, "intercepted": intercepted,
            "key": f"house-{house}",                    # сюди веде клік по номеру дому на колі
            "why": W.dedupe([W.cusp(subject, house), W.cusp(subject, house % 12 + 1)]
                            + [f"Перехоплений знак (цілком усередині дому): {nc.SIGNS_UK[x]}" for x in intercepted]
                            + ([W.pos(subject, a) for a in inside] or ["У домі немає жодної з 10 планет"])
                            + [W.ruler(sign, modern), W.pos(subject, modern)]
                            + ([W.ruler(sign, trad, True), W.pos(subject, trad)] if trad != modern else [])
                            + [W.rule("дім — від його куспіда до куспіда наступного; знак на куспіді задає тон, "
                                      "управитель цього знака показує, куди веде сфера")]),
            "level": house_level(house, inside)}


def houses_reading(subject):
    items = [house_item(subject, h) for h in range(1, 13)]
    strong = [i for i in items if i["level"] == "strong"]
    label = STRONG_ONE if len(strong) == 1 else STRONG_MANY
    for i in strong:
        i["title"] += f" ({label})"
    return items


def houses_section(subject):
    return {"title": "Доми вашої карти", "intro": f"{HOUSES_INTRO} {HOUSES_LEVELS}",
            "items": houses_reading(subject)}
