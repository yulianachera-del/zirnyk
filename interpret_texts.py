"""Усі тексти тлумачення в одному місці (зібрано з тематичних файлів).

- texts_core.py    — знаки, Сонце, Місяць, асцендент, планети в знаках, загальні фрази
- texts_houses.py  — планети в домах
- texts_aspects.py — аспекти для пар планет
- texts_base.py    — «Основа карти»: акценти, образи, форми карти, конфігурації
- texts_houses_chart.py — «Доми вашої карти»: опис домів, знак на куспіді, управитель дому в іншому домі

Самі тексти редагуйте в цих файлах; тут лише імпорт, щоб інші модулі мали одне джерело.
"""
from texts_core import *      # noqa: F401,F403
from texts_houses import *    # noqa: F401,F403
from texts_aspects import *   # noqa: F401,F403
from texts_base import *      # noqa: F401,F403
from texts_houses_chart import *   # noqa: F401,F403
