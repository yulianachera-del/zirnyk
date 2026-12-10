"""Соляр: карта моменту, коли Сонце повертається на своє місце в карті народження.

Момент повернення, положення планет і доми рахує бібліотека (Kerykeion, PlanetaryReturnFactory) — у тій самій
системі домів, що й карта народження, для обраного міста. Тут лише вибір року, текстів і оформлення.
Тексти — у texts_solar.py.
"""
import re
from datetime import date, datetime, timedelta, timezone

from kerykeion import ChartDataFactory, ChartDrawer, PlanetaryReturnFactory
from kerykeion.aspects import AspectsFactory
from kerykeion.settings.config_constants import PREDICTIVE_ACTIVE_ASPECTS

import natal_core as nc
import chart_lang
import chart_style
import interpret as it
import chart_base as cb
import texts_solar as T
import texts_solar_art as TA
import texts_solar_more as TM
import texts_transits_ties as TT
import texts_base_art as ART
from texts_core import SIGN_STYLE
from natal_links import (ANGLES, NATAL_ORB, SLOW, Memory, cap, chart_aspects, link_facet, natal_circumstances, others,
                         pick, pick_link, rel_with, ruled_houses, rules_text, short_text, strain_of, with_bridge)
from transits import _quiet, fmt_day, fmt_orb, scene_sentence, with_steps, NATAL_POINTS, NATURE

# точки соляра для аспектів до карти: Сонце соляра завжди на натальному місці, а повільні планети — у транзитах
SR_POINTS = ["Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Ascendant", "Medium_Coeli"]

LIGHTS = {"Sun", "Moon"}
SHARP = {"Mars", "Saturn"}                     # їхнє з'єднання — не підтримка, а навантаження чи запал
SOLAR_ORB = 5.0                                # аспекти в самому солярі
ANGULAR_HOUSES = (1, 10, 7, 4)                 # порядок показу: спершу найпомітніші
ANGULAR_PLANETS = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]
ORDINAL_LOC = {1: "першому", 2: "другому", 3: "третьому", 4: "четвертому", 5: "п'ятому", 6: "шостому",
               7: "сьомому", 8: "восьмому", 9: "дев'ятому", 10: "десятому", 11: "одинадцятому", 12: "дванадцятому"}

_cache = {}


def place_of(subject, city=None):
    """Місце соляра: обране місто або місце народження. Повертає (назва, широта, довгота, часовий пояс)."""
    if city:
        name = city.get("display") or city.get("name") or f"{city['lat']:.2f}, {city['lng']:.2f}"   # українською
        return name, city["lat"], city["lng"], nc.tz_for(city["lat"], city["lng"])
    return subject.city, subject.lat, subject.lng, subject.tz_str


def solar_return(subject, moment_utc, place, backwards):
    name, lat, lng, tz = place
    with _quiet():
        factory = PlanetaryReturnFactory(subject, city=name, nation="", lat=lat, lng=lng, tz_str=tz, online=False)
        return factory.next_return_from_iso_formatted_time(moment_utc.isoformat(), return_type="Solar",
                                                           backwards=backwards)


def returns_for(subject, day, city=None):
    """Соляр, що діє на дату (останнє повернення Сонця до кінця цього дня), і момент наступного."""
    place = place_of(subject, city)
    key = (subject.iso_formatted_utc_datetime, subject.houses_system_identifier, place, day)
    hit = _cache.get(key)       # одним зверненням: на сервері інший відвідувач може саме очистити кеш
    if hit is None:
        end_of_day = datetime(day.year, day.month, day.day, 23, 59, tzinfo=timezone.utc)
        current = solar_return(subject, end_of_day, place, backwards=True)
        start = datetime.fromisoformat(current.iso_formatted_utc_datetime)
        following = solar_return(subject, start + timedelta(days=2), place, backwards=False)
        hit = (current, following)
        if len(_cache) > 8:
            _cache.clear()
        _cache[key] = hit
    return hit


def in_house(before, house):
    """«у/в {N-му}»: перед в, ф і збігом із «в» («дв…») — «у», після голосного — «в», інакше «у»."""
    word = ORDINAL_LOC[house]
    prep = "у" if word[0] in "вф" or word[1] == "в" or before[-1] not in "аеєиіїоуюя" else "в"
    return f"{before} {prep} {word}"


def house_num(point):
    return nc.HOUSE_NUM[point.house]


def local_moment(sr):
    return datetime.fromisoformat(sr.iso_formatted_local_datetime)


def make_item(title, paragraphs, steps, **data):
    """Пункт соляра: абзаци й окремий блок «Що можна зробити:» (30.11.2026); text — усе разом."""
    paragraphs = [it.euphony(short_text(x)) for x in paragraphs]
    steps = [(it.euphony(f"{k}.")[:-1], it.euphony(v)) for k, v in steps]
    return {"title": it.euphony(f"{title}.")[:-1] if title else "", "text": with_steps(" ".join(paragraphs), steps),
            "paragraphs": paragraphs, "steps": steps, **data}


def split_step(text):
    """«Рік дії… Практично: не відкладайте…» → (текст, порада)."""
    body, _, step = text.partition("Практично: ")
    return body.strip(), step.strip()


def year_ruler(sr):
    """Управитель року — планета, що керує знаком Асцендента соляра; її знак і дім — з соляра бібліотеки.
    Повертає (планета, дім, абзац, порада)."""
    sign = sr.ascendant.sign
    modern, trad = cb.RULER_MODERN[sign], cb.RULER_TRADITIONAL[sign]
    p = getattr(sr, modern)
    h = house_num(p)
    body, step = ruler_body(h)
    text = TA.RULER.format(planet=cb.NAME[modern], pronoun=ART.PRONOUN[modern], sign=TA.SIGN_INST[sign],
                           loc=it.SIGN_LOC[p.sign], h=h, text=body)
    if trad != modern:
        q = getattr(sr, trad)
        qh = house_num(q)
        template = TM.TRAD_SAME if qh == h else TM.TRAD
        text += " " + template.format(planet=cb.NAME[trad], pronoun=ART.PRONOUN[trad], loc=it.SIGN_LOC[q.sign], h=qh,
                                      text=TM.TRAD_SAME_TEXT[h] if qh == h else ruler_body(qh)[0])
    return modern, h, text, step


def ruler_body(h):
    body, step = split_step(T.YEAR_RULER_HOUSE[h])
    body = body.split(": ", 1)[1]                # «Управитель року в другому домі соляра: рік обертається…»
    return (TA.RULER_FIRST_HOUSE + body if h == 1 else body), step


# --- обставини (30.11.2026): усе з розрахунку бібліотеки, кожна — зі своїм висновком ---------------------------

class Context(Memory):
    """Дані соляра й карти для додаткових обставин і пам'ять про вже сказане (щоб нічого не повторювати)."""

    def __init__(self, subject, sr):
        with _quiet():
            super().__init__(subject)
            self.in_solar = chart_aspects(sr, SOLAR_ORB)
        self.sr = sr
        self.to_natal = natal_aspects(subject, sr)
        self.ruler = cb.RULER_MODERN[sr.ascendant.sign].capitalize()


def solar_links(ctx, point, lights=False, limit=4):
    """Аспекти планети в самому солярі. Пари із Сонцем і Місяцем описано в їхніх розділах; lights=True — ще й
    сказати, як ця планета допомагає чи заважає головній сфері року й настрою."""
    out = []
    for other, nature in others(ctx.in_solar, point):
        if len(out) >= limit:
            break
        name, pair = nc.PLANET_UK[point], tuple(sorted((point, other), key=NATAL_POINTS.index))
        if lights and other in TM.LIGHT_LINK and point in TM.LIGHT_THEME:
            if ctx.once("light", point, other):
                help_text = (TM.SUN_HELP if other == "Sun" else TM.MOON_HELP)[house_num(getattr(ctx.sr, other.lower()))]
                out.append(TM.LIGHT_LINK[other][nature].format(lead=TM.YEAR_LEAD[len(out)], planet=name, theme=TM.LIGHT_THEME[point],
                                                               text=help_text))
            continue
        if pair[1] in ANGLES:
            if point in ANGLES:
                continue
            text = TM.PAIR_ANGLE[pair[0]][pair[1]][nature == "hard"]
        elif pair in TM.PAIR and (point in LIGHTS or not set(pair) & LIGHTS):
            text = TM.PAIR[pair][nature]
        else:
            continue
        if ctx.once("pair", *pair):
            out.append(TM.PAIR_LINE.format(lead=TM.YEAR_LEAD[len(out)], a=name, rel=rel_with(nature, TM.INST[other]), text=text))
    return out


def year_side(ctx, point, nature):
    """Що ще несе ця точка соляра: її зв'язки в солярі, ретроградність, доми року, роль управителя року."""
    if not ctx.once("year side", point):
        return []
    attr = point.lower()
    if point == "Medium_Coeli":
        ruler = cb.RULER_MODERN[ctx.sr.medium_coeli.sign]
        h = house_num(getattr(ctx.sr, ruler))
        return [TM.MC_RULER.format(planet=cb.NAME[ruler], pronoun=ART.PRONOUN[ruler], h=h, text=TM.MC_RULER_TEXT[h])]
    if point == "Ascendant":
        return []                                  # управитель Асцендента соляра — у розділі «Тон року»
    out = solar_links(ctx, point, lights=True)
    if getattr(ctx.sr, attr).retrograde and point in TM.RETRO and ctx.once("retro", point):
        out.append(TM.RETRO[point])
    kind = "hard" if nature == "hard" else "open"
    own = house_num(getattr(ctx.sr, attr))
    houses = [h for h, trad in ruled_houses(ctx.sr, attr) if not trad and h not in (1, own)]
    houses = [(h, False) for h in houses[:2] if ctx.once("year house", h)]
    if houses:
        out.append(TM.RULES_YEAR.format(lead=TM.YEAR_LEAD[min(len(out), 4)], planet=nc.PLANET_UK[point], **rules_text(ctx, houses, kind)))
    if point == ctx.ruler:
        out.append((TM.RULER_NOTE if out else TM.RULER_NOTE_ONLY).format(planet=nc.PLANET_UK[point]))
    if len(out) > 1:
        out.insert(0, pick(TM.YEAR_BRIDGE, ctx.mem).format(planet=nc.PLANET_UK[point]))
    return out


def natal_side(ctx, point, natal, nature):
    """Що ще оживає у вашій карті: натальні зв'язки точки, доми, якими вона управляє, інші точки соляра до неї."""
    hits = {a.p2_name: NATURE[a.aspect] for a in ctx.to_natal if a.p1_name == point}
    links = natal_circumstances(ctx, natal, nature, point in SHARP, point, f"{nc.PLANET_UK[point]} соляра", hits,
                                "цього року")
    strain, more = strain_of(nature, point in SHARP), []
    for a in ctx.to_natal:
        q, q_nature = a.p1_name, NATURE[a.aspect]
        if a.p2_name != natal or q == point or ("multi", natal, point, q) in ctx.said or not ctx.once("multi", natal, q):
            continue
        ctx.said.add(("multi", natal, q, point))       # у пункті про q про цю точку вдруге не згадуємо
        q_kind = strain_of(q_nature, q in SHARP)
        text = pick((TM.SUPPORT if q_kind == "open" else TM.CAUTION)[q], ctx.mem)
        more.append(pick_link(TM.MULTI[strain, q_kind], TM.MULTI_MORE, ctx.mem).format(
            q=f"{TM.MULTI_LEAD[min(len(more), 2)]}{nc.PLANET_UK[q]} соляра", rel=rel_with(q_nature, TT.NATAL_INST[natal]),
            text=text, Text=cap(text)))
    return with_bridge(ctx, natal, links, more, TM.NATAL_BRIDGE)


def tone_section(subject, sr, ctx=None):
    """«Тон року» одним пунктом: знак Асцендента соляра, його натальний дім, управитель року і його зв'язки."""
    ctx = ctx or Context(subject, sr)
    asc = sr.ascendant
    natal_house = cb.house_of_longitude(subject, asc.abs_pos)
    ruler, ruler_house, ruler_text, ruler_step = year_ruler(sr)
    house_text = T.ASC_NATAL_HOUSE[natal_house]
    if ruler_house == natal_house:          # обидві ознаки про той самий дім — порада одна, з поясненням
        steps = [(TA.STEP_TONE_BOTH.format(h=natal_house), TA.TONE_BOTH.format(step=ruler_step))]
    else:
        steps = [(TA.STEP_RULER.format(h=ruler_house), ruler_step),
                 (TA.STEP_TONE_HOUSE.format(h=natal_house), TA.TONE_HOUSE_STEP[natal_house])]
    point = ruler.capitalize()
    extra = solar_links(ctx, point, lights=True) if point not in LIGHTS else []
    if getattr(sr, ruler).retrograde and point in TM.RETRO and ctx.once("retro", point):
        extra.append(TM.RETRO[point])
    links = ruler_links(ctx, point)
    item = rich_item(
        TA.TONE_TITLE.format(loc=it.SIGN_LOC[asc.sign], h=natal_house),
        [T.ASC_SIGN[asc.sign] + " " + TA.TONE_HOUSE.format(h=natal_house, text=house_text[0].lower() + house_text[1:]),
         ruler_text + (" " + links if links else "")], [extra], TM.TONE_END[ruler_house], steps,
        sign=asc.sign, house=natal_house, planet=ruler, ruler_house=ruler_house)
    return {"title": T.YEAR_TONE_TITLE, "intro": T.YEAR_TONE_INTRO, "items": [item]}


def ruler_links(ctx, point):
    """З якими точками вашої карти пов'язаний управитель року — одним реченням із загальним висновком."""
    found = [(NATURE[a.aspect], a.p2_name) for a in ctx.to_natal if a.p1_name == point]
    if not found:
        return ""
    groups = []
    for nature in ("soft", "conj", "hard"):
        names = [TM.INST[n] for k, n in found if k == nature]
        if names:
            groups.append(rel_with(nature, " і ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)))
    natures = {k for k, _ in found}
    text = TM.TONE_LINKS_TEXT[natures.pop() if len(natures) == 1 else "mixed"]
    return TM.TONE_LINKS.format(planet=nc.PLANET_UK[point], links=", водночас ".join(groups), text=text)


def rich_item(title, main, extras, end, steps, **data):
    """Пункт з основними абзацами, додатковими обставинами (лише «Повністю» й PDF) і зрозумілим завершенням."""
    extras = [" ".join(x) for x in extras if x]
    paragraphs = main + extras + ([end] if end else [])
    modes = [""] * len(main) + [TM.EXTRA_MODE] * len(extras) + ([""] if end else [])
    return make_item(title, paragraphs, steps, para_modes=modes, **data)


def neighbours(ctx, light):
    """Планети в тому самому домі соляра, що й Сонце чи Місяць; кожна — раз на соляр (світила бувають в одному домі)."""
    h, out = house_num(getattr(ctx.sr, light.lower())), []
    close = {o for o, nature in others(ctx.in_solar, light) if nature == "conj"}   # з'єднання вже має свій висновок
    for planet in NATAL_POINTS[:10]:
        if planet != light and planet not in close and house_num(getattr(ctx.sr, planet.lower())) == h \
                and ctx.once("share", planet):
            template = TM.SHARE_MORE if out else TM.SHARE
            out.append(template.format(light=TM.INST[light], h=h, planet=nc.PLANET_UK[planet],
                                       text=TM.SHARE_TEXT[planet][h]))
    return out


def sun_section(subject, sr, ctx=None):
    ctx = ctx or Context(subject, sr)
    house = house_num(sr.sun)
    natal = it._house_number(subject.sun)
    template = TM.SUN_BASE_SAME if natal == house else TM.SUN_BASE
    link = template.format(natal=natal, h=house, habit=TM.SUN_HABIT[natal], Use=cap(TM.SUN_USE[house]))
    item = rich_item(TA.SUN_TITLE.format(h=house), [T.SUN_HOUSE[house] + " " + link],
                     [neighbours(ctx, "Sun"), solar_links(ctx, "Sun", limit=5)], "",
                     [(TA.STEP_SUN.format(h=house), cb.practical(T.SUN_STEP[house]))],
                     house=house, natal_house=natal)
    return {"title": T.SUN_TITLE, "intro": T.SUN_INTRO, "items": [item]}


def phase_item(sr):
    angle = (sr.moon.abs_pos - sr.sun.abs_pos) % 360
    index = int(angle // 45)
    name, text = T.SR_PHASE[index]
    body, step = split_step(text)
    return make_item(T.SR_PHASE_TITLE.format(name=name), [f"{T.SR_PHASE_LINE.format(angle=f'{angle:.0f}')} {body}"],
                     [(TA.STEP_PHASE, step)], phase=index)


def moon_section(subject, sr, ctx=None):
    ctx = ctx or Context(subject, sr)
    moon, house = sr.moon, house_num(sr.moon)
    loc = it.SIGN_LOC[moon.sign]
    return {"title": T.MOON_TITLE, "intro": T.MOON_INTRO,
            "items": [make_item(f"Місяць соляра {loc}", [T.MOON_SIGN[moon.sign]],
                                [(TA.STEP_MOON_SIGN.format(loc=loc), TA.MOON_SIGN_STEP[moon.sign])], sign=moon.sign),
                      rich_item(f"Місяць соляра у {house}-му домі", [T.MOON_HOUSE[house]],
                                [neighbours(ctx, "Moon"), solar_links(ctx, "Moon", limit=5)], "",
                                [(TA.STEP_MOON_HOUSE.format(h=house), cb.practical(T.MOON_STEP[house]))],
                                house=house),
                      phase_item(sr)]}


def natal_aspects(subject, sr):
    """Аспекти точок соляра до карти народження — від бібліотеки (орбіс 3°, 5 основних аспектів)."""
    with _quiet():
        found = AspectsFactory.dual_chart_aspects(sr, subject, active_points=NATAL_POINTS,
                                                  active_aspects=PREDICTIVE_ACTIVE_ASPECTS,
                                                  first_subject_is_fixed=True, second_subject_is_fixed=True).aspects
    found = [a for a in found if a.p1_name in SR_POINTS and a.p2_name in NATAL_POINTS and a.aspect in NATURE]
    return sorted(found, key=lambda a: a.orbit)


def stems(text):
    return {w[:6] for w in re.findall(r"[а-яіїєґ'ʼ]+", text.lower()) if len(w) > 4} - {"показу", "відпов"}


def facet_of(point, natal, effect, mem):
    """Риса вашої точки: та, що пасує до точки соляра; не та, слова якої повторяться у висновку."""
    own = TM.FACET.get((natal, point)) or TT.FACET[natal][TM.FACET_LIKE.get(point, point)]
    options = [own] + [x for x in TT.FACET[natal].values() if x != own]
    return pick([x for x in options if not stems(x) & stems(effect)] or options, mem)


def aspect_story(ctx, point, natal, nature):
    """Основний абзац аспекту — ланцюжок причин: що точка соляра приносить у свій дім → з якою вашою точкою
    пов'язана й за що та відповідає → «Тому, коли…, …» → у яких життєвих ситуаціях це видно."""
    sr, name = ctx.sr, nc.PLANET_UK[point]
    p = getattr(sr, point.lower())
    again = not ctx.once("source", point)
    sr_house = None if point in ANGLES else house_num(p)
    effect = TA.EFFECT[natal][nature]
    parts = []
    if again:
        start = TM.SOURCE_AGAIN_ANGLE.get(point) or TM.SOURCE_AGAIN.format(
            planet=name, rel=TT.NATAL_REL.get(point, "який"), h=sr_house)
    else:
        if point in ANGLES:
            parts.append(TA.SOURCE_ANGLE[point].format(loc=it.SIGN_LOC[p.sign], style=SIGN_STYLE[p.sign]))
        else:
            parts.append(TM.SOURCE.format(planet=name, h=sr_house, text=TM.SOURCE_TEXT[point][sr_house]))
        start = ("Проте " if nature == "hard" else "При цьому ") + f"{name} соляра"
    parts.append(link_facet(f"{start} {rel_with(nature, TT.NATAL_INST[natal])}", natal,
                            facet_of(point, natal, effect, ctx.mem), point))
    cause = pick([TA.CAUSE[point][nature], TM.CAUSE_MORE[point][nature]], ctx.mem)
    parts.append(TA.RESULT.format(cause=cause, effect=effect))
    parts.append(scene_sentence(ctx.subject, natal, nature, sr_house, ctx.mem))
    return " ".join(x for x in parts if x)


def aspect_end(ctx, point, natal, nature):
    """Завершення зрозумілою мовою: уперше — за планетою соляра та її домом, далі — за вашою точкою."""
    hard = nature == "hard"
    if point not in ANGLES:
        text = TM.PRACTICE[point][house_num(getattr(ctx.sr, point.lower()))][hard]
        if ctx.once("practice", text):
            return text
    for text in sorted(TM.PRACTICE_NATAL[natal]["hard" if hard else "open"], key=lambda x: ctx.mem[x]):
        if ctx.mem[text] < 2:
            ctx.mem[text] += 1
            return text
    return ""


def aspect_step(point, natal, nature, used):
    """Порада до аспекту без повторів у розділі: своя → запасна тієї самої точки → дві від вашої натальної."""
    kind = "hard" if nature == "hard" else "open"
    own = TA.MAIN_STEP.get(point, {}).get(nature)
    options = [own + "." if own else cb.practical(T.SR_STEP[point][nature]), TA.SPARE_STEP[point][nature] + ".",
               TA.NATAL_STEP[natal][kind] + ".", TA.NATAL_SPARE[natal][kind] + "."]
    step = next((x for x in options if x not in used), options[-1])
    used.add(step)
    return step


def natal_section(subject, sr, ctx=None):
    ctx = ctx or Context(subject, sr)
    used, items = set(), []
    for a in ctx.to_natal:
        point, natal, nature = a.p1_name, a.p2_name, NATURE[a.aspect]
        steps = [(TA.STEP_MAIN, it.euphony(aspect_step(point, natal, nature, used)))]
        position = f"Орбіс {fmt_orb(a.orbit)}°."
        main = aspect_story(ctx, point, natal, nature)
        extras = [" ".join(x) for x in [year_side(ctx, point, nature), *natal_side(ctx, point, natal, nature)] if x]
        end = aspect_end(ctx, point, natal, nature)
        parts = [it.euphony(short_text(x)) for x in [main] + extras + ([end] if end else [])]
        modes = [""] + [TM.EXTRA_MODE] * len(extras) + ([""] if end else [])
        meaning = " ".join(parts)
        items.append({"title": f"{nc.PLANET_UK[point]} соляра → {nc.PLANET_UK[natal]}: {nc.ASPECTS_UK[a.aspect]}",
                      "text": with_steps(position + " " + meaning, steps), "position": position, "meaning": meaning,
                      "meaning_parts": parts, "part_modes": modes, "steps": steps, "point": point, "natal": natal,
                      "aspect": a.aspect, "orb": a.orbit})
    if not items:
        items = [{"title": "", "text": T.NATAL_NONE}]
    return {"title": T.NATAL_TITLE, "intro": T.NATAL_INTRO, "items": items}


def angles_section(subject, sr, ctx=None):
    ctx = ctx or Context(subject, sr)
    found = [(planet, house_num(getattr(sr, planet.lower()))) for planet in ANGULAR_PLANETS]
    found = [(p, h) for p, h in found if h in ANGULAR_HOUSES]
    found.sort(key=lambda ph: (ANGULAR_HOUSES.index(ph[1]), ANGULAR_PLANETS.index(ph[0])))
    items = []
    for p, h in found:
        planet = getattr(sr, p.lower())
        sign, name = planet.sign, nc.PLANET_UK[p]
        loc = it.SIGN_LOC[sign]
        style = TA.ANGULAR_STYLE[p].format(Loc=loc[0].upper() + loc[1:], style=SIGN_STYLE[sign])
        extra = solar_links(ctx, p)
        if planet.retrograde and p in TM.RETRO and ctx.once("retro", p):
            extra.append(TM.RETRO[p])
        items.append(rich_item(TA.ANGULAR_TITLE.format(planet=name, h=h, loc=loc), [T.ANGULAR[p][h] + " " + style],
                               [extra], TM.ANGULAR_END[p][h],
                               [(TA.STEP_ANGULAR.format(planet=name, h=h), cb.practical(T.ANGULAR_STEP[p]))],
                               planet=p, house=h, sign=sign))
    if not items:
        items = [{"title": "", "text": T.ANGLES_NONE}]
    return {"title": T.ANGLES_TITLE, "intro": T.ANGLES_INTRO, "items": items}


def solar_sections(subject, sr):
    """Розділи в порядку показу. Складаються в іншому порядку: спільний факт (аспект двох планет соляра) дістається
    тому розділу, де він найпотрібніший, — Сонцю й Місяцю, далі аспектам до карти, кутам і «Тону року»."""
    ctx = Context(subject, sr)
    sun, moon = sun_section(subject, sr, ctx), moon_section(subject, sr, ctx)
    natal = natal_section(subject, sr, ctx)
    angles = angles_section(subject, sr, ctx)
    return [tone_section(subject, sr, ctx), sun, moon, angles, natal]


def _with_why(subject, sr, sections, moment):
    """«Чому так?» під кожним пунктом соляра (10.12.2026, why_time.py)."""
    import why_time
    return why_time.add_solar(subject, sr, sections, moment)


def solar_wheel(sr, lang="UA", theme="site"):
    """Коло соляра від бібліотеки (лише коло: положення й так описані в розділах)."""
    with _quiet():
        data = ChartDataFactory.create_single_wheel_return_chart_data(sr)
        return chart_style.apply(ChartDrawer(chart_data=data, theme=chart_style.drawer_theme(theme),
                                             **chart_lang.drawer_options(lang)).generate_wheel_only_svg_string(), theme)


def glance(reading):
    """Короткий підсумок угорі вкладки: (підпис, значення) — лише те, що вже пораховано для розділів."""
    sr = reading["subject"]
    natal = [i for i in reading["sections"][4]["items"] if i.get("aspect")]
    return [("Асцендент соляра", nc.SIGNS_UK[sr.ascendant.sign]),
            ("Сонце соляра", f"{house_num(sr.sun)}-й дім"),
            ("Місяць соляра", nc.SIGNS_UK[sr.moon.sign]),
            ("Аспекти до вашої карти", str(len(natal)))]


def solar_reading(subject, day=None, city=None, lang="UA", theme="site", with_wheel=True):
    day = day or date.today()
    sr, following = returns_for(subject, day, city)
    start, end = local_moment(sr), local_moment(following)
    place_name = place_of(subject, city)[0]
    moment = (f"Сонце повертається на своє місце у вашій карті {fmt_day(start.date())} о "
              f"{start:%H:%M} за місцевим часом (місто: {place_name}).")
    return {
        "title": f"Соляр {start.year}–{end.year}",
        "period_text": f"з {fmt_day(start.date())} до {fmt_day(end.date())}",
        "moment_text": moment, "place": place_name, "summary": T.SOLAR_SUMMARY, "place_note": T.SOLAR_PLACE,
        "start": start, "end": end, "subject": sr,
        "sections": _with_why(subject, sr, solar_sections(subject, sr), moment),
        "svg": solar_wheel(sr, lang, theme) if with_wheel else None,
    }
