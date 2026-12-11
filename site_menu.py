"""Меню сайту (09.12.2026): пошук, словник, налаштування, «Про сайт», тема — в одній панелі праворуч.
Календар ретроградності — на панелі «Небо сьогодні», думка дня — у плаваючій зірці (правка користувачки того ж дня).

Як улаштовано:
- Кнопка меню (три риски, без слова) — у шапці праворуч (`button_html`). Це звичайна кнопка в браузері: клік лише додає клас
  `nc-menu-open` на <html>, сервер не чекає, сторінка не перемальовується.
- Сама панель — контейнер Streamlit `nc_menu` (у ньому справжні кнопки «Пошук», «Словник», «Налаштування»,
  «Про сайт»), закріплений праворуч під шапкою (`CSS`). Закрита панель — за правим краєм і невидима.
- Закривається: тією самою кнопкою, хрестиком у панелі, кліком по затемненню поруч, клавішею Escape, а також
  після вибору пункту (кнопки чи посилання) — щоб відкрита сторінка не лишалася під панеллю.
- Три бічні речі ніколи не відкриваються однією кнопкою: ліворуч — панель карти (колонка `nc_rail`, маршрут,
  «Ваші карти», «Побудувати нову карту») і стрілка » «Небо сьогодні»; праворуч — «☰ Меню». На вузькому екрані,
  де «Небо сьогодні» лягає поверх сторінки, відкриття меню закриває його, а відкриття неба — закриває меню.
"""
import html

import brand
from site_theme import var

TITLE = "Меню"
BUTTON_HINT = "Меню сайту: пошук, словник, налаштування, тема"
CLOSE_HINT = "Закрити меню"
SECTION_PAGES = "Розділи"
SECTION_LOOK = "Тема сайту"
SEARCH_LABEL = "Пошук по тлумаченню"
SEARCH_OFF_HINT = "Пошук по тлумаченню з'явиться, щойно ви побудуєте карту."
GLOSSARY_LABEL = "Словник термінів"
SETTINGS_LABEL = "Налаштування"
ABOUT_LABEL = "Про сайт і довідка"
ABOUT_TITLE = f"Про сайт «{brand.BRAND_NAME}»"
THEME_NOTE = "Сторінка на мить перезавантажиться, відкрита карта й крок лишаться."

# Текст вікна «Про сайт і довідка» (markdown). Місця на екрані названо так, як вони виглядають.
SOURCE_URL = "https://github.com/yulianachera-del/zirnyk"     # вимога AGPL: посилання на код сайту

ABOUT_MD = f"""**{brand.BRAND_NAME}** — {brand.BRAND_TAGLINE}. За датою, часом і місцем народження сайт будує карту
неба й пояснює її простими словами: де ваші опори, що дається легко, а де зона росту.

**Де що на сторінці**

- **Ліворуч — ваша карта.** Кнопка «Побудувати нову карту», «Ваші карти», «Обране» й маршрут тлумачення
  крок за кроком. На телефоні ця панель стоїть над текстом кроку.
- **Три риски ☰ праворуч угорі — меню:** пошук по тлумаченню, словник, налаштування, тема сайту й ця довідка.
- **Стрілка » угорі ліворуч — «Небо сьогодні»:** Місяць, Сонце й планети на сьогодні, ваш день, календар
  Місяця й календар ретроградності.
- **Зірка ✦ угорі праворуч — думка дня.** Натисніть на неї.
- **Назва сайту вгорі ліворуч** веде на головну сторінку. Відкрита карта не губиться: до неї можна повернутися.

**Як читати**

Ідіть за кроками маршруту, від загального до подробиць, і не намагайтеся прочитати все за раз. Слова,
підкреслені пунктиром, мають пояснення: наведіть на них курсор або торкніться. Перемикач «Коротко / Повністю»
над кроком залишає головне або показує весь текст.

**Ваші дані**

Карти, розрахунки, обране й налаштування зберігаються лише на цьому пристрої (у вашому браузері). Дані
народження надсилаються на сервер тільки для розрахунку й там не зберігаються. Видалити збережене можна в
«Налаштуваннях». Докладніше — у пункті меню «Конфіденційність».

**Як рахуємо**

Положення планет, доми й аспекти рахує бібліотека Kerykeion (Swiss Ephemeris). Тлумачення — авторські тексти,
складені за явними правилами з даних вашої карти, без штучного інтелекту.

**Відкритий код**

Код сайту відкритий за ліцензією GNU AGPL-3.0: [{SOURCE_URL}]({SOURCE_URL}).
"""


def button_html(open_=False):
    """Кнопка меню для шапки — лише три риски (без слова, правка користувачки 09.12.2026); назва — для читачів екрана.
    Риски — CSS, щоб значок однаково виглядав у всіх шрифтах."""
    return (f'<button type="button" class="nc-menu-btn" data-nc-menu aria-controls="nc-menu" '
            f'aria-expanded="{"true" if open_ else "false"}" aria-label="{TITLE}" title="{html.escape(BUTTON_HINT)}">'
            f'<span class="nc-menu-ico" aria-hidden="true"><i></i><i></i><i></i></span></button>' + SCRIPT)


def head_html():
    """Верх панелі: назва й хрестик."""
    return (f'<div class="nc-menu-head" id="nc-menu"><span class="nc-menu-title">{TITLE}</span>'
            f'<button type="button" class="nc-menu-close" data-nc-menu-close title="{CLOSE_HINT}" '
            f'aria-label="{CLOSE_HINT}">✕</button></div>')


def label_html(text):
    return f'<p class="nc-menu-label">{html.escape(text)}</p>'


# Клік ловимо на всій сторінці: кнопки Streamlit домальовує вже після запуску скрипту. У тексті скрипту не
# повинно бути HTML-тегів — інакше Streamlit його мовчки не запустить (test_14).
SCRIPT = """<script>
(function () {
  if (window.__ncMenu) return; window.__ncMenu = true;
  var root = document.documentElement;
  function isOpen() { return root.classList.contains('nc-menu-open'); }
  function scrim() {
    // затемнення — у тому самому шарі, що й панель (stAppViewContainer має свій z-index): з body воно лягло б
    // поверх панелі й перехоплювало б кліки по її кнопках
    var home = document.querySelector('[data-testid="stAppViewContainer"]') || document.body;
    var s = document.getElementById('nc-menu-scrim');
    if (!s) { s = document.createElement('div'); s.id = 'nc-menu-scrim'; }
    if (s.parentElement !== home) home.appendChild(s);
    return s;
  }
  function sync() {
    var open = isOpen();
    document.querySelectorAll('[data-nc-menu]').forEach(function (b) {
      b.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    var panel = document.querySelector('.st-key-nc_menu');
    if (panel) { panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-label', 'Меню сайту');
      panel.setAttribute('aria-hidden', open ? 'false' : 'true'); }
  }
  function setOpen(open) {
    scrim();
    root.classList.toggle('nc-menu-open', open);
    sync();
    if (open && window.innerWidth <= 767.98) {
      // «Небо сьогодні» на вузькому екрані лежить поверх сторінки — закриваємо, щоб не було двох панелей
      var close = document.querySelector('[data-testid="stSidebar"][data-collapsed="false"] [data-testid="stSidebarCollapseButton"] button');
      if (close) close.click();
    }
    if (open) {
      setTimeout(function () {
        var first = document.querySelector('.st-key-nc_menu .nc-menu-close');
        if (first) first.focus({preventScroll: true});
      }, 60);
    }
  }
  window.ncMenuClose = function () { if (isOpen()) setOpen(false); };
  document.addEventListener('click', function (e) {
    var t = e.target;
    if (!t || !t.closest) return;
    if (t.closest('[data-nc-menu]')) { e.preventDefault(); setOpen(!isOpen()); return; }
    if (t.closest('[data-nc-menu-close]') || t.id === 'nc-menu-scrim') { setOpen(false); return; }
    if (t.closest('[data-testid="stExpandSidebarButton"], [data-testid="stSidebarCollapsedControl"]')) {
      setOpen(false); return;
    }
    // обрали пункт меню (кнопку чи посилання) — панель закривається, відкрита сторінка видна одразу
    if (isOpen() && t.closest('.st-key-nc_menu') && t.closest('button:not([data-nc-theme]), a.nc-link')) {
      setTimeout(function () { setOpen(false); }, 0);
    }
  }, true);
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape' && isOpen() && !document.querySelector('[role="dialog"][aria-modal="true"]')) {
      setOpen(false);
      var b = document.querySelector('[data-nc-menu]');
      if (b) b.focus({preventScroll: true});
    }
  });
  // сторінку прокрутили — зірка «Думка дня» переїжджає в шапку (cards.THOUGHT_CSS, клас nc-scrolled). Прокручується
  // не вікно, а stMain, тому слухаємо прокрутку будь-якого елемента (scroll не спливає, ловимо на захопленні)
  // «Назад / Далі» (09.12.2026): поки людина читає вниз, плаваючі кнопки ховаються, щоб не закривати текст;
  // з'являються, коли гортають угору, стоять угорі сторінки або дійшли до кінця (клас nc-reading, cards.ROUTE_CSS)
  var lastY = 0;
  function docked() {
    var m = document.querySelector('[data-testid="stMain"]');
    var y = Math.max(m ? m.scrollTop : 0, window.scrollY || 0);
    root.classList.toggle('nc-scrolled', y > 70);
    var end = m ? m.scrollTop + m.clientHeight >= m.scrollHeight - 160 : false;
    if (y < 120 || end || y < lastY - 6) root.classList.remove('nc-reading');
    else if (y > lastY + 6) root.classList.add('nc-reading');
    if (Math.abs(y - lastY) > 6) lastY = y;
  }
  document.addEventListener('scroll', docked, {capture: true, passive: true});
  setInterval(docked, 1000);  // нова сторінка після кліку починається згори
  setInterval(sync, 700);     // після перемальовування Streamlit атрибути панелі мають лишатися правильними
})();
</script>"""

MONO = brand.MONO
WIDTH = "min(380px, 92vw)"
CSS = f"""<style>
/* кнопка «☰ Меню» в шапці праворуч */
.nc-menu-btn {{ display: inline-flex; align-items: center; justify-content: center; width: 2.6rem; height: 2.6rem;
  padding: 0; border-radius: 50%; border: 1px solid {var("soft-line")}; background: {var("card")}; color: {var("ink")};
  cursor: pointer;
  box-shadow: 0 2px 8px rgba(0,0,0,.08); transition: border-color .2s, background .2s; white-space: nowrap; }}
.nc-menu-btn:hover {{ border-color: {var("accent")}; }}
.nc-menu-btn:focus-visible {{ outline: 2px solid {var("accent")}; outline-offset: 2px; }}
.nc-menu-ico {{ display: inline-flex; flex-direction: column; justify-content: center; gap: 4px; width: 18px; }}
.nc-menu-ico i {{ display: block; height: 2px; border-radius: 2px; background: {var("accent")};
  transition: transform .25s, opacity .2s; }}
.nc-menu-open .nc-menu-btn {{ background: {var("on")}; color: {var("on-text")}; border-color: {var("on")}; }}
.nc-menu-open .nc-menu-ico i {{ background: {var("on-text")}; }}
.nc-menu-open .nc-menu-ico i:nth-child(1) {{ transform: translateY(6px) rotate(45deg); }}
.nc-menu-open .nc-menu-ico i:nth-child(2) {{ opacity: 0; }}
.nc-menu-open .nc-menu-ico i:nth-child(3) {{ transform: translateY(-6px) rotate(-45deg); }}

/* панель меню: праворуч під шапкою; закрита — за краєм і невидима (не ловить Tab і кліків) */
.st-key-nc_menu {{ position: fixed !important; top: 3.5rem; right: 0; bottom: 0; width: {WIDTH} !important;
  z-index: 999988; overflow-y: auto; overscroll-behavior: contain; padding: .9rem 1.1rem 2.2rem;
  gap: .55rem !important; flex-wrap: nowrap !important;
  background: {var("rail")}; border-left: 1px solid {var("line")}; box-shadow: -14px 0 34px rgba(0,0,0,.18);
  transform: translateX(104%); visibility: hidden; transition: transform .28s ease, visibility 0s linear .28s; }}
.nc-menu-open .st-key-nc_menu {{ transform: none; visibility: visible; transition: transform .28s ease; }}
/* місце контейнера в потоці сторінки не лишає проміжку */
[data-testid="stLayoutWrapper"]:has(> .st-key-nc_menu) {{ margin: 0 !important; height: 0; min-height: 0; }}
#nc-menu-scrim {{ position: fixed; inset: 3.5rem 0 0 0; z-index: 999987; background: rgba(20,16,12,.32);
  opacity: 0; pointer-events: none; transition: opacity .25s; }}
.nc-menu-open #nc-menu-scrim {{ opacity: 1; pointer-events: auto; }}
.nc-menu-head {{ display: flex; align-items: center; justify-content: space-between; gap: .6rem; }}
.nc-menu-title {{ font-family: {MONO}; font-size: .8rem; letter-spacing: .2em; text-transform: uppercase;
  color: {var("accent")}; }}
.nc-menu-close {{ width: 2.1rem; height: 2.1rem; border-radius: 50%; border: 1px solid {var("soft-line")};
  background: {var("card")}; color: {var("ink")}; cursor: pointer; font-size: .9rem; line-height: 1; }}
.nc-menu-close:hover {{ border-color: {var("accent")}; }}
.nc-menu-close:focus-visible {{ outline: 2px solid {var("accent")}; outline-offset: 2px; }}
.nc-menu-label {{ margin: .55rem 0 0; font-family: {MONO}; font-size: .66rem; letter-spacing: .16em;
  text-transform: uppercase; color: {var("muted")}; }}
/* пункти-розділи: рядки на всю ширину зі значком ліворуч */
.st-key-nc_menu_pages {{ gap: .15rem !important; background: {var("card")}; border: 1px solid {var("line")};
  border-radius: 12px; padding: .3rem; }}
.st-key-nc_menu_pages button {{ width: 100%; justify-content: flex-start; padding: .55rem .7rem !important;
  border-radius: 9px; min-height: 2.6rem; color: {var("ink")}; }}
.st-key-nc_menu_pages button > div {{ justify-content: flex-start; width: 100%; gap: .55rem; }}
.st-key-nc_menu_pages button:hover:not(:disabled) {{ background: {var("soft2")}; color: {var("accent")}; }}
.st-key-nc_menu_pages button [data-testid="stMarkdownContainer"] p {{ font-size: .95rem; }}
.st-key-nc_menu_pages button span[data-testid="stIconMaterial"] {{ color: {var("accent")}; }}
/* відкрита зараз сторінка (налаштування, пошук) */
.st-key-nc_menu_pages [data-testid="stBaseButton-primary"] {{ background: {var("current")} !important;
  color: {var("accent")} !important; border: 0 !important; box-shadow: inset 3px 0 0 {var("accent")}; }}
.st-key-nc_menu_pages [data-testid="stElementContainer"] {{ width: 100% !important; }}
.st-key-nc_menu .nc-theme-big {{ grid-template-columns: 1fr 1fr; }}
.st-key-nc_menu .nc-theme-big .nc-theme-btn {{ padding: .6rem .7rem; }}
.nc-menu-note {{ margin: .3rem 0 0; font-size: .78rem; color: {var("muted")}; }}
@media (max-width: 640px) {{
  .st-key-nc_menu {{ top: 3.3rem; }}
  #nc-menu-scrim {{ inset: 3.3rem 0 0 0; }}
  .nc-menu-btn {{ width: 2.3rem; height: 2.3rem; }}
}}
@media (prefers-reduced-motion: reduce) {{
  .st-key-nc_menu, .nc-menu-open .st-key-nc_menu, #nc-menu-scrim, .nc-menu-ico i {{ transition: none; }}
}}
</style>"""
