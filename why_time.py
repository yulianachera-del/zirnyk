"""«Чому так?» для транзитів, соляра й сумісності (10.12.2026, прохання користувачки: «У тлумаченні він уже є й додає
довіри»). Так само, як why.py для тлумачення: лише рядки з уже порахованого бібліотекою (положення, доми, куспіди,
аспекти з орбісом, точні дати) і правило. Нічого не рахує заново — лише дім за готовими куспідами
(chart_base.house_of_longitude), як решта проєкту. Пункт отримує поле "why"; показ — cards.why_html і report."""
import natal_core as nc
import why as W

ASPECT_GEN = {"conjunction": "з'єднання", "sextile": "секстиль", "square": "квадрат", "trine": "тригон",
              "opposition": "опозиція"}


def pos_in(s, attr, label, house=None, natal=None, of=""):
    """«Сатурн у небі: 18°29′ Водолій, 4-й дім вашої карти, ретроградний».
    house — номер дому самої карти s (None — з даних точки); natal — карта, за куспідами якої шукати дім
    (для неба й соляра щодо вашої карти); of — чий дім («соляра»), щоб не плутати з домами вашої карти."""
    p = getattr(s, attr.lower(), None)
    if p is None:
        return ""
    parts = [nc.fmt_pos(p.sign, p.position)]
    if natal is not None:
        import chart_base as cb
        h = cb.house_of_longitude(natal, p.abs_pos)
        if h:
            parts.append(f"{h}-й дім вашої карти")
    elif attr.lower() not in W.ANGLE_ATTRS and not _unknown_time(s):    # без часу народження домів немає
        h = house if house is not None else W.house_no(p)
        if h:
            parts.append(f"{h}-й дім{of}")
    if getattr(p, "retrograde", False) and attr.lower() not in W.ANGLE_ATTRS:
        parts.append("ретроградний")
    return f"{label}: " + ", ".join(parts)


def _unknown_time(s):
    import notime
    return bool(notime.of(s)) or getattr(s, "no_time", False)


def aspect_line(left, aspect, right, orb):
    return f"{left} — {nc.ASPECTS_UK.get(aspect, aspect)} — {right}, орбіс {W.orb(orb)}"


def cusps(s, h, of=""):
    """Куспіди дому й наступного: між ними й лежить дім."""
    if _unknown_time(s):
        return []
    try:
        return [W.cusp(s, h) + of, W.cusp(s, h % 12 + 1) + of]
    except AttributeError:              # без часу народження куспідів немає
        return []


# --- транзити ----------------------------------------------------------------------------------------------

TRANSIT_RULE = ("транзит діє, поки кут між планетою неба й точкою карти відрізняється від точного не більше ніж на "
                "3°; точна дата — коли різниця найменша")
HOUSE_RULE = "планета неба йде тим домом вашої карти, між куспідом якого й куспідом наступного стоїть її довгота"


def exact_lines(period):
    import transits as tr
    out = []
    for moment, orb in period["exacts"]:
        if moment in period.get("edge", ()):
            continue
        out.append(f"{'Точний аспект' if orb <= tr.EXACT_ORB else 'Найближче'}: {tr.fmt_day(tr._local_day(moment))}, "
                   f"орбіс {W.orb(orb)}")
    start, end = period["start"], period["end"]
    if start or end:
        span = " ".join(x for x in (f"з {tr.fmt_day(tr._local_day(start))}" if start else "",
                                    f"до {tr.fmt_day(tr._local_day(end))}" if end else "") if x)
        out.append(f"В орбісі 3°: {span}")
    return out


def transit_why(subject, sky, item, day, periods):
    import transits as tr
    planet, point = item["planet"], item["point"]
    name, pname = nc.PLANET_UK[planet], nc.PLANET_UK[point]
    lines = []
    if sky is not None and item.get("orb") is not None and "period" not in item:      # «Небо на обрану дату»
        lines.append(pos_in(sky, planet, f"{name} у небі {tr.fmt_day(day)} (полудень за всесвітнім часом)",
                            house=0 if nc_no_time(subject) else None,       # дім неба нічого не каже
                            natal=None if nc_no_time(subject) else subject))
        lines.append(W.pos(subject, point.lower()).replace(f"{pname}:", f"{pname} у вашій карті:", 1))
        lines.append(aspect_line(f"{name} неба", item["aspect"], f"{pname} карти", item["orb"]))
        period = next((p for p in periods if (p["planet"], p["point"], p["aspect"]) == (planet, point, item["aspect"])
                       and tr.is_active(p, day)), None)
    else:
        lines.append(W.pos(subject, point.lower()).replace(f"{pname}:", f"{pname} у вашій карті:", 1))
        period = item.get("period")
    if period:
        lines += exact_lines(period)
    lines.append(W.rule(TRANSIT_RULE))
    return W.dedupe(lines)


def nc_no_time(subject):
    import notime
    return notime.no_time(subject)


def add_transits(subject, sky, sections, day, periods):
    for section in sections:
        for item in section["items"]:
            if not item.get("planet"):
                continue
            if item.get("point"):
                item["why"] = transit_why(subject, sky, item, day, periods)
            elif item.get("house"):                       # «Де зараз повільні планети»
                planet = item["planet"]
                item["why"] = W.dedupe([pos_in(sky, planet, f"{nc.PLANET_UK[planet]} у небі", natal=subject),
                                        *cusps(subject, item["house"]), W.rule(HOUSE_RULE)])
    return sections


# --- соляр ---------------------------------------------------------------------------------------------------

SOLAR_ASPECT_RULE = "аспекти планет і кутів соляра до вашої карти — з орбісом до 3°"
TONE_RULE = ("Асцендент соляра задає тон року; управитель його знака — управитель року; дім вашої карти — за "
             "куспідами карти народження")
PHASE_RULE = "фаза — кут від Сонця до Місяця соляра, 8 фаз по 45°"
ANGLE_RULE = "планета на куті року — у 1-му, 4-му, 7-му чи 10-му домі соляра"


def solar_label(attr):
    return f"{W.name(attr)} соляра"


def add_solar(subject, sr, sections, moment_text=""):
    """sections — у порядку solar_sections: тон, Сонце, Місяць, кути, аспекти до карти."""
    import solar
    tone, sun, moon, angles, natal = sections
    for item in tone["items"]:
        if not item.get("planet"):
            continue
        h = item["house"]
        lines = [moment_text, pos_in(sr, "ascendant", "Асцендент соляра", natal=subject), *cusps(subject, h),
                 W.ruler(sr.ascendant.sign, item["planet"]), pos_in(sr, item["planet"], solar_label(item["planet"]), of=" соляра")]
        item["why"] = W.dedupe(lines + [W.rule(TONE_RULE)])
    for item in sun["items"]:
        if item.get("house"):
            item["why"] = W.dedupe([pos_in(sr, "sun", "Сонце соляра", house=solar.house_num(sr.sun), of=" соляра"),
                                    W.pos(subject, "sun").replace("Сонце:", "Сонце у вашій карті:", 1)])
    for item in moon["items"]:
        if "phase" in item:
            angle = (sr.moon.abs_pos - sr.sun.abs_pos) % 360
            item["why"] = [pos_in(sr, "sun", "Сонце соляра", of=" соляра"), pos_in(sr, "moon", "Місяць соляра", of=" соляра"),
                           f"Кут від Сонця до Місяця: {W.degrees(angle)}", W.rule(PHASE_RULE)]
        elif item.get("title"):
            item["why"] = [pos_in(sr, "moon", "Місяць соляра", house=solar.house_num(sr.moon), of=" соляра")]
    for item in angles["items"]:
        if item.get("planet"):
            item["why"] = W.dedupe([pos_in(sr, item["planet"], solar_label(item["planet"]), house=item["house"], of=" соляра"),
                                    *cusps(sr, item["house"], " (соляр)"), W.rule(ANGLE_RULE)])
    for item in natal["items"]:
        if item.get("aspect"):
            point, other = item["point"], item["natal"]
            item["why"] = W.dedupe([
                pos_in(sr, point, solar_label(point), house=None if point in ("Ascendant", "Medium_Coeli")
                       else solar.house_num(getattr(sr, point.lower())), of=" соляра"),
                W.pos(subject, other.lower()).replace(f"{W.name(other)}:", f"{W.name(other)} у вашій карті:", 1),
                aspect_line(solar_label(point), item["aspect"], f"{W.name(other)} карти", item["orb"]),
                W.rule(SOLAR_ASPECT_RULE)])
    return sections


# --- сумісність ----------------------------------------------------------------------------------------------

SYN_ASPECT_RULE = ("аспекти між картами рахує бібліотека зі своїми орбісами; Уран, Нептун і Плутон — лише до "
                   "особистих точок і з орбісом до 3°")
OVERLAY_RULE = "планета однієї карти стоїть у тому домі іншої, між куспідами якого лежить її довгота (рахує бібліотека)"
SCORE_RULE = "бал Чіро Дішеполо рахує бібліотека: кожне правило додає свої бали"
COMP_RULE = "композит — середні точки двох карт; доми композиту — теж середні (рахує бібліотека)"


def add_synastry(a, b, other_name, sections, composite=None):
    """sections — як у synastry_reading: загальна картина, зв'язки, ваші доми, доми іншої людини, композит."""
    you, them = "ви", other_name
    overview, aspects, theirs, yours = sections[:4]
    for item in overview["items"]:
        if "rules" in item:
            item["why"] = [f"{text}: +{points}" for text, points in item["rules"]] + [W.rule(SCORE_RULE)]
        elif "mine" in item and isinstance(item["mine"], dict):
            item["why"] = [f"Стихії ({you}): " + _who(_planets(a)), f"Стихії ({them}): " + _who(_planets(b))]
    for item in aspects["items"]:
        if item.get("aspect"):
            m, t = item["mine"], item["theirs"]
            item["why"] = W.dedupe([pos_in(a, m, f"{W.name(m)} ({you})"), pos_in(b, t, f"{W.name(t)} ({them})"),
                                    aspect_line(f"{W.name(m)} ({you})", item["aspect"], f"{W.name(t)} ({them})",
                                                item["orb"]),
                                    W.rule(SYN_ASPECT_RULE)])
    for section, owner, guest, owner_name, guest_name in ((theirs, a, b, you, them), (yours, b, a, them, you)):
        for item in section["items"]:
            if item.get("planets"):
                item["why"] = W.dedupe([*[pos_in(guest, p, f"{W.name(p)} ({guest_name})", house=0)
                                          for p in item["planets"]],
                                        *cusps(owner, item["house"], f" ({owner_name})"), W.rule(OVERLAY_RULE)])
    if composite is not None and len(sections) > 4:
        for item in sections[4]["items"]:
            points = [item["point"]] if item.get("point") else ["Sun", "Moon"] if item.get("aspect") else \
                [W.lib(p) for p in item.get("planets", [])]
            if not points or not item.get("title"):
                continue
            lines = []
            for p in points:
                lines += [pos_in(composite, p, f"{W.name(p)} композиту"),
                          pos_in(a, p, f"{W.name(p)} ({you})", house=0), pos_in(b, p, f"{W.name(p)} ({them})", house=0)]
            item["why"] = W.dedupe(lines + [W.rule(COMP_RULE)])
    return sections


def _planets(s):
    import interpret as it
    return it.balance(s)["planets"]


def _who(planets):
    return "; ".join(f"{el} {len(ps)}" + (f" — {', '.join(W.name(p) for p in ps)}" if ps else "")
                     for el, ps in planets.items())
