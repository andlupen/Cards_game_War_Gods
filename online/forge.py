# -*- coding: utf-8 -*-
"""«Кузня колод»: збирання колоди з 30 карт з усіх знамен свого бога + нейтральних (+ нагороди зі Скарбниці).

Правила: рівно 30 карт, не більше 2 однакових (і не більше, ніж надруковано), нейтральних — до 10.
Нагороди — з власної Скарбниці, у межах тих самих ліміт, що й у режимі «Знамена».
"""
import random
from collections import Counter

import game_core as G

SIZE, MAX_NEU, MAX_COPY = 30, 10, 2
NEU = G.NEU
MODES = ('znamena', 'forge')


def pool(god):
    """{id: макс. копій} для карт знамен: своїх і нейтральних."""
    out = {}
    for c in G.C.CARDS:
        g = G.C.PACKS[c['pack']][0]
        if g in (god, NEU):
            out[c['id']] = min(c['n'], MAX_COPY)
    return out


def neutral_ids():
    return [c['id'] for c in G.C.CARDS if G.C.PACKS[c['pack']][0] == NEU]


NEU_SET = set(neutral_ids())
POOLS = {g: pool(g) for g in G.C.GODS}


def config():
    """Для клієнта: ліміти та пули карт за богами."""
    return {'size': SIZE, 'max_neu': MAX_NEU, 'max_copy': MAX_COPY,
            'pool': {g: {'own': {k: v for k, v in p.items() if k not in NEU_SET},
                         'neu': {k: v for k, v in p.items() if k in NEU_SET}} for g, p in POOLS.items()}}


def validate(god, cards, have, limits):
    """Суворо перевірити колоду. have — id нагород гравця; limits — G.DECK (leg/other). Кидає ValueError."""
    if god not in POOLS:
        raise ValueError('Невідомий бог')
    if not isinstance(cards, list) or not all(isinstance(x, str) for x in cards):
        raise ValueError('Колода: невірний список карт')
    if len(cards) != SIZE:
        raise ValueError(f'У колоді має бути рівно {SIZE} карт')
    p = POOLS[god]
    cnt = Counter(cards)
    rew = [k for k in cnt if k not in p]
    for k in cnt:
        if k in p:
            if cnt[k] > p[k]:
                raise ValueError(f'Забагато копій карти «{G.BYID[k]["name"]}»')
        else:
            r = G.BYID.get(k)
            if not r or 'rarity' not in r or r['god'] not in (god, NEU):
                raise ValueError('У колоді є карта, якої не можна брати цьому богу')
            if k not in have:
                raise ValueError('Цих нагород немає у вашій колекції')
            if cnt[k] > 1:
                raise ValueError('Нагороду можна взяти лише один раз')
    leg = sum(G.BYID[k]['rarity'] == 'Л' for k in rew)
    if leg > limits['leg'] or len(rew) - leg > limits['other']:
        raise ValueError(f"У колоді: до {limits['other']} нагород і {limits['leg']} легендарн{'і' if limits['leg'] > 1 else 'а'} (★★)")
    neu = sum(v for k, v in cnt.items() if k in NEU_SET or (k not in p and G.BYID[k]['god'] == NEU))
    if neu > MAX_NEU:
        raise ValueError(f'Нейтральних карт — не більше {MAX_NEU}')


# бажана «крива мани» для 30 карт: скільки карт яких вартостей
CURVE = {0: 1, 1: 4, 2: 6, 3: 6, 4: 5, 5: 3, 6: 2, 7: 1}


def autofill(god, cards=(), rng=random):
    """Дібрати колоду до 30: беремо вже обране, решту — за кривою мани, більше істот і своїх карт, нейтральних небагато."""
    p = POOLS[god]
    deck = [k for k in cards if k in G.BYID][:SIZE]
    cnt = Counter(deck)
    isneu = lambda k: k in NEU_SET or (k not in p and G.BYID[k]['god'] == NEU)
    neu = sum(isneu(k) for k in deck)
    cost = lambda k: min(G.BYID[k]['cost'], 7)
    have = Counter(cost(k) for k in deck)
    creatures = sum(G.BYID[k]['type'] == 'creature' for k in deck)
    neu_goal = rng.randint(2, 5)
    while len(deck) < SIZE:
        cands = [k for k, v in p.items() if cnt[k] < v and (not isneu(k) or neu < min(MAX_NEU, neu_goal))]
        if not cands:
            cands = [k for k, v in p.items() if cnt[k] < v and (not isneu(k) or neu < MAX_NEU)]
        def score(k):
            c = G.BYID[k]
            s = (CURVE.get(cost(k), 0) - have[cost(k)]) * 2.0
            s += 3 if c['type'] == 'creature' and creatures < 0.62 * (len(deck) + 1) else 0
            s += 1.5 if cnt[k] == 0 else 0           # різноманітність: спершу по одній
            s -= 1.5 if isneu(k) else 0
            return s + rng.random() * 2.5
        k = max(cands, key=score)
        deck.append(k); cnt[k] += 1; have[cost(k)] += 1
        creatures += G.BYID[k]['type'] == 'creature'
        neu += isneu(k)
    return deck
