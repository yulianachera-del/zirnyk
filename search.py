"""Пошук по тлумаченню відкритої карти (06.12.2026, прохання користувачки: «пошук по всьому тлумаченню — де про
гроші?»).

Без зовнішніх сервісів і ШІ: шукає лише в уже складених текстах пунктів (те, що показує застосунок) і нічого не
дописує.
- Форми слова: від слова запиту відкидається закінчення («гроші», «грошей», «грошима» → «грош»), далі шукаються
  слова з тією самою основою (коротка основа — лише з коротким закінченням, щоб «кошт» не знаходив «коштувати»).
- Теми: якщо слово запиту належить до однієї з тем `THEMES` («гроші»), шукаються й пов'язані слова теми (дохід,
  заробіток, витрати, спільні фінанси…). Прямі збіги важать більше за тематичні.
- Службові слова («де», «про», «що»…) відкидаються, тож «де про гроші?» — це пошук «гроші».
- Кілька слів: спершу пункти, де є всі слова; якщо таких немає — де є хоча б одне (з поясненням).

Закритого тексту безкоштовної версії тут немає: індекс будується з уже відфільтрованих access даних.
"""
import html
import re

import emphasis
import favorites

WORD = r"[\w'’ʼ]"
MAX_HITS = 60
EXCERPT_MAX = 55             # слів в уривку; довше — вікно навколо збігу
EXCERPT_WINDOW = 40

STOPWORDS = {
    "де", "про", "що", "як", "і", "й", "та", "а", "але", "в", "у", "на", "з", "із", "зі", "до", "по", "для", "від",
    "мене", "мені", "моє", "мій", "моя", "мої", "мого", "моєї", "моїх", "моїм", "мною", "я", "ми", "ви", "вас",
    "вам", "є", "чи", "це", "ця", "цей", "ці", "все", "усе", "всі", "усі", "там", "тут", "коли", "яка", "який", "яке",
    "які", "щодо", "тему", "тема", "теми", "темі", "написано", "пише", "пишуть", "сказано", "йдеться", "мова", "мову",
    "знайти", "знайди", "покажи", "показати", "ще", "або", "не", "так", "також", "теж", "буде", "було", "мати",
    "можна", "треба", "хочу", "розкажи", "щось", "чого", "чому", "навіщо", "скільки", "ж", "же", "би", "б", "ну",
}

# Теми: слова, що запускають тему (основи), і що шукати разом із ними (початки слів; «$» — лише ціле слово).
# Без «дім»: «8-й дім» є майже в кожному пункті.
THEMES = {
    "гроші": {
        "words": ["дохід", "заробіток", "витрати", "борги", "спільні фінанси", "майно", "зарплата"],
        "match": ["грош", "фінанс", "дохід$", "доход[иуіа]$", "доходом$", "доходів$", "доходам$", "заробі", "заробл", "витрат", "зарплат", "бюджет", "борг",
                  "кредит", "позик", "інвест", "заощадж", "майно$", "майна$", "майном$", "майнов", "матеріальн", "статк", "достатк", "достаток$",
                  "оплат", "платн", "кошти$", "коштів$", "коштами$", "коштах$", "податк", "покупк", "купівл",
                  "розрахунк", "спадщин", "спадок$", "прибут", "збитк"],
    },
    "робота": {
        "words": ["кар'єра", "професія", "покликання", "колеги", "посада", "репутація"],
        "match": ["робот", "робоч", "кар'єр", "карʼєр", "кар’єр", "професі", "покликан", "посад", "колег", "бізнес",
                  "підприєм", "фах", "служб", "репутац", "досягн", "керівн", "начальн", "трудов", "ремесл"],
    },
    "стосунки": {
        "words": ["кохання", "партнер", "шлюб", "близькість", "побачення"],
        "match": ["стосунк", "кохан", "закохан", "партнер", "шлюб", "подружж", "весілл", "роман$", "романтич",
                  "побачен", "близькіст", "інтимн", "ніжніст", "взаємніст", "пару$", "пари$", "парі$"],
    },
    "родина": {
        "words": ["сім'я", "батьки", "предки", "дитинство", "домівка", "коріння"],
        "match": ["родин", "сім'", "сімʼ", "сім’", "сімейн", "батьк", "матір", "мам", "тато", "тата$",
                  "предк", "дитинств", "коріння", "домівк", "домашн", "оселя", "оселі", "житл", "переїзд", "рідн"],
    },
    "діти": {
        "words": ["дитина", "творчість", "хобі", "гра"],
        "match": ["діт", "дитин", "дитяч", "творч", "хобі", "гра$", "гри$", "грою$", "ігр", "грайлив"],
    },
    "здоров'я": {
        "words": ["тіло", "режим", "сон", "відпочинок", "втома", "самопочуття"],
        "match": ["здоров", "тіло$", "тіла$", "тілу$", "тілом$", "тілі$", "тілесн", "режим", "сон$", "сну$", "сном$",
                  "відпочин", "втом", "харчуван", "спорт", "самопочут", "хвороб", "лікар", "навантажен", "фізичн"],
    },
    "друзі": {
        "words": ["дружба", "спільнота", "команда", "однодумці"],
        "match": ["друз", "дружб", "друг$", "другом$", "спільнот", "колектив", "команд", "однодум", "товари"],
    },
    "навчання": {
        "words": ["освіта", "знання", "подорожі", "світогляд"],
        "match": ["навчан", "навча", "вчит", "освіт", "знанн", "подорож", "поїздк", "мандр", "закордон", "чужин",
                  "філософ", "світогляд", "курс", "університет", "лекці"],
    },
    "емоції": {
        "words": ["почуття", "настрій", "тривога", "страх", "спокій"],
        "match": ["емоці", "почутт", "настр", "тривог", "страх", "сльоз", "гнів", "злост", "злість$", "спокі",
                  "переживан", "смут", "радіст", "радост"],
    },
}
# слова запиту, які запускають тему (крім назви теми й words)
THEME_TRIGGERS = {
    "гроші": ["фінанс", "дохід", "доход", "заробі", "заробл", "витрат", "зарплат", "бюджет", "борг", "кошт", "статк",
              "матеріальн", "майн", "достат"],
    "робота": ["кар'єр", "карʼєр", "кар’єр", "професі", "покликан", "посад", "колег", "служб", "бізнес"],
    "стосунки": ["кохан", "партнер", "шлюб", "любов", "любв", "стосун"],
    "родина": ["сім'", "сімʼ", "сім’", "батьк", "мам", "тат", "предк", "дитинств", "рідн"],
    "діти": ["діт", "дитин", "творч", "хобі"],
    "здоров'я": ["здоров", "тіл", "режим", "відпочин", "втом", "самопочут", "сон"],
    "друзі": ["друз", "дружб", "друг", "спільнот", "команд"],
    "навчання": ["навчан", "освіт", "знанн", "подорож", "вчит", "навча"],
    "емоції": ["емоці", "почутт", "настр", "тривог", "страх", "спокі"],
}

# закінчення, які відкидаються від слова запиту (довші — першими); основа лишається щонайменше з 3 літер
ENDINGS = sorted({
    "ями", "ами", "ові", "еві", "єві", "ого", "ому", "ими", "іми", "ися", "ось", "ать", "ять", "ить", "ють", "уть",
    "ати", "яти", "ити", "іти", "ові", "ової", "ова", "ове", "ові",
    "их", "іх", "ий", "ій", "ою", "ею", "єю", "ям", "ам", "ах", "ях", "ів", "їв", "ей", "ом", "ем", "єм", "ти", "ть",
    "ся", "ою", "ої", "ий", "ая", "яя", "ее", "ує", "ює",
    "а", "я", "о", "е", "є", "у", "ю", "і", "ї", "и", "ь",
}, key=len, reverse=True)

FOLLOWS = ("тож", "тому", "у результаті", "в результаті", "саме", "а ще", "зате", "при цьому", "проте", "водночас",
           "це ", "цей", "ця ", "ці ", "він", "вона", "воно", "вони", "там", "тут", "так ", "отже", "і ", "а ")


# слова-посилання на попереднє речення: «2-й дім спрямовує це на гроші» без попереднього речення незрозуміле
REFERS = {"це", "цю", "цього", "цим", "цей", "ця", "ці", "цих", "він", "вона", "воно", "вони", "його", "її", "їх",
          "їй", "йому", "там", "тут", "тоді", "такий", "така", "таке", "такі", "ним", "нею", "ними"}


def _refers_back(sentence):
    n = norm(sentence)
    return n.startswith(FOLLOWS) or any(w.strip(",.;:—«»()") in REFERS for w in n.split()[:3])


def norm(text):
    return (text or "").lower().replace("’", "'").replace("ʼ", "'").replace("`", "'").replace("ё", "е")


def stem(word):
    word = norm(word).strip("'")
    for end in ENDINGS:
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[:-len(end)]
    return word


def _word_re(base):
    """Слова з основою base: коротка основа — з коротким закінченням, довга — будь-яке продовження."""
    tail = r"[\w']{0,4}" if len(base) <= 4 else r"[\w']*"
    return rf"(?<![\w']){re.escape(base)}{tail}(?![\w'])"


def _pattern_re(pattern):
    """Шаблон теми: початок слова або ціле слово («$»); може містити простий клас символів («доход[иу]$»)."""
    if pattern.endswith("$"):
        return rf"(?<![\w']){pattern[:-1]}(?![\w'])"
    return rf"(?<![\w']){re.escape(pattern)}[\w']*"


def theme_of(word):
    s = stem(word)
    w = norm(word)
    for name, theme in THEMES.items():
        triggers = [stem(name)] + [stem(x) for x in theme["words"] if " " not in x] + THEME_TRIGGERS.get(name, [])
        for t in triggers:
            t = norm(t)
            if s == t or w == t or (len(t) >= 3 and s.startswith(t)) or (len(s) >= 4 and t.startswith(s)):
                return name
    return None


def parse(query):
    """Запит → групи слів. Кожна група: слово, регулярний вираз прямих збігів, тема (якщо є) і її вираз."""
    words = re.findall(r"[\w'’ʼ]+", norm(query))
    terms = [w for w in words if w not in STOPWORDS and len(w) >= 2 and not w.isdigit()]
    groups = []
    for w in dict.fromkeys(terms):
        base = stem(w)
        direct = re.compile(_word_re(base) if base != w else _word_re(w), re.I)
        theme = theme_of(w)
        theme_re = (re.compile("|".join(_pattern_re(p) for p in THEMES[theme]["match"]), re.I) if theme else None)
        groups.append({"word": w, "direct": direct, "theme": theme, "theme_re": theme_re})
    return groups


# --- індекс ----------------------------------------------------------------------------------------------------

def item_blocks(item, steps_label="Що можна зробити"):
    """Тексти пункту так, як їх показує застосунок: [(підпис або "", текст)]."""
    blocks = []
    if item.get("position"):
        blocks.append(("", item["position"]))
    if item.get("meaning_parts"):
        blocks += [("", p) for p in item["meaning_parts"]]
    elif item.get("meaning"):
        blocks.append(("", item["meaning"]))
    elif item.get("paragraphs"):
        blocks += [("", p) for p in item["paragraphs"]]
    elif item.get("text"):
        text = item["text"]
        for label, step in item.get("steps") or ():       # у деяких пунктах поради вже приклеєно до тексту
            text = text.replace(f"{label}: {step}", "").replace(step, "")
        if text.strip():
            blocks.append(("", text.strip()))
    blocks += [(f"{steps_label} · {k}", v) for k, v in item.get("steps") or ()]
    return [(label, t) for label, t in blocks if t and t.strip()]


FREE_KINDS = ("reading", "progressions", "retro")      # відкриті й у безкоштовній версії


def build(sources, steps_label="Що можна зробити"):
    """sources: [(ключ кроку, вид, розділ)] у порядку маршруту. Повертає пункти індексу."""
    out = []
    for view, kind, section in sources:
        if section.get("locked"):
            continue
        groups = [(section["title"], section["items"], False)]
        if section.get("minor"):
            groups.append((f"{section['title']} / {section['minor']['title']}", section["minor"]["items"], True))
        for sid, items, minor in groups:
            for item, uid in zip(items, favorites.section_uids(sid, items)):
                out.append({"view": view, "kind": kind, "section": section["title"], "title": item.get("title", ""),
                            "uid": uid, "item": item,
                            "blocks": item_blocks(item, steps_label),
                            "paid": kind not in FREE_KINDS or minor, "order": len(out)})
    return out


# --- пошук -----------------------------------------------------------------------------------------------------

def _count(regex, text):
    return len(regex.findall(norm(text))) if regex else 0


def _score(entry, groups):
    matched, score = 0, 0
    for g in groups:
        title_direct = _count(g["direct"], entry["title"])
        direct = sum(min(_count(g["direct"], t), 3) for _, t in entry["blocks"])
        themed = sum(min(_count(g["theme_re"], t), 2) for _, t in entry["blocks"]) + _count(g["theme_re"], entry["title"])
        if title_direct or direct or themed:
            matched += 1
        score += title_direct * 6 + min(direct, 6) * 3 + min(themed, 6)
    return matched, score


def _marks(text, groups):
    """Відрізки збігів у тексті: [(початок, кінець, прямий?)] без накладань."""
    spans = []
    low = norm(text)
    for g in groups:
        for regex, direct in ((g["direct"], True), (g["theme_re"], False)):
            if regex is None:
                continue
            spans += [(m.start(), m.end(), direct) for m in regex.finditer(low)]
    spans.sort(key=lambda s: (s[0], -s[1]))
    out = []
    for s in spans:
        if out and s[0] < out[-1][1]:
            continue
        out.append(s)
    return out


def highlight(text, groups):
    """HTML-текст із підсвіченими збігами (<mark class="nc-hit">)."""
    out, pos = [], 0
    for start, end, _ in _marks(text, groups):
        out.append(html.escape(text[pos:start], quote=False))
        out.append(f'<mark class="nc-hit">{html.escape(text[start:end], quote=False)}</mark>')
        pos = end
    out.append(html.escape(text[pos:], quote=False))
    return "".join(out)


def _trim(text, groups):
    """Задовгий уривок — вікно слів навколо першого збігу з «…» по краях."""
    words = text.split()
    if len(words) <= EXCERPT_MAX:
        return text
    marks = _marks(text, groups)
    first = len(text[:marks[0][0]].split()) if marks else 0
    start = max(0, min(first - EXCERPT_WINDOW // 3, len(words) - EXCERPT_WINDOW))
    piece = " ".join(words[start:start + EXCERPT_WINDOW])
    return ("… " if start else "") + piece + (" …" if start + EXCERPT_WINDOW < len(words) else "")


def excerpt(entry, groups):
    """Уривок, зрозумілий без решти абзацу: речення з найбільшою кількістю збігів (прямі важать більше); якщо воно
    починається з «Тож», «Тому», «Це»… — разом із попереднім реченням. Повертає (підпис, текст, HTML)."""
    flat = [(label, p.strip()) for label, text in entry["blocks"] for p in emphasis.sentences(text) if p.strip()]
    best, best_score = 0, (-1, -1, 0)
    for i, (label, part) in enumerate(flat):
        direct = sum(_count(g["direct"], part) for g in groups)
        themed = sum(_count(g["theme_re"], part) for g in groups)
        score = (direct, themed, -i)
        if (direct or themed) and score > best_score:
            best, best_score = i, score
    if not flat:
        return "", "", ""
    label = flat[best][0]                    # без збігу в тексті (лише в заголовку) — початок пункту
    start = best                             # «Тож…», «Це…» — разом із реченням, з якого випливає (до 3 назад)
    while start > 0 and best - start < 3 and flat[start - 1][0] == label and _refers_back(flat[start][1]):
        start -= 1
    chosen = " ".join(t for _, t in flat[start:best + 1])
    chosen = _trim(chosen, groups)
    return label, chosen, highlight(chosen, groups)


def run(index, query):
    """Результат пошуку: {"groups", "hits": [{entry, score, label, text, html}], "partial", "total", "no_terms"}."""
    groups = parse(query)
    if not groups:
        return {"groups": [], "hits": [], "partial": False, "total": 0, "no_terms": True}
    scored = [(e, *_score(e, groups)) for e in index]
    full = [(e, s) for e, m, s in scored if m == len(groups)]
    partial = False
    if not full and len(groups) > 1:
        full = [(e, s) for e, m, s in scored if m > 0]
        partial = bool(full)
    total = len(full)
    if total > MAX_HITS:
        full = sorted(full, key=lambda x: -x[1])[:MAX_HITS]
    full.sort(key=lambda x: x[0]["order"])
    hits = []
    for e, s in full:
        label, text, html_text = excerpt(e, groups)
        hits.append({"entry": e, "score": s, "label": label, "text": text, "html": html_text})
    return {"groups": groups, "hits": hits, "partial": partial, "total": total, "no_terms": False}


def theme_notes(groups):
    """[(слово запиту, пов'язані слова теми)] — щоб людина бачила, чому знайдено «дохід» на запит «гроші»."""
    return [(g["word"], THEMES[g["theme"]]["words"]) for g in groups if g["theme"]]


def plural(n, one, few, many):
    if n % 10 == 1 and n % 100 != 11:
        return f"{n} {one}"
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return f"{n} {few}"
    return f"{n} {many}"


# --- «Коротко»: чи видно знайдене речення ------------------------------------------------------------------------

def short_visible_text(item_html):
    """Текст пункту, видимий у режимі «Коротко»: без речень nc-rest і абзаців nc-full-only."""
    from html.parser import HTMLParser

    class Strip(HTMLParser):
        def __init__(self):
            super().__init__()
            self.depth, self.out, self.stack = 0, [], []

        def handle_starttag(self, tag, attrs):
            if tag in ("br", "img", "hr", "input", "wbr", "meta", "link"):
                return
            cls = dict(attrs).get("class") or ""
            hidden = bool(re.search(r"\b(nc-rest|nc-full-only)\b", cls))
            self.stack.append(hidden)
            if hidden:
                self.depth += 1

        def handle_endtag(self, tag):
            if self.stack and self.stack.pop():
                self.depth -= 1

        def handle_data(self, data):
            if not self.depth:
                self.out.append(data)

    parser = Strip()
    parser.feed(item_html)
    return " ".join(" ".join(parser.out).split())


def visible_in_short(item_html, hit):
    """Чи є знайдене речення (його збіги) у «Коротко»."""
    visible = norm(short_visible_text(item_html))
    words = [w for w in re.findall(r"[\w']+", norm(hit["text"].replace("…", ""))) if len(w) > 3][:6]
    return all(w in visible for w in words)
