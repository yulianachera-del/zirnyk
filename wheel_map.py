"""Коло, яке можна натискати (06.12.2026, вибір користувачки): планета, номер дому чи лінія аспекту на колі карти
відкриває свій текст у тлумаченні.

Нічого не рахує з астрономії: координати бере з малюнка бібліотеки. Центр значка точки бібліотека записує сама
(kr:cx, kr:cy); номер дому й середину лінії аспекту отримуємо, застосувавши до їхніх координат ті самі перетворення
(rotate / translate / scale), які стоять у SVG. Точка стає посиланням, лише якщо в тлумаченні є пункт із цим ключем.
"""
import math
import re
import xml.etree.ElementTree as ET

import natal_core as nc
import why as W

SVG = "{http://www.w3.org/2000/svg}"
KR = "{https://www.kerykeion.net/}"
HINT = "Натисніть на планету, номер дому чи лінію аспекту — відкриється її текст."
# кути, яких немає окремими пунктами, ведуть на свій дім
ANGLE_HOUSE = {"Medium_Coeli": 10, "Imum_Coeli": 4, "Descendant": 7}


# --- перетворення SVG (афінні матриці a b c d e f) ------------------------------------------------------------

def _mul(m, n):
    a, b, c, d, e, f = m
    a2, b2, c2, d2, e2, f2 = n
    return (a * a2 + c * b2, b * a2 + d * b2, a * c2 + c * d2, b * c2 + d * d2, a * e2 + c * f2 + e, b * e2 + d * f2 + f)


def parse_transform(text):
    m = (1, 0, 0, 1, 0, 0)
    for name, args in re.findall(r"(\w+)\s*\(([^)]*)\)", text or ""):
        v = [float(x) for x in re.split(r"[\s,]+", args.strip()) if x]
        if name == "translate":
            step = (1, 0, 0, 1, v[0], v[1] if len(v) > 1 else 0)
        elif name == "scale":
            step = (v[0], 0, 0, v[1] if len(v) > 1 else v[0], 0, 0)
        elif name == "rotate":
            r = math.radians(v[0])
            rot = (math.cos(r), math.sin(r), -math.sin(r), math.cos(r), 0, 0)
            if len(v) == 3:
                step = _mul(_mul((1, 0, 0, 1, v[1], v[2]), rot), (1, 0, 0, 1, -v[1], -v[2]))
            else:
                step = rot
        else:                                   # matrix, skew — у колах бібліотеки не трапляються
            continue
        m = _mul(m, step)
    return m


def apply(m, x, y):
    a, b, c, d, e, f = m
    return a * x + c * y + e, b * x + d * y + f


def _walk(node, m, out):
    m = _mul(m, parse_transform(node.get("transform")))
    out.append((node, m))
    for child in node:
        _walk(child, m, out)


def elements(svg):
    """Усі елементи SVG разом із сумарним перетворенням від кореня (з власним transform елемента)."""
    root = ET.fromstring(re.sub(r"<!--.*?-->", "", svg, flags=re.S).strip())
    out = []
    _walk(root, (1, 0, 0, 1, 0, 0), out)
    return root, out


def viewbox(root):
    x, y, w, h = (float(v) for v in root.get("viewBox", "0 0 100 100").split())
    return x, y, w, h


# --- точки кола ---------------------------------------------------------------------------------------------------

def raw_spots(svg):
    """[(вид, дані, x, y)] у координатах viewBox: точки (kind='point', slug), доми ('house', n); для аспектів
    ('aspect', (from, aspect, to)) замість x, y — кінці лінії (точку на лінії обирає spots)."""
    root, items = elements(svg)
    parents = {}
    for node, _ in items:
        for child in node:
            parents[child] = node
    out = []
    for node, m in items:
        role = node.get(KR + "node")
        if role == "ChartPoint" and node.get(KR + "cx"):
            out.append(("point", node.get(KR + "slug"), float(node.get(KR + "cx")), float(node.get(KR + "cy"))))
        elif role == "HouseNumber":
            text = node.find(SVG + "text")
            if text is not None and text.get("x"):
                # власний transform тексту: перший rotate навколо центру кола пересуває, другий — лише повертає
                # напис навколо його ж точки, тож для положення достатньо всього ланцюжка, застосованого до (x, y)
                tm = _mul(m, parse_transform(text.get("transform")))
                x, y = apply(tm, float(text.get("x")), float(text.get("y")))
                out.append(("house", int(node.get(KR + "house")), x, y))
        elif role == "Aspect":
            line = node.find(SVG + "line")
            if line is not None:
                start = apply(m, float(line.get("x1")), float(line.get("y1")))
                end = apply(m, float(line.get("x2")), float(line.get("y2")))
                out.append(("aspect", (node.get(KR + "from"), node.get(KR + "aspectname"), node.get(KR + "to")),
                            start, end))
    return root, out


MIN_GAP = 0.03          # частка ширини кола: так точки не перекривають одна одну
LEAST_GAP = 0.02        # менше — точку аспекту не ставимо (його текст є в списку «Найточніші аспекти»)
STEPS = [0.5] + [0.5 + s * k / 20 for k in range(1, 8) for s in (-1, 1)]     # від середини до 15 % від кінців


def free_point(x1, y1, x2, y2, placed, width):
    """Точка на лінії аспекту: середина, якщо вона вільна, інакше найвільніше місце на лінії; None — місця немає."""
    best = None
    for t in STEPS:
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        gap = min((math.hypot(x - px, y - py) for px, py in placed), default=width)
        if gap >= MIN_GAP * width:
            return x, y
        if best is None or gap > best[0]:
            best = (gap, x, y)
    return (best[1], best[2]) if best[0] >= LEAST_GAP * width else None


def _keys(reading):
    """Ключ пункту → назва кроку (розділу), де він стоїть."""
    out = {}
    for sec in reading["sections"]:
        for item in sec["items"] + sec.get("minor", {}).get("items", []):
            if item.get("key"):
                out.setdefault(item["key"], sec["title"])
    return out


def attr_of(slug):
    return slug.lower()


def spots(svg, reading, subject, aspects):
    """Точки для накладання на картинку кола: [{x, y (у % ширини), kind, label, step, key}]."""
    root, found = raw_spots(svg)
    vx, vy, vw, vh = viewbox(root)
    keys = _keys(reading)
    lib_aspects = list(aspects) + list(nc.minor_aspects(subject))
    out = []
    placed = [(x, y) for kind, _, x, y in found if kind != "aspect"]
    found = [f for f in found if f[0] != "aspect"] + [f for f in found if f[0] == "aspect"]   # аспекти — після точок
    for kind, data, x, y in found:
        key = label = None
        if kind == "point":
            if data in ANGLE_HOUSE:
                key = f"house-{ANGLE_HOUSE[data]}"
            else:
                key = f"point-{attr_of(data)}"
            label = W.pos(subject, attr_of(data)) if data not in ("Descendant", "Imum_Coeli") else \
                W.pos_lon(W.name(data), (subject.ascendant.abs_pos if data == "Descendant"
                                         else subject.medium_coeli.abs_pos) + 180)
        elif kind == "house":
            key, label = f"house-{data}", W.cusp(subject, data)
        else:
            p1, aspect, p2 = data
            a = W.find_aspect(lib_aspects, p1, aspect, p2)
            if a is None:
                continue
            key = (f"aspect-{a.p1_name}-{a.aspect}-{a.p2_name}" if a.aspect in nc.MAJOR
                   else f"minor-{a.p1_name}-{a.aspect}-{a.p2_name}")
            if key not in keys:                  # пункт міг бути записаний у зворотному порядку точок
                alt = (f"aspect-{a.p2_name}-{a.aspect}-{a.p1_name}" if a.aspect in nc.MAJOR
                       else f"minor-{a.p2_name}-{a.aspect}-{a.p1_name}")
                key = alt if alt in keys else key
            label = W.asp(a)
            if key not in keys:
                continue
            (x1, y1), (x2, y2) = x, y
            spot = free_point(x1, y1, x2, y2, placed, vw)
            if spot is None:
                continue
            x, y = spot
            placed.append((x, y))
        if not label or key not in keys:
            continue
        out.append({"x": (x - vx) / vw * 100, "y": (y - vy) / vh * 100, "kind": kind, "label": label,
                    "step": keys[key], "key": key})
    return out
