"""Підрозділ «Квінтилі й напівсекстилі» в кроці «Найточніші аспекти» (02.12.2026, погоджено з користувачкою).

Аспекти рахує бібліотека (`natal_core.minor_aspects`), тут лише складаються тексти з `texts_minor.py`:
1) значення пари: факт → що показує кожна точка → як працює аспект (для напівсекстиля — сусідні знаки, лише якщо
   вони справді сусідні) → «Тому…» (`CORE`);
2) де це в житті: дім кожної планети (`SCENE` для квінтиля, `NEED` для напівсекстиля), знак Асцендента чи MC;
3) лише «Повністю» й PDF: до двох основних аспектів до 4° до однієї з точок (`OTHER`), спільне для народжених у
   близький час (`SHARED`, раз на підрозділ);
4) «Що можна зробити:» — порада пари (`STEP`) і дому (`HOUSE_STEP`), без повторів.
Пари Уран / Нептун / Плутон — лише пояснення (`SLOW`). Немає даних — немає речення.
"""
import interpret as it
import natal_core as nc
import why as W
import texts_minor as T

SLOW = {"Uranus", "Neptune", "Pluto"}
SHARED_POINTS = {"Jupiter", "Saturn"} | SLOW
ANGLES = {"Ascendant", "Medium_Coeli"}
ORDER = nc.MINOR_POINTS
MAX_ITEMS = 6
MAX_MORE = 2
MORE_ORB = 4.0                  # як для натальних обставин соляра й транзитів (natal_links)
INDEX = {"quintile": 0, "semi-sextile": 1}
NATURE = {"conjunction": "conj", "trine": "soft", "sextile": "soft", "square": "hard", "opposition": "hard"}


def name(point):
    return nc.PLANET_UK[point]


def z(word):
    """«з Ураном», але «із Сатурном», «із Сонцем»."""
    return "із" if word[:1] in "СЗШЩЦЧсзшщцч" else "з"


def orb_text(orb):
    return T.ORB_TINY if abs(orb) < 0.05 else it.fmt_orb(orb)


def title(a):
    return f"{name(a.p1_name)} — {T.NAME[a.aspect]} — {name(a.p2_name)} (орб {orb_text(a.orbit)}°)"


def pair(p1, p2):
    return tuple(sorted((p1, p2), key=ORDER.index))


def sign_index(subject, point):
    return it.SIGN_ORDER.index(getattr(subject, point.lower()).sign)


def neighbours(subject, p1, p2):
    """Точки в сусідніх знаках (біля меж знаків кут 30° буває й у тому самому знаку чи через один)."""
    return (sign_index(subject, p1) - sign_index(subject, p2)) % 12 in (1, 11)


def bare_loc(sign):
    """«у Водолії» → «Водолії»."""
    return it.SIGN_LOC[sign].split(" ", 1)[1]


def house(subject, point):
    return None if point in ANGLES else it.point_house(subject, point)


class Memory:
    """Що вже сказано в підрозділі: формулювання чергуються, ситуація точки й поради не повторюються."""

    def __init__(self):
        self.count = {}
        self.points = set()
        self.steps = set()
        self.facts = set()                      # обставини, уже названі в підрозділі
        self.signs = set()                      # пари сусідніх знаків, уже названі
        self.explained = set()                  # аспекти, які вже пояснено («Квінтиль допомагає…»)
        self.shared = False
        self.used = []                          # основні аспекти, названі в обставинах останнього пункту

    def pick(self, key, options, once=False):
        """Наступне формулювання по черзі; once — коли всі вже вжито, нічого (вступ можна й пропустити)."""
        n = self.count.get(key, 0)
        self.count[key] = n + 1
        if once and n >= len(options):
            return ""
        return options[n % len(options)]


def first_paragraph(subject, a, p1, p2, mem):
    aspect = a.aspect
    again = p1 in mem.points and p2 not in mem.points or p2 in mem.points and p1 not in mem.points
    if again:                                   # точка вже була: «Сатурн пов'язаний напівсекстилем ще й з Ураном»
        known, new = (p1, p2) if p1 in mem.points else (p2, p1)
        fact = T.AGAIN.format(A=name(known), linked=T.LINKED.get(known, T.LINKED_DEFAULT),
                              aspect_inst=T.NAME_INST[aspect], z=z(T.INST[new]), b_inst=T.INST[new])
    else:
        fact = mem.pick(("fact", aspect), T.FACT[aspect]).format(
            A=name(p1), a=name(p1), b=name(p2), linked=T.LINKED.get(p1, T.LINKED_DEFAULT),
            z=z(T.INST[p2]), a_inst=T.INST[p1], b_inst=T.INST[p2])
        fact = fact[0].upper() + fact[1:]
    known = [p for p in (p1, p2) if p in mem.points]
    if len(known) == 1:                         # роль уже названої точки не повторюємо
        new = p2 if known[0] == p1 else p1
        roles = T.ROLE_ONE.format(A=name(new), ra=T.ROLE[new])
    elif known:
        roles = ""
    else:
        roles = T.ROLES.format(A=name(p1), B=name(p2), ra=T.ROLE[p1], rb=T.ROLE[p2])
    parts = [fact]
    signs = frozenset(getattr(subject, p.lower()).sign for p in (p1, p2))
    if aspect == "semi-sextile":
        if neighbours(subject, p1, p2) and signs not in mem.signs:
            mem.signs.add(signs)
            s1, s2 = (getattr(subject, p.lower()).sign for p in (p1, p2))
            parts.append(mem.pick("signs", T.NEIGHBOUR_SIGNS).format(s1=bare_loc(s1), s2=bare_loc(s2), n1=nc.SIGNS_UK[s1], n2=nc.SIGNS_UK[s2]))
            parts.append(roles)
        else:
            parts += how_parts(aspect, roles, known, new_point(p1, p2, known), mem)
    else:
        parts += how_parts(aspect, roles, known, new_point(p1, p2, known), mem)
    mem.explained.add(aspect)
    parts.append(T.CORE[pair(p1, p2)][INDEX[aspect]])
    return " ".join(p for p in parts if p)


def new_point(p1, p2, known):
    return (p2 if known[0] == p1 else p1) if len(known) == 1 else None


def how_parts(aspect, roles, known, new, mem):
    """Роль точки й пояснення аспекту. У повторному пункті аспект, уже пояснений вище, не пояснюємо вдруге;
    якщо ще не пояснено, а нова точка одна, — роль і пояснення одним реченням."""
    if known and aspect in mem.explained:
        return [roles]
    if new:
        return [T.ROLE_ONE_HOW[aspect].format(A=name(new), ra=T.ROLE[new])]
    return [roles, mem.pick(("how", aspect), T.HOW[aspect])]


def second_paragraph(subject, a, p1, p2, mem):
    """Де це в житті: доми планет (ситуацію точки — один раз у підрозділі), знак Асцендента чи MC."""
    aspect = a.aspect
    fresh = [p for p in (p1, p2) if p not in mem.points]
    out = []
    for p in fresh:
        if p in ANGLES:
            sign = getattr(subject, p.lower()).sign
            out.append(T.ANGLE_LINE.format(A=name(p), loc=it.SIGN_LOC[sign], x=T.ANGLE[p][sign]))
    planets = [p for p in fresh if p not in ANGLES and house(subject, p)]
    if aspect == "quintile":
        for n, p in enumerate(planets):
            h = house(subject, p)
            if n == 0:
                line = T.SCENE_FIRST
            else:
                line = T.SCENE_SAME if h == house(subject, planets[0]) else T.SCENE_SECOND
            out.insert(n, line.format(A=name(p), h=h, scene=T.SCENE[p][h]))
    elif len(planets) == 2:
        (x, y), (hx, hy) = planets, (house(subject, p) for p in planets)
        if hx == hy:
            out = [T.NEED_SAME.format(A=name(x), B=name(y), h=hx),
                   f"{cap(T.NEED[x][hx])}. Водночас {T.NEED[y][hy]}."] + out
        else:
            second = T.NEED[y][hy]
            joined = (f"{cap(T.NEED[x][hx])}. Водночас {second}." if second.startswith(("ви ", "вам "))
                      else f"{cap(T.NEED[x][hx])}, а {second}.")            # «…, а ви палко…» читається погано
            out = [T.NEED_HOUSES.format(A=name(x), B=name(y), h1=hx, h2=hy), joined] + out
    elif planets:
        p = planets[0]
        out.insert(0, T.NEED_ONE.format(A=name(p), h=house(subject, p), need=T.NEED[p][house(subject, p)]))
    mem.points |= {p1, p2}
    return " ".join(out)


def cap(text):
    return text[0].upper() + text[1:]


def more_paragraph(a, p1, p2, majors, mem):
    """Лише «Повністю» й PDF: основні аспекти до 4° до однієї з двох точок, кожен зі своїм висновком."""
    parts = []
    if {p1, p2} <= SHARED_POINTS and not mem.shared:
        parts.append(T.SHARED)
        mem.shared = True
    found = []
    for m in sorted(majors, key=lambda m: abs(m.orbit)):
        ends = {m.p1_name, m.p2_name}
        if (m.aspect not in NATURE or abs(m.orbit) > MORE_ORB or not ends & {p1, p2} or ends == {p1, p2}
                or not ends <= set(ORDER) or ends <= SLOW or ends == ANGLES):
            continue
        target = p1 if p1 in ends else p2
        other = (ends - {target}).pop()
        if other in {p1, p2} or other in {o for o, _, _ in found} or frozenset(ends) in mem.facts:
            continue                            # та сама точка в пункті й та сама обставина в підрозділі — один раз
        mem.facts.add(frozenset(ends))
        found.append((other, target, NATURE[m.aspect]))
        mem.used.append(m)                      # для «Чому так?»
        if len(found) == MAX_MORE:
            break
    if found:
        lead = T.MORE_LEAD if len(found) > 1 else T.MORE_LEAD_ONE
        parts.append(mem.pick(("lead", len(found) > 1), lead, once=True))
        for other, target, nature in found:
            rel = T.REL[nature]
            inst = T.INST[target]
            parts.append(T.MORE_LINE.format(other=name(other), rel=rel, target=f"{'із' if nature == 'conj' else z(inst)} {inst}",
                                            text=T.OTHER[other][nature]))
    return " ".join(parts)


def steps_for(subject, a, p1, p2, mem):
    steps = []
    text = T.STEP[pair(p1, p2)][INDEX[a.aspect]]
    if text not in mem.steps:
        mem.steps.add(text)
        steps.append((T.STEP_PAIR.format(A=name(p1), B=name(p2)), text))
    for p in (p1, p2):
        h = house(subject, p)
        if h:
            text = T.HOUSE_STEP[a.aspect][h]
            if text not in mem.steps:
                mem.steps.add(text)
                steps.append((T.STEP_HOUSE.format(A=name(p), h=h), text))
                break
    return steps


def item(subject, a, majors, mem):
    p1, p2 = pair(a.p1_name, a.p2_name)
    base = {"title": title(a), "aspect": a.aspect, "points": (p1, p2), "orb": abs(a.orbit),
            "key": f"minor-{p1}-{a.aspect}-{p2}"}      # сюди веде клік по лінії на колі
    mem.used = []
    if {p1, p2} <= SLOW:                        # аспект покоління: без особистого тексту й поради
        text = T.SLOW.format(A=name(p1), B=name(p2))
        return {**base, "text": text, "paragraphs": [text], "steps": [], "why": minor_why(subject, a, p1, p2)}
    pairs = [(first_paragraph(subject, a, p1, p2, mem), ""), (second_paragraph(subject, a, p1, p2, mem), ""),
             (more_paragraph(a, p1, p2, majors, mem), "full")]          # «full» — лише «Повністю» й PDF
    paragraphs = [it.euphony(p) for p, _ in pairs if p]
    modes = [m for p, m in pairs if p]
    steps = [(k, it.euphony(v)) for k, v in steps_for(subject, a, p1, p2, mem)]
    flat = " ".join(paragraphs)
    if steps:
        flat += " Що можна зробити: " + " ".join(f"{k}: {v}" for k, v in steps)
    return {**base, "text": flat, "paragraphs": paragraphs, "para_modes": modes, "steps": steps,
            "whole": True, "why": minor_why(subject, a, p1, p2, mem.used)}


def minor_why(subject, a, p1, p2, used=()):
    """«Чому так?»: сам аспект, положення двох точок і основні аспекти, названі в обставинах."""
    return W.dedupe([W.asp(a), W.pos(subject, p1), W.pos(subject, p2)] + [W.asp(m) for m in used]
                    + [W.rule(f"квінтиль — 72°, напівсекстиль — 30°, орбіс до {str(nc.MINOR_ORB).replace('.', ',')}° "
                              "(рахує бібліотека); обставини — основні аспекти до 4°")])       # у «Коротко» основні абзаци не ріжуться (ховається лише абзац обставин)


def section(subject, majors, found=None):
    """Підрозділ для кроку «Найточніші аспекти»: {title, intro, items} або з порожнім списком і поясненням.
    found — готовий список (карта без часу народження: лише аспекти, що тримаються весь день, notime.py)."""
    found = (nc.minor_aspects(subject) if found is None else found)[:MAX_ITEMS]
    mem = Memory()
    items = [item(subject, a, majors, mem) for a in found]
    intro = T.INTRO if items else T.EMPTY.format(orb=str(nc.MINOR_ORB).replace(".", ","))
    return {"title": T.TITLE, "intro": intro, "items": items}
