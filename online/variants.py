# -*- coding: utf-8 -*-
"""Класичні значення карт для окремих гравців.

Усі грають збалансованими картами з cards.py. Гравці з CLASSIC_UIDS грають «класичними» значеннями
Броні (як було до переходу на правило «Броня зрізає шкоду»): Броня 2–3 і Нові заклепки +2.
Картинки класичних карт: static/cards/classic/{,en/,ru/}<id>.webp.
"""
import cards as C
import game_core as G

CLASSIC_UIDS = set()   # порожньо: усі грають однаковими картами

_ARMOR = {'Н2-02': 2, 'Н2-03': 2, 'Н2-06': 3, 'Н2-13': 2, 'НР-03': 2}

TEXT = {
    'uk': {'Н2-02': 'Броня 2', 'Н2-03': 'Охоронець. Броня 2.', 'Н2-06': 'Броня 3',
           'Н2-11': 'Дружня істота: Зцілення 3 і +2 Броні.', 'Н2-13': 'Броня 2. Шипи 1.', 'НР-03': 'Охоронець. Броня 2.'},
    'en': {'Н2-02': 'Armor 2', 'Н2-03': 'Guardian. Armor 2.', 'Н2-06': 'Armor 3',
           'Н2-11': 'A friendly creature: Heal 3 and +2 Armor.', 'Н2-13': 'Armor 2. Thorns 1.', 'НР-03': 'Guardian. Armor 2.'},
    'ru': {'Н2-02': 'Броня 2', 'Н2-03': 'Страж. Броня 2.', 'Н2-06': 'Броня 3',
           'Н2-11': 'Дружественное существо: Исцеление 3 и +2 Брони.', 'Н2-13': 'Броня 2. Шипы 1.', 'НР-03': 'Страж. Броня 2.'},
}

CARDS = {}
for _id, _a in _ARMOR.items():
    CARDS[_id] = dict(G.BYID[_id], armor=_a, text=TEXT['uk'][_id], classic=True)
CARDS['Н2-11'] = dict(G.BYID['Н2-11'], text=TEXT['uk']['Н2-11'], classic=True,
                      spell=lambda g, p: (lambda t: (g.heal(t, 3), g.add_armor(t, 2)) if t else None)(C.best_friend(g, p)))
IDS = sorted(CARDS)


try:
    from i18n import runtime as _R
    _R.CLASSIC_TEXT.update(TEXT)
except ImportError:
    pass


# Тест «більше здоров'я»: якщо в матчі є хтось із цього списку — усі істоти ОБОХ гравців мають +HP_BONUS здоров'я.
# Щоб вимкнути — зробити список порожнім.
TEST_HP_UIDS = set()          # тест 11–12.12 завершено: +1 здоров'я тепер вписано в самі карти (cards.HP_PLUS)
HP_BONUS = 1


def hp_bonus(uids):
    return HP_BONUS if any(u in TEST_HP_UIDS for u in uids) else 0


def is_classic(uid):
    return uid in CLASSIC_UIDS


def card(cid, classic):
    """Словник карти для колоди гравця: класичний варіант або звичайний."""
    return CARDS[cid] if classic and cid in CARDS else G.BYID[cid]


def text(lang, cid):
    return TEXT.get(lang, TEXT['uk']).get(cid) or TEXT['uk'].get(cid)
