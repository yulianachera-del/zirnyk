"""Карта «без часу народження» (09.12.2026, варіант А, погоджено з користувачкою; зразок —
`Natal project\\Без_часу_народження_зразок_2026-12-09.md`).

Без часу відомий лише день (або його половина, якщо людина знає, до чи після переходу Місяця в інший знак).
Карту рахує бібліотека тричі — на початку, у середині й наприкінці цього проміжку, — і показується лише те, що
однакове в усіх трьох. Тут нічого не рахується самостійно: лише порівнюються готові положення й аспекти бібліотеки
(та пошук моменту зміни знака поділом проміжку навпіл, з положеннями від бібліотеки).

`mark(subject, info)` прив'язує дані до карти середини проміжку; `of(subject)` повертає їх (None — час відомий).
Тексти тлумачення отримують `View(subject)`: та сама карта, але без домів, Асцендента, MC і куспідів."""
import datetime as dt
import re

import natal_core as nc
import texts_notime as TN

ANGLE_POINTS = {"Ascendant", "Medium_Coeli", "Descendant", "Imum_Coeli"}
TEN = ["sun", "moon", "mercury", "venus", "mars", "jupiter", "saturn", "uranus", "neptune", "pluto"]
DAY_START, DAY_END = dt.time(0, 0), dt.time(23, 59)
HIDDEN = {"ascendant", "descendant", "medium_coeli", "imum_coeli", "houses_names_list"}

_INFO = {}          # id(карти середини) → дані «без часу»; карти живуть у session_state, тож id стабільний


# ------------------------------------------------------------------ запис у полі «time»

PRESETS = {"night": (dt.time(0, 0), dt.time(5, 59)), "morning": (dt.time(6, 0), dt.time(11, 59)),
           "afternoon": (dt.time(12, 0), dt.time(17, 59)), "evening": (dt.time(18, 0), dt.time(23, 59))}


def _hm(t):
    return t.strftime("%H:%M")


def effective(half=None, at=None, span=None):
    """Час початку й кінця проміжку: span (приблизний час) або увесь день, звужений вибором «до / після»."""
    start, end = span or (DAY_START, DAY_END)
    if half == "before" and at:
        end = (dt.datetime.combine(dt.date(2000, 1, 1), at) - dt.timedelta(minutes=1)).time()
    elif half == "after" and at:
        start = at
    return start, end


def time_value(half=None, at=None, span=None):
    """Що записати в поле «time» історії: «час невідомий», «до 13:20», «після 13:20» або «між 06:00 і 11:59»
    (приблизний час, 10.12.2026: проміжок записується вже звуженим, тож запис самодостатній)."""
    if span and tuple(span) != (DAY_START, DAY_END):
        start, end = effective(half, at, span)
        return TN.RANGE_VALUE.format(start=_hm(start), end=_hm(end))
    if half == "before" and at:
        return TN.BEFORE.format(time=at.strftime("%H:%M"))
    if half == "after" and at:
        return TN.AFTER.format(time=at.strftime("%H:%M"))
    return TN.UNKNOWN


def parse(text):
    """Поле «time» запису: None — звичайний час; інакше {"half": None | "before" | "after", "at": time | None}."""
    text = (text or "").strip()
    if text == TN.UNKNOWN:
        return {"half": None, "at": None}
    m = re.fullmatch(re.escape(TN.RANGE_VALUE).replace(r"\{start\}", r"(\d\d):(\d\d)")
                     .replace(r"\{end\}", r"(\d\d):(\d\d)"), text)
    if m:
        a, b, c, d = map(int, m.groups())
        return {"half": None, "at": None, "span": (dt.time(a, b), dt.time(c, d))}
    for half, pattern in (("before", TN.BEFORE), ("after", TN.AFTER)):
        m = re.fullmatch(re.escape(pattern).replace(r"\{time\}", r"(\d\d):(\d\d)"), text)
        if m:
            return {"half": half, "at": dt.time(int(m.group(1)), int(m.group(2)))}
    return None


def is_unknown(text):
    return parse(text) is not None


# ------------------------------------------------------------------ розрахунок

def _build(name, moment, city, res, **kwargs):
    return nc.build_chart_for_city(name, moment, city, resolution=res, draw=False, **kwargs)[:2]


def sign_change(date, city, res, attr, start=DAY_START, end=DAY_END, **kwargs):
    """Момент (time), коли точка attr змінює знак між start і end цього дня, і знаки до й після; або None.
    Положення — бібліотеки; момент шукається поділом навпіл до хвилини."""
    lo, hi = dt.datetime.combine(date, start), dt.datetime.combine(date, end)
    first = getattr(_build("x", lo, city, res, **kwargs)[0], attr).sign
    last = getattr(_build("x", hi, city, res, **kwargs)[0], attr).sign
    if first == last:
        return None
    while hi - lo > dt.timedelta(minutes=1):
        mid = lo + (hi - lo) / 2
        mid = mid.replace(second=0, microsecond=0)
        if mid <= lo:
            break
        if getattr(_build("x", mid, city, res, **kwargs)[0], attr).sign == first:
            lo = mid
        else:
            hi = mid
    return {"attr": attr, "time": hi.time(), "before": first, "after": last}


def choice_for(date, city, res, start=DAY_START, end=DAY_END, **kwargs):
    """Перехід для вибору «до / після» у формі (у межах проміжку): Місяць, а якщо він знака не міняв — Сонце."""
    for attr in ("moon", "sun"):
        change = sign_change(date, city, res, attr, start, end, **kwargs)
        if change:
            return change
    return None


def window(date, half=None, at=None, span=None):
    """Проміжок (початок, кінець) за вибором людини."""
    start, end = effective(half, at, span)
    return dt.datetime.combine(date, start), dt.datetime.combine(date, end)


def middle(start, end):
    if start.time() == DAY_START and end.time() == DAY_END:
        return dt.datetime.combine(start.date(), dt.time(12, 0))
    mid = start + (end - start) / 2
    return mid.replace(second=0, microsecond=0)


def key(a):
    return (a.p1_name, a.aspect, a.p2_name)


def stable(lists):
    """Аспекти, що є в усіх картах проміжку, без Асцендента, MC, Десцендента й IC. Повертає (аспекти середньої
    карти, {ключ: (найменший, найбільший орбіс)})."""
    keys = [{key(a): abs(a.orbit) for a in asp if not ({a.p1_name, a.p2_name} & ANGLE_POINTS)} for asp in lists]
    common = set(keys[0]).intersection(*keys[1:])
    mid = lists[len(lists) // 2]
    ranges = {k: (min(d[k] for d in keys), max(d[k] for d in keys)) for k in common}
    return [a for a in mid if key(a) in common], ranges


def prepare(name, date, city, res, half=None, at=None, span=None, **kwargs):
    """Три карти проміжку (початок, середина, кінець) і все, що з них випливає. Повертає (карта середини, дані).
    span — приблизний час (початок, кінець) того самого дня; None — увесь день."""
    if span and tuple(span) == (DAY_START, DAY_END):
        span = None
    start, end = window(date, half, at, span)
    mid = middle(start, end)
    subjects, aspect_lists = [], []
    for moment in (start, mid, end):
        s, asp = _build(name, moment, city, res, **kwargs)
        subjects.append(s)
        aspect_lists.append(asp)
    aspects, ranges = stable(aspect_lists)
    changes = {}
    for attr in TEN:
        if getattr(subjects[0], attr).sign != getattr(subjects[2], attr).sign:
            changes[attr] = sign_change(date, city, res, attr, start.time(), end.time(), **kwargs)
    minor = [nc.minor_aspects(s) for s in subjects]
    minor_keys = set.intersection(*[{key(a) for a in m if not ({a.p1_name, a.p2_name} & ANGLE_POINTS)} for m in minor])
    info = {"build": (name, city, res, kwargs), "start": start, "end": end, "mid": mid, "half": half, "at": at, "span": span, "date": date,
            "subjects": subjects, "aspect_lists": aspect_lists, "aspects": aspects, "ranges": ranges,
            "changes": changes, "minor": [a for a in minor[1] if key(a) in minor_keys],
            "moon_range": (subjects[0].moon.abs_pos, subjects[2].moon.abs_pos)}
    return subjects[1], info


def mark(subject, info):
    _INFO[id(subject)] = (subject, info)
    if len(_INFO) > 64:                       # старі карти, яких уже немає в session_state
        for k in list(_INFO)[:-64]:
            _INFO.pop(k, None)
    return subject


def of(subject):
    """Дані «без часу» для карти (або для View над нею); None — час народження відомий."""
    if isinstance(subject, View):
        subject = subject._s
    found = _INFO.get(id(subject))
    return found[1] if found and found[0] is subject else None


# ------------------------------------------------------------------ карта без домів для текстів

class View:
    """Та сама карта, але без того, що залежить від часу: точки без домів, без Асцендента, MC і куспідів.
    Лише для текстів проєкту — у функції бібліотеки передавати справжню карту."""
    no_time = True

    def __init__(self, subject):
        self._s = subject

    def __getattr__(self, name):
        if name in HIDDEN or name.endswith("_house"):
            raise AttributeError(name)
        value = getattr(self._s, name)
        if hasattr(value, "abs_pos") and hasattr(value, "house") and hasattr(value, "model_copy"):
            return value.model_copy(update={"house": None})
        return value


def view(subject):
    return subject if isinstance(subject, View) else View(subject)


def no_time(subject):
    return isinstance(subject, View) or of(subject) is not None


# ------------------------------------------------------------------ підписи

def fmt_orb(x):
    return f"{x:.1f}".replace(".", ",")


def orb_range(info, a):
    lo, hi = info["ranges"][key(a)]
    return f"{fmt_orb(lo)}–{fmt_orb(hi)}°" if fmt_orb(lo) != fmt_orb(hi) else f"{fmt_orb(lo)}°"


def mid_text(info):
    if info["mid"].time() == dt.time(12, 0):
        return TN.MID_NOON
    return info["mid"].strftime("%H:%M")


def value_of(info):
    """Поле «time» запису для вже порахованої карти без часу."""
    return time_value(info["half"], info["at"], info.get("span"))


def moon_span(info):
    """Скільки проходить Місяць за проміжок — різниця двох довгот бібліотеки, «3,2°»."""
    lo, hi = info["moon_range"]
    return fmt_orb((hi - lo) % 360) + "°"


def span_text(info):
    date = info["date"].strftime("%d.%m.%Y")
    if info.get("span"):
        return TN.SPAN_RANGE.format(date=date, start=_hm(info["start"]), end=_hm(info["end"]))
    if info["half"] == "before":
        return TN.SPAN_BEFORE.format(date=date, time=info["at"].strftime("%H:%M"))
    if info["half"] == "after":
        return TN.SPAN_AFTER.format(date=date, time=info["at"].strftime("%H:%M"))
    return TN.SPAN_DAY.format(date=date)


def banner(info):
    return TN.BANNER.format(span=span_text(info), mid=mid_text(info))


def phase_index(s):
    """Номер фази Місяця (8 по 45°, як у chart_base.lunar_phase) з довгот бібліотеки."""
    return int((s.moon.abs_pos - s.sun.abs_pos) % 360 // 45)


def phase_change(info):
    """Момент (time) зміни фази Місяця в проміжку і фази до й після; None — фаза однакова."""
    first, last = (phase_index(x) for x in (info["subjects"][0], info["subjects"][2]))
    if first == last:
        return None
    name, city, res, kwargs = info["build"]
    lo, hi = info["start"], info["end"]
    while hi - lo > dt.timedelta(minutes=1):
        mid = (lo + (hi - lo) / 2).replace(second=0, microsecond=0)
        if mid <= lo:
            break
        if phase_index(_build(name, mid, city, res, **kwargs)[0]) == first:
            lo = mid
        else:
            hi = mid
    return {"time": hi.time(), "before": first, "after": last}


# ------------------------------------------------------------------ коло

NO_POINTS = ANGLE_POINTS
DROP_NODES = ("Cusp", "HouseNumber", "HouseSector")


def _drop_groups(svg, node):
    """Прибирає з малюнка бібліотеки групи <g kr:node='node' …>…</g> (з вкладеними <g>)."""
    out, pos = [], 0
    marker = f"<g kr:node='{node}'"
    while True:
        start = svg.find(marker, pos)
        if start < 0:
            out.append(svg[pos:])
            return "".join(out)
        out.append(svg[pos:start])
        depth, i = 0, start
        while True:
            nxt_open, nxt_close = svg.find("<g", i + 1), svg.find("</g>", i + 1)
            if depth == 0 and i == start:
                depth = 1
            if nxt_open != -1 and nxt_open < nxt_close:
                depth += 1
                i = nxt_open
            else:
                depth -= 1
                i = nxt_close
                if depth == 0:
                    pos = nxt_close + len("</g>")
                    break


def strip_svg(svg):
    """Прибирає з малюнка бібліотеки доми, номери домів і кути карти (Асцендент, MC, Десцендент, IC)."""
    for node in DROP_NODES:
        svg = _drop_groups(svg, node)
    for point in NO_POINTS:
        svg = re.sub(r"<g kr:node='(?:ChartPoint|Indicator|Glyph)'(?=[^>]*kr:slug='" + point + r"')",
                     "<g kr:node='Hidden'", svg)
        svg = _drop_groups(svg, "Hidden")
    return svg


def wheel(subject, lang="UA", theme="site"):
    """Коло карти без часу: планети на середину проміжку, лише аспекти, що тримаються весь проміжок, без домів,
    Асцендента, MC, Десцендента й IC. Малює бібліотека; домів і кутів просто немає на малюнку."""
    from kerykeion import ChartDataFactory, ChartDrawer
    from kerykeion.settings.config_constants import DEFAULT_ACTIVE_ASPECTS
    import chart_lang
    import chart_style
    info = of(subject)
    data = ChartDataFactory.create_natal_chart_data(subject, active_aspects=list(DEFAULT_ACTIVE_ASPECTS)
                                                    + nc.MINOR_ACTIVE, point_orb_adjustments={})
    keep = {key(a) for a in info["aspects"]} | {key(a) for a in info["minor"]}
    aspects = [a for a in data.aspects if key(a) in keep]
    data = data.model_copy(update={"aspects": aspects})
    drawer = ChartDrawer(chart_data=data, theme=chart_style.drawer_theme(theme), **chart_lang.drawer_options(lang))
    return chart_style.apply(strip_svg(drawer.generate_wheel_only_svg_string()), theme)
