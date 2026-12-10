"""Українські підписи на колі карти (у Kerykeion української немає — передаємо власний мовний пакет).

Лише написи на малюнку; на розрахунок не впливає. Мова «UA» — наша, «EN» — вбудована в бібліотеку.
"""
LANGUAGES = {"UA": "Українська", "EN": "English"}

UK_PACK = {
    "info": "Інформація", "cusp": "Дім", "longitude": "Довгота", "latitude": "Широта",
    "north": "Північ", "east": "Схід", "south": "Південь", "west": "Захід",
    "fire": "Вогонь", "earth": "Земля", "air": "Повітря", "water": "Вода", "and_word": "і",
    "transits": "Транзити для", "type": "Тип", "couple_aspects": "Аспекти пари", "synastry_aspects": "Аспекти пари",
    "transit_aspects": "Транзитні аспекти", "planets_and_house": "Точки для", "transit_name": "На момент транзиту",
    "lunar_phase": "Фаза Місяця", "lunation_day": "День місячного циклу", "diurnality": "День/Ніч",
    "diurnal": "Денна", "nocturnal": "Нічна", "polar_fallback": "полярна заміна", "day": "День",
    "composite_chart": "Композитна карта", "midpoints": "Середні точки",
    "north_letter": "Пн", "east_letter": "Сх", "south_letter": "Пд", "west_letter": "Зх",
    "tropical": "Тропічний", "sidereal": "Сидеричний", "zodiac": "Зодіак", "ayanamsa": "Аянамса",
    "apparent_geocentric": "Видимий геоцентричний", "heliocentric": "Геліоцентричний",
    "topocentric": "Топоцентричний", "true_geocentric": "Істинний геоцентричний",
    "chart_contents": "{points} точок, {aspects} аспектів",
    "new_moon": "Молодик", "waxing_crescent": "Молодий серп", "first_quarter": "Перша чверть",
    "waxing_gibbous": "Зростаючий Місяць", "full_moon": "Повня", "waning_gibbous": "Спадний Місяць",
    "last_quarter": "Остання чверть", "waning_crescent": "Старий серп",
    "houses": "Доми", "domification": "Система домів",
    "houses_system_A": "Рівнодомна", "houses_system_B": "Алькабіцій", "houses_system_C": "Кампанус",
    "houses_system_D": "Рівнодомна (MC)", "houses_system_K": "Кох", "houses_system_M": "Моринус",
    "houses_system_O": "Порфирій", "houses_system_P": "Плацидус", "houses_system_R": "Регіомонтан",
    "houses_system_W": "Цілі знаки",
    "Natal": "Натальна", "Transit": "Транзит", "solar_return": "Соляр", "lunar_return": "Лунар",
    "return_aspects": "Аспекти натал — повернення", "inner_wheel": "Внутрішнє коло",
    "outer_wheel": "Зовнішнє коло", "house_position_comparison": "Порівняння положень у домах",
    "cusp_position_comparison": "Порівняння куспідів", "transit_cusp": "Транзитний куспід",
    "return_cusp": "Куспід повернення", "house": "Дім", "return_point": "Точка повер.", "Return": "Повернення",
    "natal": "Радикс", "perspective_type": "Перспектива", "location": "Місце", "day_of_week": "День тижня",
    "weekdays": {"Monday": "Понеділок", "Tuesday": "Вівторок", "Wednesday": "Середа", "Thursday": "Четвер",
                 "Friday": "П'ятниця", "Saturday": "Субота", "Sunday": "Неділя"},
    "elements": "Стихії", "qualities": "Хрести", "cardinal": "Кардинальний", "fixed": "Фіксований",
    "mutable": "Мутабельний", "birth_chart": "Натальна карта", "chart_info_natal_label": "Натальна",
    "chart_info_transit_label": "Транзит", "point": "Точка", "transit": "Транзит",
    "transit_point": "Транзитна точка", "natal_house": "Натальний дім", "house_position": "Положення в домі",
    "celestial_points": {
        "Sun": "Сонце", "Moon": "Місяць", "Mercury": "Меркурій", "Venus": "Венера", "Mars": "Марс",
        "Jupiter": "Юпітер", "Saturn": "Сатурн", "Uranus": "Уран", "Neptune": "Нептун", "Pluto": "Плутон",
        "Ascendant": "Асц", "Medium_Coeli": "MC", "Descendant": "Дсц", "Imum_Coeli": "IC",
        "True_North_Lunar_Node": "Пн. вузол (іст.)", "Mean_North_Lunar_Node": "Пн. вузол",
        "True_South_Lunar_Node": "Пд. вузол (іст.)", "Mean_South_Lunar_Node": "Пд. вузол",
        "Chiron": "Хірон", "Mean_Lilith": "Ліліт", "True_Lilith": "Ліліт (іст.)", "Earth": "Земля",
        "Pars_Fortunae": "Колесо Фортуни", "Vertex": "Вертекс", "Anti_Vertex": "Антивертекс",
    },
}


def _merge(base, extra):
    out = dict(base)
    for key, value in extra.items():
        out[key] = _merge(base.get(key, {}), value) if isinstance(value, dict) else value
    return out


def full_pack():
    """Для нової мови бібліотека вимагає всі написи: основа — англійські, поверх — наші українські.
    Англійськими лишаються лише рідкісні точки й системи домів, яких на наших колах немає."""
    from kerykeion.settings.translation_strings import LANGUAGE_SETTINGS
    return _merge(LANGUAGE_SETTINGS["EN"], UK_PACK)


def drawer_options(lang):
    """Параметри мови для ChartDrawer: українська — власним пакетом, інші — вбудовані в бібліотеку."""
    if lang == "UA":
        return {"chart_language": "UA", "language_pack": full_pack()}
    return {"chart_language": lang}
