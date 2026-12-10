"""Сумісність (синастрія) двох карт.

Усе астрономічне рахує бібліотека (Kerykeion): аспекти між картами (AspectsFactory.dual_chart_aspects),
планети в домах одне одного (HouseComparisonFactory), бал Чіро Дішеполо (RelationshipScoreFactory),
подвійне коло (ChartDataFactory.create_synastry_chart_data). Тут — лише вибір, порядок і тексти.
Тексти — у texts_synastry.py.
"""
import datetime as dt
import re

from kerykeion import (ChartDataFactory, ChartDrawer, CompositeSubjectFactory, HouseComparisonFactory,
                       RelationshipScoreFactory)
from kerykeion import KerykeionException
from kerykeion.aspects import AspectsFactory

import natal_core as nc
import notime
import texts_notime as TN
import chart_lang
import chart_style
import interpret as it
import places
import texts_synastry as T
import texts_figures as FIG
from texts_core import SIGN_STYLE
from texts_detail import PLANET_GIFT
from transits import _quiet, NATURE, fmt_orb

PERSONAL = T.SYN_POINTS                                      # Сонце…Сатурн і Асцендент
OUTER = ["Uranus", "Neptune", "Pluto"]
CLOSE = {"Sun", "Moon", "Venus", "Mars", "Ascendant"}        # найважливіші для близьких стосунків
OUTER_ORB = 3.0                                              # повільні планети — лише тісні аспекти
MAX_ASPECTS, SHOW_FIRST = 20, 8
OVERLAY_PLANETS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
VERB = ("потрапляє", "потрапляють")


# --- карта другої людини зі збережених даних ------------------------------------------------------------

def entry_city(entry):
    """Місто запису історії: те саме, що обрали тоді у формі (або місце за координатами)."""
    if entry["place_mode"] == "Місто з бази":
        matches = nc.search_cities(entry["query"])
        if not matches:
            raise ValueError(f"Місто «{entry['query']}» не знайдено.")
        for c in matches:
            label = (f"{places.city_name(c, entry['query'])}, {places.country_name(c)} "
                     f"({c['lat']:.2f}, {c['lng']:.2f})")
            if label == entry.get("city_label"):
                return {**c, "display": places.city_name(c, entry["query"])}
        c = matches[0]
        return {**c, "display": places.city_name(c, entry["query"])}
    lat, lng = nc.parse_coordinates(entry["coords"])
    return nc.custom_place(lat, lng, entry.get("place_label", ""))


def subject_from_entry(entry, house_system="P"):
    """Карта людини з запису історії (час — за тими самими правилами, що й у формі, і з її ручним поясом)."""
    city = entry_city(entry)
    unknown = notime.parse(entry["time"])
    if unknown is not None:             # час народження невідомий (notime.py): три карти дня, позначена середня
        day = dt.date.fromisoformat(entry["date"])
        res = nc.resolve_saved_time(city, dt.datetime.combine(day, dt.time(12)), entry.get("tz"))
        with _quiet():
            subject, info = notime.prepare(entry["name"], day, city, res, house_system=house_system, **unknown)
        notime.mark(subject, info)
        return subject
    moment = dt.datetime.combine(dt.date.fromisoformat(entry["date"]), dt.time.fromisoformat(entry["time"]))
    res = nc.resolve_saved_time(city, moment, entry.get("tz"))
    with _quiet():
        subject, _, _ = nc.build_chart_for_city(entry["name"], moment, city, resolution=res,
                                                house_system=house_system)
    return subject


# --- розділи ---------------------------------------------------------------------------------------------

def pair_key(p1, p2):
    a, b = sorted((p1, p2), key=PERSONAL.index)
    return a, b


def place_of(subject, point):
    """«Сонце в Близнюках» — знак з даних бібліотеки."""
    p = getattr(subject, point.lower())
    return it.euphony(f"{nc.PLANET_UK[point]} {it.SIGN_LOC[p.sign]}")


def variants(s):
    """Карти, з якими треба звірити: без часу народження — початок, середина й кінець можливого часу."""
    info = notime.of(s)
    return info["subjects"] if info else [s]


UNKNOWN_DROP = {"Moon", "Ascendant"}     # без часу народження: Місяць за день проходить 12–15°, Асцендент невідомий


def synastry_aspects(a, b):
    """Аспекти точок першої карти до точок другої. Без часу народження в когось із двох — лише аспекти, що є
    за будь-якої години народження, без Місяця й Асцендента цієї людини (notime.py)."""
    found = _synastry_aspects(a, b)
    drop_a = UNKNOWN_DROP if notime.of(a) else set()
    drop_b = UNKNOWN_DROP if notime.of(b) else set()
    if not (drop_a or drop_b):
        return found
    keys = None
    for x in variants(a):
        for y in variants(b):
            k = {(f.p1_name, f.p2_name, f.aspect) for f in _synastry_aspects(x, y)}
            keys = k if keys is None else keys & k
    return [f for f in found if f.p1_name not in drop_a and f.p2_name not in drop_b
            and (f.p1_name, f.p2_name, f.aspect) in keys]


def _synastry_aspects(a, b):
    """Аспекти точок першої карти до точок другої (бібліотека, її орбіси), без пар двох повільних планет."""
    points = PERSONAL + OUTER
    with _quiet():
        found = AspectsFactory.dual_chart_aspects(a, b, active_points=points, first_subject_is_fixed=True,
                                                  second_subject_is_fixed=True).aspects
    out = []
    for x in found:
        if x.aspect not in NATURE or x.p1_name not in points or x.p2_name not in points:
            continue
        outer = [p for p in (x.p1_name, x.p2_name) if p in OUTER]
        if len(outer) == 2 or (outer and x.orbit > OUTER_ORB):
            continue
        out.append(x)
    tier = lambda x: (0 if {x.p1_name, x.p2_name} <= CLOSE else 2 if {x.p1_name, x.p2_name} & set(OUTER) else 1)
    return sorted(out, key=lambda x: (tier(x), x.orbit))


def aspect_item(a, b, x, other_name):
    nature = NATURE[x.aspect]
    outer = next((p for p in (x.p1_name, x.p2_name) if p in OUTER), None)
    text = T.OUTER_TEXT[outer][nature] if outer else T.SYN_PAIRS[pair_key(x.p1_name, x.p2_name)][nature]
    who = T.ASPECT_WHO.format(a=place_of(a, x.p1_name), b=place_of(b, x.p2_name))
    return {"title": f"{nc.PLANET_UK[x.p1_name]} (ви) → {nc.PLANET_UK[x.p2_name]} ({other_name}): "
                     f"{nc.ASPECTS_UK[x.aspect]}",
            "text": f"Орбіс {fmt_orb(x.orbit)}°. {who} {text}",
            "mine": x.p1_name, "theirs": x.p2_name, "aspect": x.aspect, "orb": x.orbit, "nature": nature}


def aspects_section(a, b, other_name):
    items = [aspect_item(a, b, x, other_name) for x in synastry_aspects(a, b)[:MAX_ASPECTS]]
    return {"title": T.ASPECTS_TITLE, "intro": T.ASPECTS_INTRO,
            "items": items or [{"title": "", "text": T.ASPECTS_NONE}], "show_first": SHOW_FIRST}


def overlays(owner, guest):
    """Особисті планети guest у домах owner — від бібліотеки (HouseComparisonFactory): {дім: [планети]}."""
    with _quiet():
        cmp = HouseComparisonFactory(owner, guest, active_points=OVERLAY_PLANETS).get_house_comparison()
    by_house = {}
    for p in cmp.second_points_in_first_houses:
        if p.point_name in OVERLAY_PLANETS:
            by_house.setdefault(p.projected_house_number, []).append(p.point_name)
    return {h: sorted(ps, key=OVERLAY_PLANETS.index) for h, ps in sorted(by_house.items())}


def stable_overlays(owner, guest):
    """Як overlays, але без часу народження: домів owner немає ({}), Місяця guest немає, а кожна планета — лише в
    домі, однаковому за будь-якої години народження."""
    if notime.of(owner):
        return {}
    found = None
    for g in variants(guest):
        pairs = {(h, p) for h, ps in overlays(owner, g).items() for p in ps}
        found = pairs if found is None else found & pairs
    if notime.of(guest):
        found = {(h, p) for h, p in found if p != "Moon"}
    out = {}
    for h, p in sorted(found):
        out.setdefault(h, []).append(p)
    return {h: sorted(ps, key=OVERLAY_PLANETS.index) for h, ps in out.items()}


def overlay_items(owner, guest, yours):
    """yours=False: планети іншої людини у ваших домах; True: ваші планети в домах іншої людини."""
    if notime.of(owner):
        return [{"title": "", "text": TN.SYNASTRY_HOUSES_NONE[yours]}]
    items = []
    for h, planets in stable_overlays(owner, guest).items():
        names = [nc.PLANET_UK[p] for p in planets]
        joined = names[0] if len(names) == 1 else ", ".join(names[:-1]) + " і " + names[-1]
        line = (T.OVERLAY_LINE_YOURS if yours else T.OVERLAY_LINE).format(
            planets=joined, verb=VERB[len(names) > 1], h=h)
        adds = [(T.OVERLAY_ADDS_NEXT if n else T.OVERLAY_ADDS_FIRST).format(planet=nc.PLANET_UK[p],
                                                                             gift=PLANET_GIFT[p.lower()])
                for n, p in enumerate(planets)]
        adds = (adds[0] if len(adds) == 1 else ", ".join(adds[:-1]) + ", а " + adds[-1]) + "."
        about = (T.OVERLAY_YOURS if yours else T.OVERLAY_THEIRS)[h]
        items.append({"title": f"{h}-й дім: {', '.join(names)}", "text": f"{line} {about} {adds}",
                      "house": h, "planets": planets})
    return items or [{"title": "", "text": T.HOUSES_NONE}]


def score(a, b):
    with _quiet():
        return RelationshipScoreFactory(a, b).get_relationship_score()


def rule_detail(details):
    """Із пояснення бібліотеки («Ascendant-Moon conjunction (orbit: 1.88°)») — « (з'єднання, 1,9°)»,
    щоб два однакові правила (у двох напрямках) різнилися."""
    m = re.search(r"(conjunction|opposition|trine|square|sextile)", details or "")
    o = re.search(r"orbit: ([\d.]+)", details or "")
    if not m:
        return ""
    return f" ({nc.ASPECTS_UK[m.group(1)]}" + (f", {fmt_orb(float(o.group(1)))}°" if o else "") + ")"


def score_item(a, b):
    r = score(a, b)
    values = sorted({score(x, y).score_value for x in variants(a) for y in variants(b)}) \
        if notime.of(a) or notime.of(b) else [r.score_value]
    rules = [T.SCORE_RULE[x.rule].format(points=x.points) for x in r.score_breakdown if x.rule in T.SCORE_RULE]
    text = T.SCORE_TEXT.format(level=T.SCORE_LEVEL.get(r.score_description, r.score_description))
    text += " " + ("; ".join(rules) + "." if rules else T.SCORE_NONE)
    short = [(T.SCORE_RULE[x.rule].format(points=x.points).rsplit(" (+", 1)[0] + rule_detail(x.details), x.points)
             for x in r.score_breakdown if x.rule in T.SCORE_RULE]
    if len(values) > 1:                  # без часу народження бал залежить від години — показуємо межі
        text += " " + TN.SCORE_RANGE.format(low=values[0], high=values[-1])
    title = T.SCORE_TITLE.format(score=r.score_value if len(values) == 1 else f"{values[0]}–{values[-1]}")
    return {"title": title, "text": text, "score": r.score_value,
            "rules": short}


def elements_item(a, b):
    ea, eb = it.balance(a)["elements"], it.balance(b)["elements"]
    fmt = lambda e: ", ".join(f"{k} {n}" for k, n in e.items())
    parts = [T.ELEMENTS_LINE.format(a=fmt(ea), b=fmt(eb))]
    for el in ea:
        if ea[el] >= 4 and eb[el] >= 4:
            parts.append(T.ELEMENT_SHARE[el])
        elif abs(ea[el] - eb[el]) >= 3:
            mine = ea[el] > eb[el]
            parts.append(T.ELEMENT_GIVE[el].format(more=T.YOU_GEN if mine else T.OTHER_GEN,
                                                   less=T.OTHER_GEN if mine else T.YOU_GEN))
    if len(parts) == 1:
        parts.append(T.ELEMENTS_EVEN)
    return {"title": T.ELEMENTS_TITLE, "text": " ".join(parts), "mine": ea, "theirs": eb}


def wheel_aspects(a, b):
    """Лінії подвійного кола — рівно ті аспекти, що в розділі «Зв'язки» й на сітці (правка користувачки 02.12.2026).
    Бібліотека для кола типово бере всі точки (Хірон, вузол, Ліліт, Десцендент, IC), пари повільних планет і
    ширший орбіс Сонця й Місяця — у середньому 57 зайвих ліній без тексту на пару контрольних карт."""
    return {(x.p1_name, x.p2_name, x.aspect) for x in synastry_aspects(a, b)[:MAX_ASPECTS]}


def synastry_wheel(a, b, lang="UA", theme="site"):
    """Подвійне коло від бібліотеки: ваша карта всередині, карта іншої людини — зовні."""
    unknown = notime.of(a) or notime.of(b)
    with _quiet():
        if unknown:                      # без часу народження — без кутів (notime.py)
            data = ChartDataFactory.create_synastry_chart_data(
                a, b, active_points=[p for p in nc.ACTIVE_POINTS if p not in notime.ANGLE_POINTS])
        else:
            data = ChartDataFactory.create_synastry_chart_data(a, b)
        keep = wheel_aspects(a, b)
        data = data.model_copy(update={"aspects": [x for x in data.aspects
                                                   if (x.p1_name, x.p2_name, x.aspect) in keep]})
        svg = ChartDrawer(chart_data=data, theme=chart_style.drawer_theme(theme),
                          **chart_lang.drawer_options(lang)).generate_wheel_only_svg_string()
        if notime.of(a):                 # ваші доми — внутрішнє коло; без часу їх немає
            svg = notime.strip_svg(svg)
        return chart_style.apply(svg, theme)


# --- композит -------------------------------------------------------------------------------------------

COMP_PLANETS = ["Mercury", "Venus", "Mars", "Saturn"]
ASPECT_DEGREES = {"conjunction": 0, "sextile": 60, "square": 90, "trine": 120, "opposition": 180}
COMP_SUN_MOON_ORB = 6.0


def composite(a, b):
    """Композит методом середніх точок — від бібліотеки (CompositeSubjectFactory). None, якщо бібліотека не може
    його побудувати: наприклад, одна карта за полярним колом, де Плацидус замінено на Порфирія, і системи домів
    двох карт різні."""
    if notime.of(a) or notime.of(b):    # без часу народження в когось — ні Асцендента, ні домів пари
        return None
    try:
        with _quiet():
            return CompositeSubjectFactory(a, b).get_midpoint_composite_subject_model()
    except KerykeionException:
        return None


def comp_house(point):
    return nc.HOUSE_NUM[point.house]


def sun_moon_aspect(c):
    """Аспект Сонце–Місяць композиту: проста різниця готових довгот бібліотеки (орбіс до 6°)."""
    diff = abs(c.sun.abs_pos - c.moon.abs_pos) % 360
    diff = min(diff, 360 - diff)
    aspect, orb = min(((name, abs(diff - deg)) for name, deg in ASPECT_DEGREES.items()), key=lambda x: x[1])
    return (aspect, orb) if orb <= COMP_SUN_MOON_ORB else None


def composite_section(c):
    sun, moon, asc = c.sun, c.moon, c.ascendant
    items = [
        {"title": T.COMP_SUN_TITLE.format(sign_loc=it.SIGN_LOC[sun.sign], house=comp_house(sun)),
         "text": f"{T.COMP_SUN[sun.sign]} {T.COMP_HOUSE_LINE.format(house=comp_house(sun))} "
                 f"{T.COMP_HOUSE[comp_house(sun)]}", "point": "Sun", "sign": sun.sign, "house": comp_house(sun)},
        {"title": T.COMP_MOON_TITLE.format(sign_loc=it.SIGN_LOC[moon.sign], house=comp_house(moon)),
         "text": f"{T.COMP_MOON[moon.sign]} {T.COMP_MOON_HOUSE.format(scene=FIG.HOUSE_SCENE[comp_house(moon)])}",
         "point": "Moon", "sign": moon.sign, "house": comp_house(moon)},
        {"title": T.COMP_ASC_TITLE.format(sign_loc=it.SIGN_LOC[asc.sign]), "text": T.COMP_ASC[asc.sign],
         "point": "Ascendant", "sign": asc.sign},
    ]
    found = sun_moon_aspect(c)
    if found:
        aspect, orb = found
        items.append({"title": T.COMP_SUN_MOON_TITLE.format(aspect=nc.ASPECTS_UK[aspect]),
                      "text": f"Орбіс {fmt_orb(orb)}°. {T.COMP_SUN_MOON[NATURE[aspect]]}", "aspect": aspect,
                      "orb": orb})
    for planet in COMP_PLANETS:
        p = getattr(c, planet.lower())
        h = comp_house(p)
        items.append({"title": T.COMP_PLANET_TITLE.format(planet=nc.PLANET_UK[planet], sign_loc=it.SIGN_LOC[p.sign],
                                                          house=h),
                      "text": it.euphony(T.COMP_PLANET_LINE[planet].format(style=SIGN_STYLE[p.sign],
                                                                           scene=FIG.HOUSE_SCENE[h])),
                      "point": planet, "sign": p.sign, "house": h})
    by_house = {}
    for attr in it.TEN:
        by_house.setdefault(comp_house(getattr(c, attr)), []).append(attr)
    full = [(h, ps) for h, ps in by_house.items() if len(ps) >= 3]
    if full:
        h, ps = max(full, key=lambda x: (len(x[1]), -x[0]))
        names = [nc.PLANET_UK[it.lib_name(a)] for a in ps]
        items.append({"title": T.COMP_FULL_TITLE.format(house=h),
                      "text": f"{T.COMP_FULL_LINE.format(house=h, planets=', '.join(names[:-1]) + ' і ' + names[-1])} "
                              f"{T.COMP_HOUSE[h]}", "house": h, "planets": ps})
    return {"title": T.COMPOSITE_TITLE, "intro": T.COMPOSITE_INTRO, "items": items}


def composite_wheel(c, lang="UA", theme="site"):
    with _quiet():
        data = ChartDataFactory.create_composite_chart_data(c)
        return chart_style.apply(ChartDrawer(chart_data=data, theme=chart_style.drawer_theme(theme),
                                             **chart_lang.drawer_options(lang)).generate_wheel_only_svg_string(), theme)


def glance(reading):
    aspects = [i for i in reading["sections"][1]["items"] if i.get("aspect")]
    soft = sum(i["nature"] == "soft" for i in aspects)
    hard = sum(i["nature"] == "hard" for i in aspects)
    return [("Бал сумісності", str(reading["score"])), ("Зв'язків між планетами", str(len(aspects))),
            ("Гармонійних / напружених", f"{soft} / {hard}"),
            ("З'єднань", str(sum(i["nature"] == "conj" for i in aspects)))]


def personalize(obj, other_gen):
    """«цієї людини» → ім'я в родовому відмінку («Олени») в усіх рядках розділів."""
    if isinstance(obj, str):
        prep = "в" if other_gen[:1].lower() in "аеєиіїоуюя" else "у"     # «в Олени», «у Петра»
        obj = re.sub(r"\b([уУвВ]) " + T.OTHER_GEN_PHRASE,
                     lambda m: (prep.upper() if m.group(1).isupper() else prep) + " " + other_gen, obj)
        return obj.replace(T.OTHER_GEN_PHRASE, other_gen)
    if isinstance(obj, list):
        return [personalize(x, other_gen) for x in obj]
    if isinstance(obj, tuple):
        return tuple(personalize(x, other_gen) for x in obj)
    if isinstance(obj, dict):
        return {k: personalize(v, other_gen) for k, v in obj.items()}
    return obj


def synastry_reading(a, b, other_name, lang="UA", theme="site", with_wheel=True, other_gen=None):
    """a — ваша карта, b — карта іншої людини; other_gen — її ім'я в родовому відмінку (необов'язково)."""
    reading = _reading(a, b, other_name, lang, theme, with_wheel)
    if other_gen:
        reading["sections"] = personalize(reading["sections"], other_gen)
        for sec in reading["sections"]:            # «Ця людина у ваших домах» → «Марта у ваших домах»
            if sec["title"] == T.HOUSES_THEIRS_TITLE:
                sec["title"] = T.HOUSES_THEIRS_TITLE.replace("Ця людина", other_name, 1)
        reading["composite_note"] = personalize(reading["composite_note"], other_gen)
    link_houses(reading["sections"])
    return reading


def link_houses(sections):
    """Тісних аспектів немає — текст відсилає до двох кроків домів (назви вже з іменем) і веде на них."""
    theirs, yours = sections[2]["title"], sections[3]["title"]
    for item in sections[1]["items"]:
        if item["text"] == T.ASPECTS_NONE:
            item["text"] = T.ASPECTS_NONE_HOUSES.format(theirs=theirs, yours=yours)
            item["links"] = [{"text": f"«{t}»", "step": t, "key": None} for t in (theirs, yours)]


def _reading(a, b, other_name, lang, theme, with_wheel):
    first = score_item(a, b)
    elements = elements_item(a, b)
    comp = composite(a, b)
    aspects = aspects_section(a, b, other_name)
    aspects["view"] = {"kind": "aspects", "points": PERSONAL + OUTER,
                       "aspects": [{k: i[k] for k in ("mine", "theirs", "aspect", "orb", "nature")}
                                   for i in aspects["items"] if i.get("aspect")]}
    if comp is None:
        comp_sec = {"title": T.COMPOSITE_TITLE, "intro": T.COMPOSITE_INTRO,
                    "items": [{"title": "", "text": TN.COMP_NOTIME if notime.of(a) or notime.of(b)
                               else T.COMP_UNAVAILABLE}]}
    else:
        comp_sec = composite_section(comp)
        comp_sec["view"] = {"kind": "composite", "cards": [
            ("Сонце пари", "Sun", comp.sun.sign, comp_house(comp.sun)),
            ("Місяць пари", "Moon", comp.moon.sign, comp_house(comp.moon)),
            ("Асцендент пари", "Ascendant", comp.ascendant.sign, None)]}
    houses_theirs, houses_yours = overlay_items(a, b, yours=False), overlay_items(b, a, yours=True)
    import why_time                    # «Чому так?» (10.12.2026)
    why_time.add_synastry(a, b, other_name, [{"items": [first, elements]}, aspects, {"items": houses_theirs},
                                             {"items": houses_yours}, comp_sec], comp)
    return {
        "title": f"{T.SYNASTRY_TITLE}: {other_name}", "summary": T.SYNASTRY_SUMMARY, "other": other_name,
        "score": first["score"], "subject": b,
        "sections": [
            {"title": T.OVERVIEW_TITLE, "intro": T.OVERVIEW_INTRO, "items": [first, elements],
             "view": {"kind": "overview", "score": first["score"], "rules": first["rules"],
                      "mine": elements["mine"], "theirs": elements["theirs"], "name": other_name}},
            aspects,
            {"title": T.HOUSES_THEIRS_TITLE, "intro": T.HOUSES_THEIRS_INTRO,
             "items": houses_theirs,
             "view": {"kind": "houses", "placements": stable_overlays(a, b), "head": T.HOUSES_THEIRS_GRID_TITLE}},
            {"title": T.HOUSES_YOURS_TITLE, "intro": T.HOUSES_YOURS_INTRO,
             "items": houses_yours,
             "view": {"kind": "houses", "placements": stable_overlays(b, a), "head": T.HOUSES_YOURS_GRID_TITLE}},
            comp_sec,
        ],
        "composite": comp, "composite_note": T.COMPOSITE_WHEEL_NOTE,
        "no_time": TN.SYNASTRY_NOTE.format(who=" і ".join(who for who, s in (("Ви", a), (other_name, b))
                                                          if notime.of(s)))
        if notime.of(a) or notime.of(b) else "",
        "svg": synastry_wheel(a, b, lang, theme) if with_wheel else None,
        "composite_svg": composite_wheel(comp, lang, theme) if with_wheel and comp is not None else None,
    }
