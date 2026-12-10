"""Де лежать особисті дані відвідувача: карти (history), розрахунки (calcs), «Обране» (favorites), налаштування.

Два режими (10.12.2026, підготовка до публічного сайту):
- **files** (типово, запуск на своєму комп'ютері): JSON-файли в %LOCALAPPDATA%\\NatalChart, як і раніше.
- **browser** (сайт, змінна середовища NATAL_STORAGE=browser): дані лежать лише в браузері самого
  відвідувача (localStorage, ключі «zirnyk:<назва>»). На сервері нічиїх дат народження немає, а відвідувачі
  не бачать даних одне одного. Поки сторінка відкрита, копія даних — у st.session_state цього відвідувача;
  кожна зміна йде в браузер під час наступного оновлення сторінки (компонент `sync`).

Модулі history/calcs/favorites/settings викликають лише read / write / delete і не знають, який режим діє.
"""
import os
from pathlib import Path

PREFIX = "zirnyk:"
NAMES = ("history", "calcs", "favorites", "settings")
STATE = "_nc_store"          # у st.session_state: дані, ще не записані в браузер зміни, стан завантаження


def server():
    """Сайт на сервері (змінна NATAL_SERVER=1): дані в браузері відвідувачів, без автоперезавантаження модулів."""
    return os.environ.get("NATAL_SERVER", "").strip().lower() in ("1", "true", "yes")


def mode():
    chosen = os.environ.get("NATAL_STORAGE", "").strip().lower()
    if chosen in ("browser", "files"):
        return chosen
    return "browser" if server() else "files"


def _state():
    import streamlit as st
    if STATE not in st.session_state:
        st.session_state[STATE] = {"data": {}, "pending": {}, "seq": 0, "loaded": False, "available": True}
    return st.session_state[STATE]


def read(name, path):
    """Збережений текст (JSON) або None, якщо нічого немає."""
    if mode() == "browser":
        return _state()["data"].get(name)
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError:
        return None


def write(name, path, text):
    if mode() == "browser":
        s = _state()
        s["data"][name] = text
        s["pending"][name] = text
        s["seq"] += 1
        return
    try:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(text, encoding="utf-8")
    except OSError:
        pass          # немає доступу до папки — застосунок працює й без збереження


def delete(name, path):
    if mode() == "browser":
        s = _state()
        s["data"].pop(name, None)
        s["pending"][name] = None
        s["seq"] += 1
        return
    try:
        Path(path).unlink()
    except OSError:
        pass


def available():
    """False — браузер не дає зберігати (приватний режим, заборонене сховище): дані живуть до закриття вкладки."""
    return mode() != "browser" or _state()["available"]


# --- зв'язок з браузером --------------------------------------------------------------------------------------

# Викликається при кожному оновленні компонента. Спершу записує в localStorage зміни, яких ще не було
# (номер seq — щоб не записувати двічі), потім, якщо Python ще не має даних, читає їх і надсилає.
_JS = """
export default function(component) {
  const { data, setStateValue } = component;
  const P = "%PREFIX%";
  let ok = true;
  try { localStorage.setItem(P + "__check", "1"); localStorage.removeItem(P + "__check"); } catch (e) { ok = false; }
  const mem = window.__zirnykStore || (window.__zirnykStore = { seq: 0 });
  if (ok && data && data.writes && data.seq > mem.seq) {
    for (const [name, text] of Object.entries(data.writes)) {
      try {
        if (text === null) localStorage.removeItem(P + name); else localStorage.setItem(P + name, text);
      } catch (e) { /* сховище переповнене — лишається попередня версія */ }
    }
    mem.seq = data.seq;
  }
  if (data && data.need) {
    const items = {};
    if (ok) {
      for (const name of data.names) {
        const text = localStorage.getItem(P + name);
        if (text !== null) items[name] = text;
      }
    }
    setStateValue("loaded", { ok: ok, items: items });
  }
}
""".replace("%PREFIX%", PREFIX)

_CSS = ":host { display: none; }"
_component = None


def _mount():
    global _component
    if _component is None:
        import streamlit as st
        _component = st.components.v2.component("zirnyk_store", js=_JS, css=_CSS)
    return _component


def _noop():
    pass


def sync(where="top"):
    """Ставить на сторінку невидимий зв'язок з браузером. Повертає True, коли дані відвідувача вже є в пам'яті.

    where="top" — на початку сторінки: завантажує дані (перший раз) і записує зміни з попередніх дій;
    where="end" — наприкінці: записує зміни, зроблені під час цього оновлення, щоб вони не загубилися,
    якщо людина одразу закриє вкладку.
    У режимі files нічого не робить.
    """
    if mode() != "browser":
        return True
    s = _state()
    need = where == "top" and not s["loaded"]
    result = _mount()(key=f"zirnyk_store_{where}", height=0,
                      data={"need": need, "names": list(NAMES), "writes": s["pending"], "seq": s["seq"]},
                      default={"loaded": None}, on_loaded_change=_noop)
    got = result.get("loaded") if hasattr(result, "get") else None
    if not s["loaded"] and isinstance(got, dict):
        items = got.get("items") or {}
        for name, text in items.items():
            if name in NAMES and isinstance(text, str) and name not in s["pending"]:
                s["data"][name] = text
        s["available"] = bool(got.get("ok"))
        s["loaded"] = True
    return s["loaded"]
