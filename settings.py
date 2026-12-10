"""Налаштування сайту (сторінка «Налаштування»): система домів, аспекти, кольори й мова колеса, коротке читання.

Зберігаються самі, поруч з історією карт (%LOCALAPPDATA%\\NatalChart\\settings.json, не OneDrive — лише цей
комп'ютер), і діють для всіх карт. Шлях можна змінити змінною середовища NATAL_SETTINGS (так роблять тести).
"""
import json
import os
from pathlib import Path

# ключ у сторінці → назва в файлі
KEYS = {"cfg_hs": "house_system", "cfg_major": "major_only", "cfg_theme": "wheel_theme", "cfg_lang": "wheel_lang",
        "cfg_short": "short_default"}


def path():
    custom = os.environ.get("NATAL_SETTINGS")
    if custom:
        return Path(custom)
    base = os.environ.get("LOCALAPPDATA") or str(Path.home())
    return Path(base) / "NatalChart" / "settings.json"


def load():
    try:
        data = json.loads(path().read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save(values):
    """values — {ключ у сторінці: значення}; у файл пишуться лише відомі налаштування."""
    data = {name: values[key] for key, name in KEYS.items() if key in values}
    try:
        path().parent.mkdir(parents=True, exist_ok=True)
        path().write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError:
        pass          # не вдалося записати — налаштування діють до кінця відкритої сторінки


def initial(defaults, allowed):
    """Значення для сторінки: збережене, якщо воно ще допустиме, інакше типове.
    defaults — {ключ у сторінці: типове}, allowed — {ключ: список допустимих значень або None}."""
    saved = load()
    out = {}
    for key, default in defaults.items():
        value = saved.get(KEYS[key], default)
        options = allowed.get(key)
        out[key] = value if (options is None and isinstance(value, type(default))) or (options and value in options) \
            else default
    return out
