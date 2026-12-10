"""«Чому так?» (06.12.2026, вибір користувачки): під кожним пунктом тлумачення — з яких даних він зроблений.

Лише рядки з уже порахованого бібліотекою (положення, доми, куспіди, аспекти з орбісом) і правило, за яким
зроблено висновок. Нічого не рахує заново, крім простих різниць між готовими довготами (як і решта проєкту).
Пункт отримує поле "why" — список рядків; показ — cards.why_html і report (у PDF — одним рядком).
"""
import natal_core as nc

TITLE = "Чому так?"
NOTE = "Положення, доми й аспекти рахує бібліотека Swiss Ephemeris; правило — як у тексті вище."
PDF_TITLE = "Чому так:"
RULE = "Правило: "

SIGN_ORDER = ["Ari", "Tau", "Gem", "Can", "Leo", "Vir", "Lib", "Sco", "Sag", "Cap", "Aqu", "Pis"]
SIGN_GEN = {"Ari": "Овна", "Tau": "Тельця", "Gem": "Близнюків", "Can": "Рака", "Leo": "Лева", "Vir": "Діви",
            "Lib": "Терезів", "Sco": "Скорпіона", "Sag": "Стрільця", "Cap": "Козерога", "Aqu": "Водолія",
            "Pis": "Риб"}
ANGLE_ATTRS = {"ascendant", "medium_coeli"}


def lib(attr):
    """«mean_north_lunar_node» → «Mean_North_Lunar_Node» (назва точки в аспектах бібліотеки)."""
    return "_".join(w.capitalize() for w in attr.split("_"))


def name(kname):
    """Назва точки українською: і «saturn», і «Saturn»."""
    k = lib(kname) if kname == kname.lower() else kname
    return nc.PLANET_UK.get(k, k)


def house_no(point):
    return nc.HOUSE_NUM.get(str(getattr(point, "house", "") or ""))


def orb(x):
    """Як у заголовках пунктів: 1,3°; менше за 0,05° — «менше 0,1°»."""
    return "менше 0,1°" if abs(x) < 0.05 else f"{abs(x):.1f}".replace(".", ",") + "°"


DIGNITY = {"обитель": "власний знак", "екзальтація": "екзальтація", "вигнання": "вигнання", "падіння": "падіння"}


def degrees(x):
    return f"{x:.1f}".replace(".", ",") + "°"


def pos(s, attr):
    """«Сатурн: 4°12′ Телець, 4-й дім, ретроградний» — як у таблиці планет."""
    p = getattr(s, attr.lower(), None)
    if p is None:                              # точки немає в даних (штучна карта в тестах) — рядка немає
        return ""
    position = getattr(p, "position", None)
    if position is None:                       # штучні карти в тестах мають лише довготу
        position = getattr(p, "abs_pos", 0) % 30
    sign = getattr(p, "sign", None) or SIGN_ORDER[int(getattr(p, "abs_pos", 0) % 360 // 30)]
    parts = [nc.fmt_pos(sign, position)]
    h = house_no(p)
    if h and attr.lower() not in ANGLE_ATTRS:
        parts.append(f"{h}-й дім")
    if getattr(p, "retrograde", False):
        parts.append("ретроградний")
    return f"{name(attr)}: " + ", ".join(parts)


def pos_lon(label, lon):
    """Точка, якої немає окремо в даних (Десцендент, IC), — за готовою довготою Асцендента чи MC + 180°."""
    lon %= 360
    return f"{label}: {nc.fmt_pos(SIGN_ORDER[int(lon // 30)], lon % 30)}"


def asp(a):
    """Аспект із розрахунку бібліотеки: «Сатурн — опозиція — MC, орб 1,3°»."""
    return f"{name(a.p1_name)} — {nc.ASPECTS_UK.get(a.aspect, a.aspect)} — {name(a.p2_name)}, орб {orb(a.orbit)}"


def cusp(s, h):
    c = getattr(s, f"{nc.HOUSE_ATTRS[h - 1]}_house")
    return f"Куспід {h}-го дому: {nc.fmt_pos(c.sign, c.position)}"


def ruler(sign, attr, traditional=False):
    return f"{'Традиційний управитель' if traditional else 'Управитель'} {SIGN_GEN[sign]}: {name(attr)}"


def rule(text):
    return RULE + text


def among(aspects, points, kinds=None):
    """Аспекти бібліотеки, обидві точки яких серед points (назви бібліотеки)."""
    pts = set(points)
    return [asp(a) for a in aspects if a.p1_name in pts and a.p2_name in pts
            and (kinds is None or a.aspect in kinds)]


def with_aspect(aspects, point, max_orb=None, kinds=None, allowed=None):
    """Аспекти однієї точки (з обмеженням орбісу й переліком дозволених інших точок)."""
    out = []
    for a in aspects:
        if point not in (a.p1_name, a.p2_name) or (kinds is not None and a.aspect not in kinds):
            continue
        other = a.p2_name if a.p1_name == point else a.p1_name
        if allowed is not None and other not in allowed:
            continue
        if max_orb is None or abs(a.orbit) <= max_orb:
            out.append(asp(a))
    return out


def find_aspect(aspects, p1, aspect, p2):
    return next((a for a in aspects if a.aspect == aspect and {a.p1_name, a.p2_name} == {p1, p2}), None)


def count_line(label, attrs, s):
    """«Вогонь: 1 з 10 — Марс (Овен)»."""
    who = ", ".join(f"{name(a)} ({nc.SIGNS_UK[getattr(s, a).sign]})" for a in attrs)
    return f"{label}: {len(attrs)} з 10" + (f" — {who}" if who else "")


def houses_line(label, attrs, s):
    """«Під горизонтом: 7 з 10 — Сонце (8-й дім), …»."""
    who = ", ".join(f"{name(a)} ({house_no(getattr(s, a))}-й дім)" for a in attrs)
    return f"{label}: {len(attrs)} з 10" + (f" — {who}" if who else "")


def dedupe(lines):
    seen, out = set(), []
    for line in lines:
        if line and line not in seen:
            seen.add(line)
            out.append(line)
    return out
