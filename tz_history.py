"""Історичний довідник часу.

База часових поясів IANA зберігає історію лише одного «опорного» міста кожної зони (для України це Київ).
Міста, які до 1970 року належали іншій державі або жили за іншим часом, отримують через це хибний час.
Цей файл перелічує такі регіони й періоди та вказує зону IANA, історія якої їм насправді відповідає.

Кожне правило: країна + регіон (або перелік міст) + період -> зона. Періоди: [початок, кінець).
Правила з approximate=True спираються на приблизні дати (війна, зміна влади) і показуються з попередженням.
"""
from dataclasses import dataclass
from datetime import date
from typing import Optional

MIN, MAX = date(1, 1, 1), date(9999, 12, 31)


@dataclass(frozen=True)
class Rule:
    cc: str
    start: date
    end: date
    zone: str
    note: str
    anchors: tuple = ()        # міста, чиї області (admin1) охоплює правило
    names: tuple = ()          # або конкретні міста (назви GeoNames)
    exclude: tuple = ()        # міста-винятки всередині області
    approximate: bool = False


def d(y, m=1, day=1):
    return date(y, m, day)


# --- Зони, де до запровадження поясного часу кожне місто жило за власним сонячним часом,
#     хоча база IANA приписує всім час опорного міста (пари: зона, скорочення в базі).
CITY_MEAN_TIME = {
    ("Europe/Kyiv", "KMT"), ("Europe/Moscow", "MMT"), ("Europe/Minsk", "MMT"),
    ("Europe/Simferopol", "SMT"), ("Europe/Chisinau", "CMT"), ("Asia/Yekaterinburg", "PMT"),
}

GALICIA = ("Lviv", "Ternopil", "Ivano-Frankivsk")
VOLHYNIA = ("Lutsk", "Rivne")
S_BESSARABIA = ("Izmayil", "Bilhorod-Dnistrovskyi", "Kiliya", "Reni", "Bolhrad", "Artsyz")
ALSACE_MOSELLE = ("Strasbourg", "Mulhouse", "Colmar", "Metz", "Thionville", "Haguenau", "Schiltigheim",
                  "Illkirch-Graffenstaden", "Saint-Louis", "Forbach", "Sarreguemines", "Saint-Avold",
                  "Montigny-lès-Metz", "Sélestat", "Bischheim", "Lingolsheim", "Hayange", "Illzach",
                  "Wittenheim", "Yutz")
FINNISH_KARELIA = ("Vyborg", "Priozërsk", "Svetogorsk", "Sortavala")
TRANSYLVANIA = ("Cluj-Napoca", "Braşov", "Sibiu", "Târgu Mureş", "Oradea", "Arad", "Timişoara", "Baia Mare",
                "Satu Mare", "Alba Iulia", "Deva", "Bistriţa", "Zalău", "Miercurea-Ciuc", "Sfântu Gheorghe", "Reşiţa")
N_TRANSYLVANIA = ("Cluj-Napoca", "Oradea", "Baia Mare", "Satu Mare", "Bistriţa", "Zalău", "Târgu Mureş",
                  "Miercurea-Ciuc", "Sfântu Gheorghe")
PL_GERMAN_TO_1945 = ("Wrocław", "Opole", "Szczecin", "Zielona Góra", "Olsztyn")
PL_SILESIA_RUSSIAN = ("Częstochowa", "Sosnowiec", "Dąbrowa Górnicza", "Będzin", "Zawiercie", "Myszków", "Czeladź")
PL_SILESIA_AUSTRIAN = ("Bielsko-Biala", "Bielsko-Biała", "Cieszyn", "Żywiec", "Czechowice-Dziedzice")

AUSTRIA = "до 1918 р. місто належало Австро-Угорщині і жило за середньоєвропейським часом"
POLAND = "у 1918–1939 рр. місто належало Польщі і жило за варшавським часом"
GERMAN_OCC = "у роки німецької окупації діяв берлінський час (дати окупації взято за обласним центром)"
GERMANY = "до 1945 р. місто належало Німеччині і жило за берлінським часом"

RULES = [
    # ================= Україна =================
    Rule("UA", MIN, d(1918, 11), "Europe/Vienna", AUSTRIA, anchors=GALICIA),
    Rule("UA", d(1918, 11), d(1922, 6), "Europe/Warsaw", POLAND + " (у 1918–1922 рр. дані приблизні)",
         anchors=GALICIA, approximate=True),
    Rule("UA", d(1922, 6), d(1939, 9, 22), "Europe/Warsaw", POLAND, anchors=GALICIA),
    Rule("UA", d(1941, 6, 30), d(1944, 7, 27), "Europe/Warsaw", GERMAN_OCC, anchors=GALICIA, approximate=True),

    Rule("UA", d(1920, 9, 20), d(1939, 9, 22), "Europe/Warsaw", POLAND, anchors=VOLHYNIA),
    Rule("UA", d(1941, 6, 28), d(1944, 2, 5), "Europe/Berlin", GERMAN_OCC, anchors=VOLHYNIA, approximate=True),

    Rule("UA", MIN, d(1918, 11), "Europe/Budapest",
         "до 1918 р. Закарпаття належало Угорщині і жило за середньоєвропейським часом", anchors=("Uzhhorod",)),
    Rule("UA", d(1918, 11), d(1939, 3, 18), "Europe/Prague",
         "у 1919–1939 рр. Закарпаття належало Чехословаччині і жило за празьким часом", anchors=("Uzhhorod",)),
    Rule("UA", d(1939, 3, 18), d(1944, 10, 27), "Europe/Budapest",
         "у 1939–1944 рр. Закарпаття було під владою Угорщини і жило за будапештським часом",
         anchors=("Uzhhorod",), approximate=True),
    Rule("UA", d(1944, 10, 27), d(1945, 6, 29), "Etc/GMT-1",
         "до приєднання до УРСР у червні 1945 р. на Закарпатті лишався середньоєвропейський час",
         anchors=("Uzhhorod",), approximate=True),

    Rule("UA", MIN, d(1918, 11, 11), "Europe/Vienna", AUSTRIA, anchors=("Chernivtsi",)),
    Rule("UA", d(1918, 11, 11), d(1940, 6, 28), "Europe/Bucharest",
         "у 1918–1940 рр. Буковина належала Румунії і жила за бухарестським часом", anchors=("Chernivtsi",)),
    Rule("UA", d(1941, 7, 5), d(1944, 3, 29), "Europe/Bucharest",
         "у 1941–1944 рр. Буковина була під владою Румунії", anchors=("Chernivtsi",), approximate=True),

    Rule("UA", MIN, d(1940, 6, 28), "Europe/Chisinau",
         "до 1940 р. південь Бессарабії жив за тим самим часом, що й Кишинів (з 1918 р. румунським)",
         names=S_BESSARABIA),
    Rule("UA", d(1941, 7, 22), d(1944, 8, 25), "Europe/Chisinau",
         "у 1941–1944 рр. південь Бессарабії був під владою Румунії", names=S_BESSARABIA, approximate=True),

    Rule("UA", d(1941, 10, 16), d(1944, 4, 10), "Europe/Bucharest",
         "у 1941–1944 рр. Одещина була під румунською окупацією (час бухарестський, дані приблизні)",
         anchors=("Odesa",), approximate=True),
] + [
    Rule("UA", start, end, "Europe/Berlin", GERMAN_OCC, anchors=(anchor,), approximate=True)
    for anchor, start, end in [
        ("Kharkiv", d(1941, 10, 25), d(1943, 2, 16)), ("Kharkiv", d(1943, 3, 16), d(1943, 8, 23)),
        ("Dnipro", d(1941, 8, 25), d(1943, 10, 25)), ("Zaporizhzhya", d(1941, 10, 4), d(1943, 10, 14)),
        ("Donetsk", d(1941, 10, 21), d(1943, 9, 8)), ("Luhansk", d(1942, 7, 17), d(1943, 2, 14)),
        ("Poltava", d(1941, 9, 18), d(1943, 9, 23)), ("Chernihiv", d(1941, 9, 9), d(1943, 9, 21)),
        ("Sumy", d(1941, 10, 10), d(1943, 9, 2)), ("Zhytomyr", d(1941, 7, 9), d(1943, 12, 31)),
        ("Vinnytsya", d(1941, 7, 19), d(1944, 3, 20)), ("Kherson", d(1941, 8, 19), d(1944, 3, 13)),
        ("Mykolayiv", d(1941, 8, 17), d(1944, 3, 28)), ("Kropyvnytskyi", d(1941, 8, 5), d(1944, 1, 8)),
        ("Cherkasy", d(1941, 8, 22), d(1943, 12, 14)), ("Khmelnytskyi", d(1941, 7, 8), d(1944, 3, 25)),
    ]
] + [
    # ================= Білорусь =================
    Rule("BY", d(1920, 10, 12), d(1939, 9, 22), "Europe/Warsaw", POLAND, anchors=("Brest", "Hrodna")),
    Rule("BY", d(1941, 6, 22), d(1944, 7, 28), "Europe/Berlin", GERMAN_OCC, anchors=("Brest",), approximate=True),
    Rule("BY", d(1941, 6, 23), d(1944, 7, 16), "Europe/Berlin", GERMAN_OCC, anchors=("Hrodna",), approximate=True),
    Rule("BY", d(1941, 8, 19), d(1943, 11, 26), "Europe/Berlin", GERMAN_OCC, anchors=("Homyel'",), approximate=True),
    Rule("BY", d(1941, 7, 11), d(1944, 6, 26), "Europe/Berlin", GERMAN_OCC, anchors=("Vitebsk",), approximate=True),

    # ================= Молдова (лівий берег Дністра) =================
    Rule("MD", d(1918, 1, 1), d(1940, 8, 2), "Europe/Kyiv",
         "у 1918–1940 рр. лівий берег Дністра належав радянській Україні, а не Румунії", anchors=("Tiraspol",)),

    # ================= Росія: колишні фінські міста =================
    Rule("RU", MIN, d(1940, 3, 13), "Europe/Helsinki",
         "до 1940 р. місто належало Фінляндії і жило за гельсінським часом", names=FINNISH_KARELIA),
    Rule("RU", d(1941, 8, 30), d(1944, 9, 19), "Europe/Helsinki",
         "у 1941–1944 рр. місто знову було під владою Фінляндії", names=FINNISH_KARELIA, approximate=True),

    # ================= Литва =================
    Rule("LT", MIN, d(1923, 1, 15), "Europe/Berlin", "до 1923 р. Клайпеда (Мемель) належала Німеччині",
         names=("Klaipėda",)),
    Rule("LT", d(1939, 3, 22), d(1945, 1, 28), "Europe/Berlin", "у 1939–1945 рр. Клайпеда належала Німеччині",
         names=("Klaipėda",), approximate=True),

    # ================= Польща =================
    Rule("PL", MIN, d(1945, 5, 8), "Europe/Berlin", GERMANY, anchors=PL_GERMAN_TO_1945),
    Rule("PL", MIN, d(1945, 3, 30), "Europe/Berlin", GERMANY + " (Гданськ у 1920–1939 рр. був вільним містом)",
         names=("Gdańsk", "Sopot", "Słupsk", "Lębork", "Malbork", "Kwidzyn", "Gliwice", "Zabrze", "Bytom")),
    Rule("PL", MIN, d(1918, 11), "Europe/Vienna", AUSTRIA, names=PL_SILESIA_AUSTRIAN),
    Rule("PL", MIN, d(1922, 6, 20), "Europe/Berlin", "до 1922 р. Верхня Сілезія належала Німеччині",
         anchors=("Katowice",), exclude=PL_SILESIA_RUSSIAN + PL_SILESIA_AUSTRIAN),
    Rule("PL", MIN, d(1919, 1, 1), "Europe/Berlin", "до 1919 р. Великопольща належала Німеччині", anchors=("Poznań",)),
    Rule("PL", MIN, d(1920, 2, 1), "Europe/Berlin", "до 1920 р. Помор'я належало Німеччині",
         anchors=("Bydgoszcz", "Gdańsk")),
    Rule("PL", MIN, d(1918, 11), "Europe/Vienna", AUSTRIA, anchors=("Kraków", "Rzeszów")),

    # ================= Румунія =================
    Rule("RO", MIN, d(1918, 12), "Europe/Budapest",
         "до 1918 р. Трансильванія належала Угорщині і жила за середньоєвропейським часом", anchors=TRANSYLVANIA),
    Rule("RO", d(1940, 9, 5), d(1944, 10, 25), "Europe/Budapest",
         "у 1940–1944 рр. Північна Трансильванія була під владою Угорщини", anchors=N_TRANSYLVANIA, approximate=True),

    # ================= Франція =================
    Rule("FR", d(1871, 5, 10), d(1918, 11, 22), "Europe/Berlin",
         "у 1871–1918 рр. Ельзас і Лотарингія належали Німеччині", names=ALSACE_MOSELLE),

    # ================= Північна Ірландія =================
    Rule("GB", MIN, d(1916, 10, 1), "Europe/Dublin",
         "до жовтня 1916 р. вся Ірландія жила за дублінським часом (на 25 хвилин позаду Гринвіча)",
         anchors=("Belfast",)),
]

# Перехід з юліанського («старого») календаря на григоріанський: країна -> дата переходу.
OLD_STYLE_UNTIL = {
    "RU": d(1918, 2, 14), "BY": d(1918, 2, 14), "UA": d(1918, 3, 1), "MD": d(1918, 2, 14),
    "RO": d(1919, 4, 14), "BG": d(1916, 4, 14), "GR": d(1923, 3, 1), "RS": d(1919, 1, 28), "ME": d(1919, 1, 28),
}
# Області, які тоді входили до держав із григоріанським календарем.
GREGORIAN_ANCHORS = {"UA": GALICIA + ("Uzhhorod", "Chernivtsi"), "RO": TRANSYLVANIA, "RU": FINNISH_KARELIA + ("Kaliningrad",)}

_index = None
missing_anchors = []


def _build_index(cities):
    """(країна, назва міста) -> код області. Якщо назв кілька, беремо найбільше місто."""
    idx = {}
    for c in sorted(cities, key=lambda c: c["pop"]):
        idx[(c["cc"], c["name"])] = c.get("admin1")
    return idx


def init(cities):
    global _index
    if _index is None:
        _index = _build_index(cities)
        for rule in RULES:
            for a in rule.anchors:
                if (rule.cc, a) not in _index and (rule.cc, a) not in missing_anchors:
                    missing_anchors.append((rule.cc, a))


def _admin1_set(cc, anchors):
    return {_index.get((cc, a)) for a in anchors} - {None}


def _matches(rule, city):
    name = city.get("rule_name") or city["name"]   # для місця за координатами: найближче місто
    if city["cc"] != rule.cc or name in rule.exclude:
        return False
    if rule.names and name in rule.names:
        return True
    return bool(rule.anchors) and city.get("admin1") in _admin1_set(rule.cc, rule.anchors)


def find_rule(city, day) -> Optional[Rule]:
    """Перше правило, що підходить місту на цю дату (або None)."""
    for rule in RULES:
        if rule.start <= day < rule.end and _matches(rule, city):
            return rule
    return None


def old_style_warning(city, day) -> Optional[str]:
    """Попередження про можливий «старий стиль» дати в документах."""
    until = OLD_STYLE_UNTIL.get(city["cc"])
    if not until or day >= until:
        return None
    anchors = GREGORIAN_ANCHORS.get(city["cc"], ())
    if (city.get("rule_name") or city["name"]) in anchors or city.get("admin1") in _admin1_set(city["cc"], anchors):
        return None
    return (f"До {until.strftime('%d.%m.%Y')} тут діяв юліанський календар («старий стиль»). "
            "Якщо дата взята зі старих документів, вона може бути за старим стилем: "
            "тоді додайте 13 днів для 1900–1918 рр. (12 днів для 1800–1900 рр.).")
