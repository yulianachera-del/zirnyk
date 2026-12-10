"""«Ваш місяць» — календар на 30 днів від обраної дати (06.12.2026, погоджено з користувачкою).

Усе рахує бібліотека: точні аспекти Сонця, Меркурія, Венери й Марса неба до точок карти (як у транзитах), положення
неба на полудень за всесвітнім часом кожного дня (дім Місяця, перехід Сонця в новий дім), точні моменти зміни
напрямку руху Меркурія — Сатурна (RetrogradeStationFactory, як у «Році по місяцях»), молодики й повні — з кута між Сонцем і Місяцем двох сусідніх полуднів (як у «Календарі Місяця»).
Тут лише прості різниці між готовими довготами й дім за куспідами. Тексти складає month_reading (texts_month.py).
"""
from datetime import date, datetime, timedelta, timezone

from kerykeion import EphemerisDataFactory, TransitsTimeRangeFactory
from kerykeion.retrograde_stations.factory import RetrogradeStationFactory

import chart_base
import interpret as it
import natal_core as nc
import texts_month as TM
import texts_transits as T
import transits as tr
import why as W
import notime
import texts_notime as TN

DAYS = 30
FAST = ["Sun", "Mercury", "Venus", "Mars"]            # швидкі планети неба
STATIONS = ["Mercury", "Venus", "Mars", "Jupiter", "Saturn"]
POINTS = tr.NATAL_POINTS                               # 10 планет, Асцендент, MC
NATURE = tr.NATURE
EXACT_ORB = tr.EXACT_ORB                               # 0,1°: «точний» день, як у транзитах
MARGIN = 12                                            # днів до й після: щоб бачити повні проходи на краях місяця


def noon_skies(subject, start, days):
    """Небо на полудень (UTC) кожного дня: від start − MARGIN до start + days + MARGIN."""
    first = datetime(start.year, start.month, start.day, 12) - timedelta(days=MARGIN)
    last = datetime(start.year, start.month, start.day, 12) + timedelta(days=days + MARGIN)
    with tr._quiet():
        skies = EphemerisDataFactory(first, last, step_type="days", step=1, lat=subject.lat, lng=subject.lng,
                                     tz_str="Etc/UTC", active_points=POINTS, max_days=None,
                                     houses_system_identifier=subject.houses_system_identifier,
                                     ).get_ephemeris_data_as_astrological_subjects()
    return [(first.date() + timedelta(days=i), s) for i, s in enumerate(skies)]


def exact_transits(subject, skies, start, end):
    """Точні аспекти швидких планет неба до точок карти: [(день, планета, аспект, точка, точний момент UTC)]."""
    points = tr.points_for(subject)            # без часу народження — без Місяця, Асцендента й MC (notime.py)
    with tr._quiet():
        events = TransitsTimeRangeFactory(tr._real(subject), [s for _, s in skies],
                                          active_points=POINTS).get_transit_events(refine_exact_moments=True).events
    out = []
    for e in events:
        if e.p1_name not in FAST or e.p2_name not in points or e.aspect not in NATURE or not e.exact_moment:
            continue
        if e.min_orb is None or e.min_orb > EXACT_ORB:   # планета розвернулася, не дійшовши до точного
            continue
        moment = tr._to_utc(e.exact_moment)
        day = tr._local_day(moment)
        if start <= day < end:
            out.append((day, e.p1_name, e.aspect, e.p2_name, moment))
    out.sort(key=lambda x: (x[0], FAST.index(x[1]), POINTS.index(x[3])))
    return out


def house(subject, lon):
    return chart_base.house_of_longitude(subject, lon % 360)


def lunations(subject, skies, start, end):
    """Молодики й повні: [(день, 'new'|'full', знак, дім карти)]. Момент — лінійно між двома полуднями (±1 доба)."""
    out = []
    for (d1, a), (_, b) in zip(skies, skies[1:]):
        ang_a = (a.moon.abs_pos - a.sun.abs_pos) % 360
        ang_b = (b.moon.abs_pos - b.sun.abs_pos) % 360
        for target, kind in ((0, "new"), (180, "full")):
            x, y = (ang_a - target) % 360, (ang_b - target) % 360
            if x > 300 and y < 60:                       # кут перейшов через ціль між двома полуднями
                frac = (360 - x) / ((y + 360 - x) or 1)
                lon = (a.moon.abs_pos + frac * ((b.moon.abs_pos - a.moon.abs_pos) % 360)) % 360
                moment = datetime(d1.year, d1.month, d1.day, 12, tzinfo=timezone.utc) + timedelta(hours=24 * frac)
                day = tr._local_day(moment)
                if start <= day < end:
                    out.append((day, kind, list(nc.SIGNS_UK)[int(lon // 30)], house(subject, lon)))
    return out


STATION_KIND = {"SR": "retro", "SD": "direct"}


def exact_stations(subject, start, end):
    """Розвороти Меркурія…Сатурна за точним моментом бібліотеки (07.12.2026, як year.stations; раніше — зміна
    прапорця retrograde між двома полуднями UTC, і день міг бути на один пізнішим).
    [(день за часом комп'ютера, планета, 'retro'|'direct', дім карти, момент UTC)]."""
    with tr._quiet():
        found = RetrogradeStationFactory.from_iso_range((start - timedelta(days=1)).isoformat(),
                                                        (end + timedelta(days=1)).isoformat()).stations
    out = []
    for s in found:
        if s.planet not in STATIONS or s.station_type not in STATION_KIND:
            continue
        moment = tr._to_utc(s.iso_utc.replace("Z", "+00:00"))
        day = tr._local_day(moment)
        if start <= day < end:
            out.append((day, s.planet, STATION_KIND[s.station_type], house(subject, s.ecliptic_longitude), moment))
    out.sort(key=lambda x: (x[4], STATIONS.index(x[1])))
    return out


def daily(subject, skies, start, end):
    """Для кожного дня: дім Місяця, дім Сонця; переходи Сонця в новий дім і точні розвороти планет."""
    days, ingress = {}, []
    previous = None
    for d, s in skies:
        info = {"moon_house": house(subject, s.moon.abs_pos), "moon_sign": s.moon.sign,
                "sun_house": house(subject, s.sun.abs_pos),
                "sky": s}
        if previous is not None and start <= d < end:
            if info["sun_house"] != previous["sun_house"]:
                ingress.append((d, info["sun_house"]))
        if start <= d < end:
            days[d] = info
        previous = info
    return days, ingress, exact_stations(subject, start, end)


def month_events(subject, start, days=DAYS):
    """Усе для календаря: {"start", "end", "days": {день: info}, "transits", "lunations", "ingress", "stations"}."""
    end = start + timedelta(days=days)
    skies = noon_skies(subject, start, days)
    per_day, ingress, stations = daily(subject, skies, start, end)
    return {"start": start, "end": end, "days": per_day, "skies": dict(skies),
            "transits": exact_transits(subject, skies, start, end),
            "lunations": lunations(subject, skies, start, end), "ingress": ingress, "stations": stations}


# --- тексти подій (texts_month.py) ----------------------------------------------------------------------------

def _role(role):
    """«…, який показує, де ви прагнете рости» — кома перед підрядним; «показує ваш напрямок» — без коми."""
    return ("показує, " if role.split()[0] in ("де", "що", "як", "куди") else "показує ") + role


def _verb(aspect, point, short=False):
    """«гармонійно торкається натального Місяця, який» (short — без «який …»: «натального Місяця»)."""
    def cut(text):
        return text.split(",")[0].split(" — ")[0] if short else text
    if aspect == "conjunction" and point in TM.POINT_ACC:
        return TM.VERB["conjunction_angle"].format(acc=cut(TM.POINT_ACC[point]))
    if aspect == "conjunction":
        return TM.VERB["conjunction"].format(inst=cut(TM.POINT_INST[point]))
    return TM.VERB[aspect].format(gen=cut(TM.POINT_GEN[point]))


def day_label(day):
    return f"{day.day} {T.MONTHS_GEN[day.month - 1]}"


def transit_item(subject, data, day, planet, aspect, point, moment, seen, used, said=None, houses=None):
    """Точний аспект планети неба до точки карти: заголовок, абзац, порада, «Чому так?»."""
    nature = NATURE[aspect]
    sky = data["skies"].get(day)
    sky_house = house(subject, getattr(sky, planet.lower()).abs_pos) if sky is not None else None
    title = tr.title_of(planet, point, aspect)
    pair = (planet, aspect, point)
    label = TM.STEPS_LABEL.format(day=day_label(day))
    if pair in seen:                                     # той самий аспект ще раз (ретроградна петля)
        text = TM.AGAIN.format(Planet=TM.NAME[planet], verb=_verb(aspect, point, short=True),
                               prev=day_label(seen[pair]))
        paragraphs, steps = [it.euphony(text)], []
    elif planet == "Mars":                               # Марс — авторський текст і порада транзитів
        paragraphs = [tr.transit_text(planet, point, nature)]
        steps = [(label, tr.step_sentence(planet, nature, used))]
    else:
        result, step = TM.RESULT[planet][point][nature]
        parts = []
        said = set() if said is None else said
        if sky_house and planet in said:                 # дім цієї планети вже названо в цей день
            parts.append(TM.SENTENCE_ASPECT_SAME.format(Planet=TM.NAME[planet], verb=_verb(aspect, point),
                                                        role=_role(TM.POINT_ROLE[point])))
            sky_house_said = True
        else:
            sky_house_said = False
        houses = {} if houses is None else houses
        if sky_house and not sky_house_said:
            first = houses.get((planet, sky_house))
            if first is None or first == day:            # уперше в місяці — повністю, далі — коротко з датою
                houses[(planet, sky_house)] = day
                parts.append(TM.SENTENCE_HOUSE.format(Planet=TM.NAME[planet], h=sky_house,
                                                      focus=TM.HOUSE_FOCUS[planet][sky_house]))
            else:
                parts.append(TM.SENTENCE_HOUSE_AGAIN.format(Planet=TM.NAME[planet], h=sky_house,
                                                            first=day_label(first)))
        if not sky_house_said:
            # без речення про дім (карта без часу народження) займенник не мав би до чого відноситися
            pronoun = TM.PRONOUN[planet] if sky_house else TM.NAME[planet]
            parts.append(TM.SENTENCE_ASPECT.format(pronoun=pronoun, verb=_verb(aspect, point),
                                                   role=_role(TM.POINT_ROLE[point])))
        said.add(planet)
        natal_house = it.point_house(subject, point) if point not in ("Ascendant", "Medium_Coeli") else None
        if natal_house and natal_house != sky_house:
            parts.append(TM.SENTENCE_NATAL.format(point=TM.NAME[point], h=natal_house,
                                                  about=TM.HOUSE_ABOUT[natal_house]))
        parts.append(TM.SENTENCE_RESULT.format(result=result))
        paragraphs = [it.euphony(" ".join(parts))]
        steps = [(label, step + ".")]
    seen.setdefault(pair, day)
    why = [W.pos(subject, point)]
    if sky is not None:
        p = getattr(sky, planet.lower())
        why.append(f"{TM.NAME[planet]} неба на полудень {day_label(day)}: {nc.fmt_pos(p.sign, p.position)}"
                   + (f", ваш {sky_house}-й дім" if sky_house else ""))
    why.append(f"Точний аспект ({TM.ASPECT[aspect]}): {moment.astimezone().strftime('%d.%m.%Y, %H:%M')} "
               "за часом цього комп'ютера")
    why.append(W.rule(f"день точного аспекту (орбіс у точці до {str(EXACT_ORB).replace('.', ',')}°), орбіс "
                      f"транзиту {tr.fmt_orb(tr.ORB)}° — як у блоці «Транзити»"))
    return {"title": title, "kind": "transit", "nature": nature, "planet": planet, "point": point,
            "aspect": aspect, "paragraphs": paragraphs, "steps": steps, "why": W.dedupe(why),
            "text": " ".join(paragraphs)}


def lunation_item(subject, day, kind, sign, h):
    loc = it.SIGN_LOC[sign]
    label = TM.STEPS_LABEL.format(day=day_label(day))
    if h is None:                     # без часу народження: дім невідомий, лише сама подія (texts_notime)
        title, text, step = ((TN.NEW_TITLE, TN.NEW_TEXT, TN.NEW_STEP) if kind == "new"
                             else (TN.FULL_TITLE, TN.FULL_TEXT, TN.FULL_STEP))
        why = [f"{'Молодик' if kind == 'new' else 'Повня'}: Місяць {loc}",
               W.rule("момент — між двома полуднями за кутом між Сонцем і Місяцем (0° — молодик, 180° — повня), "
                      "з точністю до доби; дому без часу народження немає")]
        return {"title": it.euphony(title.format(loc=loc)), "kind": "lunation", "nature": None, "lunation": kind,
                "paragraphs": [text], "steps": [(label, step)], "why": why, "text": text}
    if kind == "new":
        title = TM.NEW_TITLE.format(loc=loc, h=h)
        text = TM.NEW_LEAD.format(h=h) + " " + TM.NEW_THEN.format(start=TM.NEW_START[h])
        steps = [(label, TM.NEW_STEP[h] + ".")]
    else:
        title = TM.FULL_TITLE.format(loc=loc, h=h)
        text = TM.FULL_LEAD.format(h=h) + " " + TM.FULL_THEN.format(see=TM.FULL_SEE[h])
        steps = [(label, TM.FULL_STEP[h] + ".")]
    why = [f"{'Молодик' if kind == 'new' else 'Повня'}: Місяць {loc}, ваш {h}-й дім",
           W.rule("момент — між двома полуднями за кутом між Сонцем і Місяцем (0° — молодик, 180° — повня), "
                  "з точністю до доби")]
    return {"title": title, "kind": "lunation", "nature": None, "lunation": kind, "paragraphs": [it.euphony(text)],
            "steps": steps, "why": why, "text": text}


def ingress_item(subject, day, h):
    text = TM.INGRESS.format(h=h, focus=TM.HOUSE_FOCUS["Sun"][h])
    c = getattr(subject, f"{nc.HOUSE_ATTRS[h - 1]}_house")
    return {"title": TM.INGRESS_TITLE.format(h=h), "kind": "ingress", "nature": None,
            "paragraphs": [it.euphony(text)], "steps": [], "text": text,
            "why": [W.cusp(subject, h), W.rule("дім Сонця — на полудень за всесвітнім часом, за куспідами вашої карти")]}


def station_item(subject, day, planet, kind, h, moment=None):
    retro_word, direct_word = TM.RETRO_WORD.get(planet, ("ретроградним", "прямим"))
    word = retro_word if kind == "retro" else direct_word
    title = TM.STATION_TITLE[kind].format(planet=TM.NAME[planet], retro_word=retro_word, direct_word=direct_word)
    template = TM.STATION_RETRO if kind == "retro" else TM.STATION_DIRECT
    if h is None:                     # без часу народження — без речення про дім
        template = template.split(". {Pronoun}")[0] + "."
    text = template.format(planet=TM.NAME[planet], word=word, meaning=TM.STATION_MEANING[planet],
                           Pronoun=TM.PRONOUN[planet].capitalize(), h=h,
                           about=TM.HOUSE_ABOUT[h] if h else "")
    label = TM.STEPS_LABEL.format(day=day_label(day))
    why = []
    if moment is not None:
        why.append(f"Момент розвороту: {local_time(moment)} за часом цього комп'ютера"
                   + (f", {h}-й дім вашої карти" if h else ""))
    why.append(W.rule("момент зміни напрямку руху — за точним розрахунком бібліотеки; день — за часом цього "
                      "комп'ютера"))
    return {"title": title, "kind": "station", "nature": None, "station": kind,
            "planet": planet, "paragraphs": [it.euphony(text)], "steps": [(label, TM.STATION_STEP[kind] + ".")],
            "text": text, "why": why}


def local_time(moment):
    """«10.01.2027, 14:59» за часом комп'ютера (до 1970 р. Windows не переводить — тоді нинішнє зміщення)."""
    try:
        local = moment.astimezone()
    except (OSError, OverflowError, ValueError):
        local = moment + datetime.now().astimezone().utcoffset()
    return local.strftime("%d.%m.%Y, %H:%M")


def month_reading(subject, start, days=DAYS):
    """Календар: {"start", "end", "title", "days": [{"day", "moon_house", "moon_sign", "moon", "events"}]}."""
    if notime.of(subject) is not None:        # без часу народження: тексти й доми — для карти без домів
        subject = notime.View(subject)
    unknown = isinstance(subject, notime.View)
    data = month_events(subject, start, days)
    by_day = {d: [] for d in data["days"]}
    seen, used, said, houses = {}, set(), {}, {}
    for day, planet, aspect, point, moment in data["transits"]:
        by_day[day].append(transit_item(subject, data, day, planet, aspect, point, moment, seen, used,
                                        said.setdefault(day, set()), houses))
    for day, kind, sign, h in data["lunations"]:
        if h or unknown:
            by_day[day].append(lunation_item(subject, day, kind, sign, h))
    for day, h in data["ingress"]:
        if h:
            by_day[day].append(ingress_item(subject, day, h))
    for day, planet, kind, h, moment in data["stations"]:
        if h or unknown:
            by_day[day].append(station_item(subject, day, planet, kind, h, moment))
    order = {"lunation": 0, "station": 1, "ingress": 2, "transit": 3}
    out = []
    for d, info in sorted(data["days"].items()):
        events = sorted(by_day[d], key=lambda e: order[e["kind"]])
        out.append({"day": d, "moon_house": info["moon_house"], "moon_sign": info["moon_sign"],
                    "moon": TM.MOON_HOUSE.get(info["moon_house"], ""), "events": events})
    return {"start": data["start"], "end": data["end"], "title": TM.TITLE, "days": out,
            "no_time": TN.MONTH_NOTE if unknown else "",
            "date_text": f"{tr.fmt_day(start)} — {tr.fmt_day(data['end'] - timedelta(days=1))}"}
