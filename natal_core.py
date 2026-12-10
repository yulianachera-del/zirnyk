"""Ядро розрахунку натальної карти: офлайн-геокодування + часовий пояс + Kerykeion."""
import math
import re
from dataclasses import dataclass
from functools import lru_cache
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo, available_timezones

import tz_history
import chart_lang
import chart_style

import geonamescache
from timezonefinder import TimezoneFinder
from kerykeion import (
    AstrologicalSubjectFactory,
    AspectsFactory,
    ChartDataFactory,
    ChartDrawer,
)

_tf = TimezoneFinder()

HOUSE_SYSTEMS = {
    "Плацидус": "P",
    "Кох": "K",
    "Рівнодомна (Equal)": "A",
    "Цілі знаки (Whole Sign)": "W",
    "Регіомонтан": "R",
    "Кампанус": "C",
}


@lru_cache(maxsize=1)
def _cities():
    gc = geonamescache.GeonamesCache(min_city_population=15000)
    countries = gc.get_countries()
    out = []
    for c in gc.get_cities().values():
        out.append({
            "name": c["name"],
            "alt": [a for a in c.get("alternatenames", []) if a],
            "country": countries.get(c["countrycode"], {}).get("name", c["countrycode"]),
            "cc": c["countrycode"],
            "admin1": c.get("admin1code"),
            "lat": c["latitude"],
            "lng": c["longitude"],
            "pop": c["population"],
            "tz": c.get("timezone"),
        })
    return out


def search_cities(query: str, limit: int = 15):
    """Пошук міста за назвою (в тому числі українською/російською, якщо є в alternatenames)."""
    q = query.strip().lower()
    if len(q) < 2:
        return []
    exact, partial = [], []
    for c in _cities():
        names = [c["name"].lower()] + [a.lower() for a in c["alt"]]
        if q in names:
            exact.append(c)
        elif any(n.startswith(q) for n in names):
            partial.append(c)
    res = sorted(exact, key=lambda c: -c["pop"]) + sorted(partial, key=lambda c: -c["pop"])
    return res[:limit]


_HEMI = {"n": 1, "пн": 1, "s": -1, "пд": -1, "e": 1, "сх": 1, "w": -1, "зх": -1}
_HEMI_RE = r"(пн|пд|сх|зх|[nsew])"
COORD_HELP = "Приклади: «49.5535, 25.5948» або «49°33′13″N 25°35′41″E»."


def parse_coordinates(text: str):
    """Розбирає координати, введені вручну. Повертає (широта, довгота) у градусах.

    Розуміє десяткові градуси («49.5535, 25.5948», «49,5535 25,5948») і градуси-хвилини-секунди
    з позначками півкуль (N/S/E/W або пн/пд/сх/зх)."""
    raw = (text or "").strip().lower().replace("−", "-").replace("–", "-")
    if not raw:
        raise ValueError("Введіть координати. " + COORD_HELP)
    hemis = re.findall(_HEMI_RE, raw)
    if hemis:
        parts = [p for p in re.split(_HEMI_RE, raw) if p and p.strip(" ,;.")]
        values = {}
        pending = None
        for part in parts:
            if part in _HEMI:
                axis = "lat" if part in ("n", "s", "пн", "пд") else "lng"
                if pending is None:
                    values[axis] = (None, _HEMI[part])       # півкуля перед числами: «N 49 33 13»
                else:
                    values[axis] = (pending, _HEMI[part])
                    pending = None
            else:
                nums = [float(n.replace(",", ".")) for n in re.findall(r"\d+(?:[.,]\d+)?", part)]
                if not nums:
                    continue
                unfilled = [a for a, (v, _) in values.items() if v is None]
                if unfilled:
                    values[unfilled[0]] = (nums, values[unfilled[0]][1])
                else:
                    pending = nums
        if set(values) != {"lat", "lng"} or any(v is None for v, _ in values.values()):
            raise ValueError("Не можу розібрати координати. " + COORD_HELP)

        def to_deg(nums, sign):
            if len(nums) > 3 or any(n >= 60 for n in nums[1:]):
                raise ValueError("Хвилини й секунди мають бути меншими за 60. " + COORD_HELP)
            return sign * sum(n / 60 ** i for i, n in enumerate(nums))
        lat, lng = to_deg(*values["lat"]), to_deg(*values["lng"])
    else:
        cleaned = re.sub(r"[;\s]+", " ", raw)
        if re.fullmatch(r"-?\d+,\d+ ?,? ?-?\d+,\d+", cleaned) and cleaned.count(",") in (2, 3):
            # десяткові коми: «49,5535 25,5948» або «49,5535, 25,5948»
            a, b = re.findall(r"-?\d+,\d+", cleaned)
            nums = [float(a.replace(",", ".")), float(b.replace(",", "."))]
        else:
            nums = [float(n) for n in re.findall(r"-?\d+(?:\.\d+)?", cleaned.replace(",", " "))]
        if len(nums) != 2:
            raise ValueError("Потрібно рівно два числа: широта і довгота. " + COORD_HELP)
        lat, lng = nums
    if not -90 <= lat <= 90:
        raise ValueError(f"Широта має бути від −90 до 90, а введено {lat:g}. Можливо, широту й довготу переплутано місцями.")
    if not -180 <= lng <= 180:
        raise ValueError(f"Довгота має бути від −180 до 180, а введено {lng:g}.")
    return lat, lng


def distance_km(lat1, lng1, lat2, lng2) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    a = math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(math.radians(lng2 - lng1) / 2) ** 2
    return 6371.0 * 2 * math.asin(math.sqrt(a))


def nearest_city(lat: float, lng: float):
    """Найближче місто з бази та відстань до нього в кілометрах."""
    best = min(_cities(), key=lambda c: distance_km(lat, lng, c["lat"], c["lng"]))
    return best, distance_km(lat, lng, best["lat"], best["lng"])


NEAR_REGION_KM = 100   # до такої відстані вважаємо, що місце в тій самій країні й області, що й найближче місто
NEAR_CITY_KM = 30      # до такої відстані застосовуємо й «іменні» історичні правила найближчого міста


def custom_place(lat: float, lng: float, label: str = ""):
    """Місце за координатами (для сіл, яких немає в базі). Країну й область бере з найближчого міста."""
    near, km = nearest_city(lat, lng)
    close = km <= NEAR_REGION_KM
    return {
        "name": (label or "").strip() or f"{lat:.4f}, {lng:.4f}",
        "alt": [], "pop": 0, "tz": None, "custom": True,
        "country": near["country"] if close else "", "cc": near["cc"] if close else "XX",
        "admin1": near["admin1"] if close else None,
        "lat": lat, "lng": lng,
        "rule_name": near["name"] if km <= NEAR_CITY_KM else None,
        "near_name": near["name"], "near_country": near["country"], "near_km": km,
    }


def tz_for(lat: float, lng: float) -> str:
    tz = _tf.timezone_at(lat=lat, lng=lng)
    if not tz:
        raise ValueError("Не вдалося визначити часовий пояс для цих координат")
    return tz


def utc_offset_info(dt_naive: datetime, tz_name: str):
    """Повертає зміщення від UTC на момент народження та прапорець неоднозначності/неіснуючого часу."""
    tz = ZoneInfo(tz_name)
    a = dt_naive.replace(tzinfo=tz, fold=0)
    b = dt_naive.replace(tzinfo=tz, fold=1)
    off0, off1 = a.utcoffset(), b.utcoffset()
    warn = None
    if off0 != off1:
        # Ambiguous (осінній перехід) або неіснуючий (весняний) час
        rt = a.astimezone(ZoneInfo("UTC")).astimezone(tz).replace(tzinfo=None)
        if rt != dt_naive:
            warn = "Цей місцевий час не існував (перехід на літній час). Перевірте дані."
        else:
            warn = "Цей місцевий час повторювався двічі (перехід з літнього часу). Уточніть, до чи після переходу."
    return off0, warn


def local_time_status(dt_naive: datetime, tz_name: str) -> str:
    """'ok' — звичайний час; 'gap' — такого часу не існувало; 'fold' — час повторювався двічі."""
    tz = ZoneInfo(tz_name)
    a = dt_naive.replace(tzinfo=tz, fold=0)
    b = dt_naive.replace(tzinfo=tz, fold=1)
    if a.utcoffset() == b.utcoffset():
        return "ok"
    rt = a.astimezone(ZoneInfo("UTC")).astimezone(tz).replace(tzinfo=None)
    return "gap" if rt != dt_naive else "fold"


def fold_offsets(dt_naive: datetime, tz_name: str):
    """Для повторюваного часу: (зміщення першого разу, зміщення другого разу)."""
    tz = ZoneInfo(tz_name)
    return (dt_naive.replace(tzinfo=tz, fold=0).utcoffset(),
            dt_naive.replace(tzinfo=tz, fold=1).utcoffset())


@dataclass
class TimeResolution:
    """Результат визначення часу: яке зміщення від UTC діяло в місті на момент народження і чому."""
    status: str                 # 'ok' | 'gap' (часу не існувало) | 'fold' (час був двічі, потрібен вибір)
    offset: object              # timedelta або None, якщо status не дозволяє визначити
    tz_name: str                # зона IANA, за історією якої пораховано
    base_tz: str                # сучасна зона міста
    label: str                  # підпис для інтерфейсу
    note: str = None            # пояснення, якщо застосовано історичне правило
    approximate: bool = False   # дані приблизні (воєнні роки, зміна влади)
    fold_offsets: tuple = None  # для 'fold': (перший раз, другий раз)
    source: str = "auto"        # 'auto' | 'history' | 'lmt' | 'manual'


def fmt_offset(offset) -> str:
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "−"
    h, rest = divmod(abs(total), 3600)
    m, s = divmod(rest, 60)
    return f"UTC{sign}{h}:{m:02d}" + (f":{s:02d}" if s else "")


def local_mean_time_offset(lng: float) -> timedelta:
    """Місцевий сонячний час за довготою міста: 4 хвилини на кожен градус."""
    return timedelta(seconds=round(lng * 240))


def resolve_time(city, dt_naive: datetime, first_occurrence=None, manual_tz=None, manual_offset=None) -> TimeResolution:
    """Визначає зміщення від UTC для міста й місцевого часу з урахуванням історичних правил.

    manual_offset (timedelta) або manual_tz (назва зони IANA) вимикають автоматику."""
    base = tz_for(city["lat"], city["lng"])
    if manual_offset is not None:
        return TimeResolution("ok", manual_offset, base, base, f"вручну: {fmt_offset(manual_offset)}", source="manual")

    tz_history.init(_cities())
    rule = None if manual_tz else tz_history.find_rule(city, dt_naive.date())
    zone = manual_tz or (rule.zone if rule else base)
    res = TimeResolution("ok", None, zone, base, zone,
                         note=rule.note if rule else None, approximate=bool(rule and rule.approximate),
                         source="manual" if manual_tz else ("history" if rule else "auto"))
    if rule:
        res.label = f"{zone} (історичне правило)"
        res.note = f"Сучасна зона міста {base}, але {rule.note}. Тому час пораховано за зоною {zone}."

    abbr = dt_naive.replace(tzinfo=ZoneInfo(zone)).tzname()
    if not manual_tz and (abbr == "LMT" or (zone, abbr) in tz_history.CITY_MEAN_TIME):
        res.offset = local_mean_time_offset(city["lng"])
        res.source = "lmt"
        res.label = "місцевий сонячний час"
        res.note = ("У той час поясного часу тут ще не було: кожне місто жило за власним сонячним часом. "
                    f"Тому взято місцевий середній час за довготою міста ({fmt_offset(res.offset)}).")
        return res

    res.status = local_time_status(dt_naive, zone)
    if res.status == "ok":
        res.offset = dt_naive.replace(tzinfo=ZoneInfo(zone)).utcoffset()
    elif res.status == "fold":
        res.fold_offsets = fold_offsets(dt_naive, zone)
        if first_occurrence is not None:
            res.offset = res.fold_offsets[0] if first_occurrence else res.fold_offsets[1]
    return res


MAX_MANUAL_OFFSET = 14 * 60 + 59          # хвилини: стільки дозволяє форма


def clean_tz(saved):
    """Часовий пояс зі збереженого запису: {"zone": назва} або {"offset": хвилини від UTC}, і {"second": True} —
    другий раз повтореної години. Порожньо — автоматично. Невідоме чи пошкоджене значення не враховується."""
    out = {}
    if not isinstance(saved, dict):
        return out
    zone, offset = saved.get("zone"), saved.get("offset")
    if type(offset) is int and abs(offset) <= MAX_MANUAL_OFFSET:
        return {"offset": offset}               # готове зміщення: повтореної години для нього не буває
    if isinstance(zone, str) and zone in all_timezones():
        out["zone"] = zone
    if saved.get("second") is True:
        out["second"] = True
    return out


def resolve_saved_time(city, dt_naive: datetime, saved):
    """Час карти зі збереженого запису — з тим самим поясом, з яким її будували у формі."""
    tz = clean_tz(saved)
    return resolve_time(city, dt_naive, first_occurrence=not tz.get("second"), manual_tz=tz.get("zone"),
                        manual_offset=timedelta(minutes=tz["offset"]) if "offset" in tz else None)


def old_style_warning(city, dt_naive: datetime):
    tz_history.init(_cities())
    return tz_history.old_style_warning(city, dt_naive.date())


POLAR_CIRCLE_LAT = 66.56
POLAR_UNDEFINED_SYSTEMS = {"P", "K"}


def polar_house_fallback(lat: float, house_system: str) -> bool:
    """True, якщо обрана система домів не існує на цій широті (бібліотека рахує Порфирія)."""
    return abs(lat) > POLAR_CIRCLE_LAT and house_system in POLAR_UNDEFINED_SYSTEMS


def build_chart(name, dt_naive, lat, lng, tz_name, house_system="P", city="", nation="", lang="UA", theme="site",
                first_occurrence=None, utc_offset=None, draw=True):
    """draw=False — лише положення й аспекти, без малюнка (для карт «без часу» на краях дня, notime.py).
    first_occurrence потрібен лише для повторюваного часу: True — перший раз (ще літній час), False — другий.
    utc_offset (timedelta) — готове зміщення від UTC з resolve_time; тоді tz_name лишається тільки підписом."""
    extra = {}
    if utc_offset is not None:
        extra["_lmt_offset_seconds"] = int(utc_offset.total_seconds())
    else:
        status = local_time_status(dt_naive, tz_name)
        if status == "gap":
            raise ValueError("Цей місцевий час не існував (годинник перевели вперед). Перевірте час народження.")
        if status == "fold":
            if first_occurrence is None:
                raise ValueError("Цей місцевий час повторювався двічі. Вкажіть, до чи після переведення годинника.")
            extra["is_dst"] = bool(first_occurrence)
    subject = AstrologicalSubjectFactory.from_birth_data(
        **extra,
        name=name,
        year=dt_naive.year, month=dt_naive.month, day=dt_naive.day,
        hour=dt_naive.hour, minute=dt_naive.minute,
        lat=lat, lng=lng, tz_str=tz_name,
        city=city or "Custom", nation=nation or "XX",
        online=False,
        houses_system_identifier=house_system,
        active_points=ACTIVE_POINTS,
    )
    aspects = AspectsFactory.single_chart_aspects(subject).aspects   # лише 5 основних — як і раніше
    if not draw:
        return subject, aspects, None
    chart_data = wheel_chart_data(subject)
    drawer = ChartDrawer(chart_data=chart_data, theme=chart_style.drawer_theme(theme), **chart_lang.drawer_options(lang))
    svg = chart_style.apply(drawer.generate_svg_string(), theme)
    return subject, aspects, svg


# --- Мінорні аспекти: квінтиль і напівсекстиль (02.12.2026, погоджено з користувачкою) -----------------------
# Рахує бібліотека (той самий AspectsFactory, лише явний перелік active_aspects). Окремий список: основні аспекти,
# а з ними й усі наявні тлумачення, не змінюються. Орбіс однаковий для всіх точок, без розширення для світил.
MINOR = ("quintile", "semi-sextile")
MINOR_ORB = 1.5
MINOR_POINTS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
                "Ascendant", "Medium_Coeli"]
MINOR_ACTIVE = [{"name": name, "orb": MINOR_ORB} for name in MINOR]


def minor_aspects(subject):
    """Квінтилі й напівсекстилі між 10 планетами, Асцендентом і MC (без пари Асцендент–MC), за точністю."""
    found = AspectsFactory.single_chart_aspects(subject, active_points=MINOR_POINTS, active_aspects=MINOR_ACTIVE).aspects
    out = [a for a in found if a.aspect in MINOR and {a.p1_name, a.p2_name} != {"Ascendant", "Medium_Coeli"}]
    return sorted(out, key=lambda a: abs(a.orbit))


def wheel_chart_data(subject):
    """Дані для кола: ті самі аспекти, що в таблицях і текстах, — основні з типовими орбісами AspectsFactory і
    мінорні з minor_aspects (без Хірона, вузла, Ліліт, Десцендента та IC).
    Правка користувачки 02.12.2026: раніше ChartDataFactory для кола розширював орбіс Сонця й Місяця на 1,5°,
    і на колі були лінії, яких немає в таблиці (на контрольній карті — Сонце–Сатурн 7,14° і Сонце–Хірон 5,30°).
    Тепер розширення немає (point_orb_adjustments={}), як і в AspectsFactory, з якого беруться таблиці й тексти."""
    from kerykeion.settings.config_constants import DEFAULT_ACTIVE_ASPECTS
    data = ChartDataFactory.create_natal_chart_data(subject, active_aspects=list(DEFAULT_ACTIVE_ASPECTS) + MINOR_ACTIVE,
                                                    point_orb_adjustments={})
    keep = {(frozenset((a.p1_name, a.p2_name)), a.aspect) for a in minor_aspects(subject)}
    aspects = [a for a in data.aspects
               if a.aspect not in MINOR or (frozenset((a.p1_name, a.p2_name)), a.aspect) in keep]
    return data.model_copy(update={"aspects": aspects})


def minor_table(subject):
    """Рядки таблиці «Мінорні аспекти» — у тому самому вигляді, що й основні."""
    import notime
    info = notime.of(subject)
    if info is not None:                # без часу народження — лише ті, що тримаються весь проміжок
        return aspects_table(info["minor"], major_only=False, ranges=_minor_ranges(info))
    return aspects_table(minor_aspects(subject), major_only=False)


def _minor_ranges(info):
    import notime
    lists = [minor_aspects(s) for s in info["subjects"]]
    keys = {notime.key(a) for a in info["minor"]}
    return {k: (min(abs(a.orbit) for lst in lists for a in lst if notime.key(a) == k),
                max(abs(a.orbit) for lst in lists for a in lst if notime.key(a) == k)) for k in keys}


def natal_wheel(subject, lang="UA", theme="site"):
    """Лише коло карти, без списків і сітки аспектів (вони й так є в таблицях) — для показу на сторінці:
    на вузькому екрані такий малюнок лишається великим і читабельним. Повна карта — для SVG і PDF."""
    chart_data = wheel_chart_data(subject)
    drawer = ChartDrawer(chart_data=chart_data, theme=chart_style.drawer_theme(theme), **chart_lang.drawer_options(lang))
    return chart_style.apply(drawer.generate_wheel_only_svg_string(), theme)


def build_chart_for_city(name, dt_naive, city, resolution=None, **kwargs):
    """Зручна обгортка: сама визначає історичний час міста і будує карту."""
    res = resolution or resolve_time(city, dt_naive)
    if res.status == "gap":
        raise ValueError("Цей місцевий час не існував (годинник перевели вперед). Перевірте час народження.")
    if res.offset is None:
        raise ValueError("Цей місцевий час повторювався двічі. Вкажіть, до чи після переведення годинника.")
    # для підпису на колі — назва для показу (наприклад, «Київ»), якщо є; правила часу вже взято за базою
    return build_chart(name, dt_naive, city["lat"], city["lng"], res.tz_name, city=city.get("display") or city["name"],
                       nation=city["cc"],
                       utc_offset=res.offset, **kwargs)


@lru_cache(maxsize=1)
def all_timezones():
    return sorted(available_timezones())


ACTIVE_POINTS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus",
                 "Neptune", "Pluto", "Mean_North_Lunar_Node", "Chiron", "Mean_Lilith",
                 "Ascendant", "Medium_Coeli", "Descendant", "Imum_Coeli"]

PLANET_UK = {"Sun": "Сонце", "Moon": "Місяць", "Mercury": "Меркурій", "Venus": "Венера", "Mars": "Марс",
             "Jupiter": "Юпітер", "Saturn": "Сатурн", "Uranus": "Уран", "Neptune": "Нептун", "Pluto": "Плутон",
             "Mean_North_Lunar_Node": "Північний вузол", "Chiron": "Хірон", "Mean_Lilith": "Ліліт",
             "Ascendant": "Асцендент", "Medium_Coeli": "MC", "Descendant": "Descendant", "Imum_Coeli": "IC"}
PLANET_UK["Descendant"] = "Десцендент"

PLANET_ATTRS = [
    ("Сонце", "sun"), ("Місяць", "moon"), ("Меркурій", "mercury"), ("Венера", "venus"),
    ("Марс", "mars"), ("Юпітер", "jupiter"), ("Сатурн", "saturn"), ("Уран", "uranus"),
    ("Нептун", "neptune"), ("Плутон", "pluto"), ("Північний вузол (серед.)", "mean_north_lunar_node"),
    ("Хірон", "chiron"), ("Ліліт (серед.)", "mean_lilith"),
    ("Асцендент", "ascendant"), ("MC (середина неба)", "medium_coeli"),
]
HOUSE_ATTRS = ["first", "second", "third", "fourth", "fifth", "sixth", "seventh",
               "eighth", "ninth", "tenth", "eleventh", "twelfth"]

HOUSE_NUM = {f"{n}_House": i for i, n in enumerate(
    ["First", "Second", "Third", "Fourth", "Fifth", "Sixth", "Seventh", "Eighth", "Ninth", "Tenth", "Eleventh", "Twelfth"], 1)}
HOUSE_NUM.update({f"{n} House": i for n, i in [(k.replace("_House", ""), v) for k, v in HOUSE_NUM.items()]})

SIGNS_UK = {"Ari": "Овен", "Tau": "Телець", "Gem": "Близнюки", "Can": "Рак", "Leo": "Лев",
            "Vir": "Діва", "Lib": "Терези", "Sco": "Скорпіон", "Sag": "Стрілець",
            "Cap": "Козеріг", "Aqu": "Водолій", "Pis": "Риби"}
ASPECTS_UK = {"conjunction": "з'єднання", "opposition": "опозиція", "trine": "тригон",
              "square": "квадрат", "sextile": "секстиль", "quintile": "квінтиль",
              "semi-sextile": "напівсекстиль", "semi-square": "напівквадрат",
              "sesquiquadrate": "полуторний квадрат", "biquintile": "біквінтиль",
              "quincunx": "квінконс"}


def fmt_pos(sign_abbr, deg):
    d = int(deg)
    m = int(round((deg - d) * 60))
    if m == 60:
        d, m = d + 1, 0
    return f"{d}°{m:02d}′ {SIGNS_UK.get(sign_abbr, sign_abbr)}"


def planets_table(subject):
    import notime
    info = notime.of(subject)
    rows = []
    for label, attr in PLANET_ATTRS:
        p = getattr(subject, attr, None)
        if p is None or (info is not None and attr in ("ascendant", "medium_coeli")):
            continue
        retro = " ℞" if getattr(p, "retrograde", False) else ""
        position = fmt_pos(p.sign, p.position)
        if info is not None and attr == "moon":     # без часу: Місяць — від початку до кінця проміжку
            first, last = (getattr(x, "moon") for x in (info["subjects"][0], info["subjects"][2]))
            position = fmt_pos(first.sign, first.position) + " – " + fmt_pos(last.sign, last.position)
        row = {"Об'єкт": label, "Позиція": position + retro}
        if info is None:                 # без часу народження колонки «Дім» немає
            row["Дім"] = HOUSE_NUM.get(str(getattr(p, "house", "") or ""), "")
        rows.append(row)
    return rows


def houses_table(subject):
    import notime
    if notime.of(subject) is not None:       # без часу народження куспідів немає
        return []
    rows = []
    for i, attr in enumerate(HOUSE_ATTRS, 1):
        h = getattr(subject, f"{attr}_house")
        rows.append({"Дім": i, "Куспід": fmt_pos(h.sign, h.position)})
    return rows


MAJOR = {"conjunction", "opposition", "trine", "square", "sextile"}


def aspects_table(aspects, major_only=True, ranges=None):
    """ranges — {(p1, аспект, p2): (найменший, найбільший орбіс)}: карта без часу, орбіс за проміжок (notime.py)."""
    rows = []
    for a in aspects:
        if major_only and a.aspect not in MAJOR:
            continue
        orb = f"{abs(a.orbit):.2f}°"
        if ranges and (a.p1_name, a.aspect, a.p2_name) in ranges:
            lo, hi = ranges[(a.p1_name, a.aspect, a.p2_name)]
            orb = f"{lo:.2f}–{hi:.2f}°" if f"{lo:.2f}" != f"{hi:.2f}" else f"{lo:.2f}°"
        rows.append({"Планета 1": PLANET_UK.get(a.p1_name, a.p1_name), "Аспект": ASPECTS_UK.get(a.aspect, a.aspect),
                     "Планета 2": PLANET_UK.get(a.p2_name, a.p2_name), "Орб": orb})
    return rows
