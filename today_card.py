"""Картка «Сьогодні для вас» (10.12.2026, прохання користувачки): на першій сторінці після побудови — зведення дня
людською мовою. Дані — ті самі, що в бічній панелі: найточніший транзит Марса…Плутона (`sky_today.your_day` /
`transits.today_aspects`), Місяць неба на полудень UTC і його дім за куспідами карти, ретроградні Меркурій, Венера й
Марс за точними розворотами (`sky_today.retro_now`). Нічого не рахує сам."""
import datetime as dt
import html

import texts_today as T

PERSONAL_RETRO = ("Mercury", "Venus", "Mars")
HEAVY = {"Mars", "Saturn", "Uranus", "Neptune", "Pluto"}      # з'єднання з ними — не підтримка, а навантаження


def tone(planet, aspect):
    """easy / intense / hard для тексту: з'єднання з Юпітером — підтримка, з рештою — сильний вплив."""
    import transits as tr
    nature = tr.NATURE[aspect]
    if nature == "conj":
        return "intense" if planet in HEAVY else "easy"
    return "easy" if nature == "soft" else "hard"


def build(natal, day=None):
    """{"day", "main": (текст, порада), "mood", "pace", "why": [рядки]} — лише з даних бібліотеки."""
    import chart_base as cb
    import transits as tr
    import sky_today as sk
    from interpret import SIGN_LOC
    day = day or dt.date.today()
    found = tr.today_aspects(natal, tr.sky_on(natal, day))
    why = []
    if found:
        best = min(found, key=lambda a: abs(a.orbit))
        main = T.MAIN[best.p2_name][tone(best.p1_name, best.aspect)]
        why.append(T.WHY_MAIN.format(title=tr.title_of(best.p1_name, best.p2_name, best.aspect),
                                     orb=tr.fmt_orb(abs(best.orbit))))
    else:
        main = T.QUIET
        why.append(T.WHY_QUIET)
    sky = sk.sky(day)
    house = cb.house_of_longitude(natal, sky["moon_lon"])
    if house:
        mood = T.MOOD_HOUSE[house]
        why.append(T.WHY_MOON_HOUSE.format(house=house, sign=SIGN_LOC[sky["moon"]]))
    else:
        mood = T.MOOD_SIGN[sky["moon"]]
        why.append(T.WHY_MOON_SIGN.format(sign=SIGN_LOC[sky["moon"]]))
    retro = [p for p in PERSONAL_RETRO if sk.retro_now(day, p.lower())]
    pace = " ".join(T.PACE[p] for p in retro) if retro else T.PACE_NONE
    if sky["retro"]:
        why.append(T.WHY_RETRO.format(names=", ".join(sky["retro"])))
    if not retro:
        why.append(T.WHY_RETRO_NONE)
    return {"day": day, "main": main, "mood": mood, "pace": pace, "why": why}


def card_html(data, month_step):
    """Картка: три рядки й посилання на «Ваш місяць» (крок month_step). Дата — числом і місяцем."""
    import cards
    from cards import MONTH_GEN
    d = data["day"]
    date = f"{d.day} {MONTH_GEN[d.month - 1]}"
    text, tip = data["main"]
    rows = [(T.MAIN_LABEL, f"{html.escape(text)} <b>{html.escape(tip)}</b>"),
            (T.MOOD_LABEL, html.escape(data["mood"])),
            (T.PACE_LABEL, html.escape(data["pace"]))]
    body = "".join(f'<div class="nc-today-row"><span class="nc-today-label">{html.escape(label)}</span>'
                   f'<p>{value}</p></div>' for label, value in rows)
    more = cards.links_html(html.escape(T.MORE, quote=False),
                            [{"text": T.MORE_LINK, "step": month_step, "key": None}])
    return (f'<section class="nc-today"><h3 class="nc-today-title">☀︎ {html.escape(T.TITLE)} '
            f'<span>· {html.escape(date)}</span></h3>{body}<p class="nc-today-more">{more}</p>'
            f'{cards.why_html(data["why"])}</section>')


def _css():
    from site_theme import var
    accent, ink, text, muted, line, card = (var(n) for n in ("accent", "ink", "text", "muted", "line", "card"))
    return f"""<style>
.nc-today {{ border: 1px solid {line}; border-left: 3px solid {accent}; border-radius: 12px; background: {card};
  padding: .75rem 1rem .6rem; margin: 0 0 1rem; color: {text}; }}
.nc-today-title {{ font-size: 1.05rem; margin: 0 0 .45rem; color: {ink}; }}
.nc-today-title span {{ font-weight: 400; color: {muted}; }}
.nc-today-row {{ display: grid; grid-template-columns: 9.5rem 1fr; gap: .2rem .8rem; padding: .35rem 0;
  border-top: 1px dashed {line}; }}
.nc-today-row:first-of-type {{ border-top: 0; }}
.nc-today-label {{ font-size: .8rem; letter-spacing: .04em; text-transform: uppercase; color: {muted}; padding-top: .15rem; }}
.nc-today-row p, .nc-today-more {{ margin: 0; }}
.nc-today-more {{ font-size: .92rem; margin-top: .45rem; }}
@media (max-width: 640px) {{ .nc-today-row {{ grid-template-columns: 1fr; }} }}
.nc-tight .nc-today-row {{ grid-template-columns: 1fr; }}
</style>"""


CSS = _css()
