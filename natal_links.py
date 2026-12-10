"""Натальні обставини для соляра й транзитів (30.11.2026): що ще оживає у вашій карті, коли зачеплено точку.

Усе — з даних бібліотеки: тісні аспекти карти, доми, якими точка управляє, і чи зачеплено водночас пов'язану
точку. Кожна обставина має свій висновок. Тут же — поділ довгих речень (правка користувачки: «деякі речення
занадто довгі… треба зробити меншими»).
"""
import re
from collections import Counter

from kerykeion.aspects import AspectsFactory

import natal_core as nc
import chart_base as cb
import emphasis
import interpret as it
import texts_solar_more as TM
import texts_transits_ties as TT

POINTS = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto",
          "Ascendant", "Medium_Coeli"]
NATURE = {"conjunction": "conj", "trine": "soft", "sextile": "soft", "square": "hard", "opposition": "hard"}
ANGLES = {"Ascendant", "Medium_Coeli"}
SLOW = {"Uranus", "Neptune", "Pluto"}
NATAL_ORB = 4.0                                # натальні зв'язки точки, яку зачеплено
MAX_WORDS = 20                                 # довше речення ділиться, якщо є природна межа; коротші — ні:
MIN_PART = 5                                   # багато простих речень підряд теж погано (правка 30.11.2026)
TWO_WORDS = 14                                 # від скількох слів два висновки поспіль — уже забагато
_THEN = r", тому (?!що\b|як\b|хто\b)"
_BREAKS = (("; ", ""), (", тож ", "Тож "), (", тому ", "Тому "), (", зате ", "Зате "))


def words(text):
    return len(re.findall(r"[\w'’ʼ-]+", text))


def cap(text):
    return text[:1].upper() + text[1:]


def _split(sentence):
    """Речення, довше за MAX_WORDS, — на дві приблизно рівні частини (ще довшу частину — знову)."""
    count = words(sentence)
    two = sentence.lstrip().startswith("Тож ") + sentence.count(", тож ") + len(re.findall(_THEN, sentence)) >= 2
    if two and count >= TWO_WORDS:               # «…, тож ви…, тому варто…» — два висновки в одному реченні
        for m in reversed(list(re.finditer(_THEN, sentence))):
            left, right = sentence[:m.start()], sentence[m.end():]
            if min(words(left), words(right)) >= MIN_PART:
                return _split(left + ".") + _split("Тому " + right)
    if count <= MAX_WORDS:
        return [sentence]
    options = []
    for mark, lead in _BREAKS:
        for m in re.finditer(re.escape(mark), sentence):
            left, right = sentence[:m.start()], sentence[m.end():]
            if min(words(left), words(right)) < MIN_PART or left.count("«") != left.count("»") \
                    or left.count("(") != left.count(")"):
                continue
            if mark == ", тому " and re.match(r"(?:що|як|хто)\b", right):      # «тому що» — не межа думки
                continue
            if lead and re.match(r"(?:Коли|Якщо|Хоча|Щоб)\b", left.lstrip()):  # підрядне без головного
                continue
            options.append((abs(words(left) - words(right)), left + ".", lead + (right if lead else cap(right))))
    if not options:
        return [sentence]
    _, left, right = min(options, key=lambda x: x[0])
    return _split(left) + _split(right)


def short_text(text):
    """Довгі речення — на два: лише на межах «;», «тож», «тому», «зате»; слова й порядок не змінюються."""
    return " ".join(p.strip() for s in emphasis.sentences(text) for p in _split(s.strip()))


def pick(options, mem):
    """Найрідше вжите з формулювань (mem — спільний лічильник), за рівності — перше."""
    best = min(options, key=lambda x: mem[x])
    mem[best] += 1
    return best


def pick_link(options, more, mem, here=()):
    """Формулювання із загальною зв'язкою — не частіше LINK_MAX разів і не двічі в абзаці (here — уже вжиті в
    ньому), далі — коротке, без неї."""
    fresh = [x for x in options if mem[x] < TM.LINK_MAX and x not in here]
    return pick(fresh, mem) if fresh else more


def rel_with(nature, name):
    """«у гармонії з Венерою», «у напрузі із Сатурном»."""
    return f"{TM.PAIR_REL[nature]} {'із' if nature == 'conj' or name[0] == 'С' else 'з'} {name}"


def acc(point, actor=None):
    """Знахідний відмінок; та сама планета, що діє, — «ваш натальний Сатурн», щоб їх не сплутати."""
    if point == actor:
        return TM.NATAL_ACC.get(point, f"ваш натальний {nc.PLANET_UK[point]}")
    return TM.NAME_ACC.get(point, nc.PLANET_UK[point])


def link_facet(link, point, facet, actor=None):
    """Зв'язок і риса точки одним реченням («…з вашим натальним Меркурієм, який показує, як…»); якщо воно задовге —
    двома («…з вашим натальним Меркурієм. Саме Меркурій показує, як…»)."""
    whole = f"{link}, {TT.NATAL_REL.get(point, 'який')} {facet}."
    return whole if words(whole) <= MAX_WORDS else f"{link}. {owner(point, actor)} {facet}."


def owner(point, actor=None):
    """«Саме Меркурій показує…» — замість незрозумілого «він». Якщо діє та сама планета (Марс → Марс), —
    «Ваш натальний Марс»."""
    if point != actor:
        return f"Саме {nc.PLANET_UK[point]}"
    return TT.NATAL_NOM.get(point, f"Ваш натальний {nc.PLANET_UK[point]}")


def ruled_houses(chart_subject, attr):
    """Доми, на куспідах яких знаки цієї планети: [(дім, чи лише за традицією)], сучасне управління — першим."""
    out = []
    if getattr(chart_subject, "no_time", False):     # без часу народження (notime.View) куспідів немає
        return out
    for h, name in enumerate(nc.HOUSE_ATTRS, start=1):
        sign = getattr(chart_subject, f"{name}_house").sign
        if cb.RULER_MODERN[sign] == attr:
            out.append((h, False))
        elif cb.RULER_TRADITIONAL[sign] == attr:
            out.append((h, True))
    return sorted(out, key=lambda x: (x[1], x[0]))


def chart_aspects(chart_subject, orb):
    """Аспекти між 10 планетами, Асцендентом і MC однієї карти — від бібліотеки; без пар повільних планет
    (вони спільні для покоління) і без Асцендент–MC (це геометрія домів)."""
    import notime
    info = notime.of(chart_subject)
    if info is not None:                # без часу народження — лише аспекти, що тримаються весь день
        found = [a for a in info["aspects"] if a.p1_name in POINTS and a.p2_name in POINTS]
    else:
        found = AspectsFactory.single_chart_aspects(chart_subject, active_points=POINTS).aspects
    return sorted(((a.p1_name, a.p2_name, NATURE[a.aspect], abs(a.orbit)) for a in found
                   if a.aspect in NATURE and abs(a.orbit) <= orb
                   and not {a.p1_name, a.p2_name} <= SLOW and not {a.p1_name, a.p2_name} <= ANGLES),
                  key=lambda x: x[3])


def others(aspects, point):
    """(інша точка, характер) для аспектів, у яких бере участь точка, — за точністю."""
    return [(b if a == point else a, nature) for a, b, nature, _ in aspects if point in (a, b)]


class Memory:
    """Пам'ять про вже сказане. limit — скільки разів ту саму обставину можна згадати (іншими словами)."""

    def __init__(self, subject, limit=1, mem=None):
        self.subject, self.limit = subject, limit
        self.mem = Counter() if mem is None else mem
        self.said, self.counts = set(), Counter()
        self.in_natal = chart_aspects(subject, NATAL_ORB)

    def once(self, *key):
        if key in self.said:
            return False
        self.said.add(key)
        return True

    def allow(self, *key):
        if self.counts[key] >= self.limit:
            return False
        self.counts[key] += 1
        return True


def rules_text(memory, houses, kind):
    """«4-м і 9-м домами» (традиційне управління — з позначкою) і висновки цих домів окремими реченнями."""
    names = [f"{h}-м" for h, _ in houses]
    if len(houses) == 1:
        where = f"{names[0]} домом"
    elif houses[1][1] and not houses[0][1]:
        where = f"{names[0]} домом{TM.RULES_TRAD}{names[1]}"
    else:
        where = f"{names[0]} і {names[1]} домами"
    if houses[0][1]:
        where = "за традицією " + where
    return {"houses": where, "text": TM.RULES_AND.join(pick(TM.RULED[h][kind], memory.mem) for h, _ in houses)}


def natal_circumstances(memory, natal, nature, sharp, actor_id, actor, hits, when):
    """Натальні зв'язки точки й доми, якими вона управляє. actor — «Сатурн соляра» / «Сатурн зараз»; hits — які ще
    ваші точки він зачіпає (точка → характер); when — «цього року» / «у цей період»; sharp — з'єднання цієї планети
    навантажує, а не підтримує."""
    out, name, mem, count = [], nc.PLANET_UK[natal], memory.mem, 0
    here, said_result = set(), False
    kind = "hard" if nature == "hard" else "open"
    for other, link in others(memory.in_natal, natal):
        if count >= 3:
            break
        pair, names = tuple(sorted((natal, other))), {}
        target = TT.NATAL_INST[other] if other == actor_id else TM.INST[other]
        if {nature, hits.get(other)} <= {"soft", "hard"}:            # зачеплено обидві пов'язані точки
            if not memory.once("both", actor_id, *pair):
                continue
            natures = {nature, hits[other]}
            how = "open" if natures == {"soft"} else "hard" if natures == {"hard"} else "mixed"
            calm = other if hits[other] == "soft" else natal
            text = pick(TM.HELP[calm] if how == "mixed" else TM.ALSO[other][how], mem)
            template = pick_link(TM.BOTH_HIT[how], TM.BOTH_MORE[how], mem, here)
            tense_point = natal if calm == other else other
            names.update(n_acc=acc(natal, actor_id), m_acc=acc(other, actor_id), calm_acc=acc(calm, actor_id),
                         tense_inst=TM.INST[tense_point])
        else:
            if not memory.allow("natal", nature if nature == "conj" else kind, *pair):
                continue
            strained = "hard" if link == "hard" else "open"
            if nature == "conj":
                key, pool = ("conj", strained), TM.ALSO[other][strained]
            elif kind == "open":
                key, pool = ("open", strained), TM.ALSO[other]["open"]
            else:
                key = ("hard", {"soft": "open"}.get(link, link))
                pool = TM.HELP[other] if link == "soft" else TM.ALSO[other]["hard"]
            template, text = pick_link(TM.NATAL_ALSO[key], TM.NATAL_MORE[key], mem, here), pick(pool, mem)
        here.add(template)
        result = cap(text)
        if "{Result}" in template and not said_result and not text.startswith("це "):
            result, said_result = TM.RESULT.format(text=text), True
        out.append(template.format(Result=result, lead=TM.NATAL_LEAD[count], n=name, rel=rel_with(link, target), actor=actor,
                                   text=text, Text=cap(text), when=when, When=cap(when), **names))
        count += 1
    if natal not in ANGLES:
        strain = strain_of(nature, sharp)
        own = it.point_house(memory.subject, natal)
        rules = [x for x in ruled_houses(memory.subject, natal.lower()) if x[0] != own][:2]
        rules = [x for x in rules if memory.allow("natal house", strain, x[0])]
        if rules:
            out.append(TM.RULES_NATAL.format(lead=TM.NATAL_NEXT if out else TM.NATAL_LEAD[0], point=name,
                                             **rules_text(memory, rules, strain)))
    return out


def strain_of(nature, sharp):
    return "hard" if nature == "hard" or (nature == "conj" and sharp) else "open"


def with_bridge(memory, natal, links, more, bridges):
    """Перехід до обставин, якщо їх кілька; довгий набір ділиться на два абзаци."""
    if links and len(links) + len(more) > 1:
        target = TM.NATAL_ACC.get(natal, f"ваш натальний {nc.PLANET_UK[natal]}")
        links = [pick(bridges, memory.mem).format(natal=target)] + links
    return [links, more] if len(links) > 2 and more else [links + more]
