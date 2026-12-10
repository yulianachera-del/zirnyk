"""«Обране» (06.12.2026, прохання користувачки): пункти тлумачення, позначені зірочкою, щоб до них повертатися.

Як і карти (history.py) та розрахунки (calcs.py), зберігається лише на цьому комп'ютері:
%LOCALAPPDATA%\\NatalChart\\favorites.json (не OneDrive). Шлях можна змінити змінною NATAL_FAVORITES (так роблять
тести). Окремо для кожної карти — за її підписом (history.label), як calcs.

Запис: {"chart": підпис карти, "kind": reading | transits | solar | synastry, "ctx": для чого пораховано,
"uid": ідентифікатор пункту на сторінці (cards.item_uid), "section": назва розділу (кроку), "title": назва
пункту, "excerpt": початок тексту, "paid": текст закритий у безкоштовній версії, "added": дата}.

Транзити, соляр і сумісність залежать від того, для чого їх пораховано, тож посилання на пункт зберігає й це
(ctx): дату транзитів; рік соляра, дату й місто; другу людину сумісності. Клік на обране перераховує саме
той розрахунок і відкриває той самий пункт. Якщо пункту там уже немає (наприклад, змінилася система домів),
лишається збережена назва з уривком — запис не губиться, доки людина сама його не прибере.
"""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path

KINDS = ("reading", "transits", "solar", "synastry", "progressions", "retro")     # прогресії й ретроградність — з 10.12.2026
LIMIT = 200                 # на всі карти разом; найстаріші витісняються
EXCERPT_WORDS = 40


def path():
    custom = os.environ.get("NATAL_FAVORITES")
    if custom:
        return Path(custom)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "NatalChart" / "favorites.json"


def load():
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        return [e for e in data if isinstance(e, dict) and e.get("kind") in KINDS and e.get("chart")
                and e.get("uid") and isinstance(e.get("ctx", {}), dict)]
    except (OSError, ValueError, AttributeError):
        return []


def _save(entries):
    try:
        path().parent.mkdir(parents=True, exist_ok=True)
        path().write_text(json.dumps(entries, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass


def ctx_key(ctx):
    """Що саме пораховано — однаково для однакових розрахунків (порядок полів не важить)."""
    ctx = ctx or {}
    if "year" in ctx:            # соляр: рік повернення Сонця й місто (будь-яка дата цього року дає той самий соляр)
        return f"{ctx['year']}|{ctx.get('lat', '')}|{ctx.get('lng', '')}"
    return "|".join(f"{k}={ctx[k]}" for k in sorted(ctx) if k in ("day", "other"))


def item_uid(section_title, item):
    """Ідентифікатор пункту на сторінці (data-nc-id): розділ + назва пункту (без назви — початок тексту).
    Той самий для сторінки (cards), пошуку (search) і обраного."""
    base = item.get("title") or (item.get("position") or item.get("text") or " ".join(item.get("paragraphs") or ()))[:80]
    return "i" + hashlib.sha1(f"{section_title}|{base}".encode("utf-8")).hexdigest()[:10]


def section_uids(section_title, items):
    """Ідентифікатори всіх пунктів розділу; однакові назви в одному розділі отримують «-2», «-3»."""
    out, seen = [], {}
    for item in items:
        uid = item_uid(section_title, item)
        seen[uid] = seen.get(uid, 0) + 1
        out.append(uid if seen[uid] == 1 else f"{uid}-{seen[uid]}")
    return out


def fav_id(entry):
    raw = "|".join((entry["chart"], entry["kind"], ctx_key(entry.get("ctx")), entry["uid"]))
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:10]


def excerpt(text, words=EXCERPT_WORDS):
    parts = (text or "").split()
    return " ".join(parts[:words]) + (" …" if len(parts) > words else "")


def for_chart(chart_label):
    return [e for e in load() if e["chart"] == chart_label]


def is_on(chart_label, kind, ctx, uid):
    want = ctx_key(ctx)
    return any(e["kind"] == kind and e["uid"] == uid and ctx_key(e.get("ctx")) == want for e in for_chart(chart_label))


def on_uids(chart_label, kind, ctx):
    """Пункти цієї карти й цього розрахунку, позначені зірочкою (для сторінки)."""
    want = ctx_key(ctx)
    return {e["uid"] for e in for_chart(chart_label) if e["kind"] == kind and ctx_key(e.get("ctx")) == want}


def add(entry):
    """Додає пункт нагору; той самий не дублюється."""
    entry = {**entry, "ctx": entry.get("ctx") or {}, "added": entry.get("added") or dt.date.today().isoformat()}
    entries = [e for e in load() if fav_id(e) != fav_id(entry)]
    entries.insert(0, entry)
    _save(entries[:LIMIT])
    return entry


def remove(fid):
    entries = [e for e in load() if fav_id(e) != fid]
    _save(entries)
    return entries


def toggle(entry):
    """Зірочка: немає — додати, є — прибрати. Повертає True, якщо пункт тепер в обраному."""
    fid = fav_id({**entry, "ctx": entry.get("ctx") or {}})
    if any(fav_id(e) == fid for e in load()):
        remove(fid)
        return False
    add(entry)
    return True


def find(fid):
    return next((e for e in load() if fav_id(e) == fid), None)


def remove_for_chart(chart_label):
    """Карту видалили — її обране (і пункти сумісності, де вона друга людина) більше не потрібне."""
    entries = [e for e in load() if e["chart"] != chart_label and e.get("ctx", {}).get("other") != chart_label]
    _save(entries)
    return entries


def relabel(old_label, new_label, new_name=None):
    """Карту перейменували: її обране — і як першої, і як другої людини сумісності — переходить на новий підпис."""
    entries = load()
    for e in entries:
        if e["chart"] == old_label:
            e["chart"] = new_label
        if e.get("ctx", {}).get("other") == old_label:
            e["ctx"] = {**e["ctx"], "other": new_label, **({"other_name": new_name} if new_name else {})}
    unique = {}
    for e in entries:                       # після перейменування два записи могли стати однаковими
        unique.setdefault(fav_id(e), e)
    _save(list(unique.values()))


def clear():
    try:
        path().unlink()
    except OSError:
        pass
