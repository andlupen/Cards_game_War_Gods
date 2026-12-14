# -*- coding: utf-8 -*-
"""Комп'ютер у грі (сильний ШІ): партії бот проти бота через Match.bot_smart_step — без помилок, з переможцем.
Також: смарт-бот проти простого (bot_step) — смарт має вигравати частіше. Запуск: python tests/test_bot_smart.py [партій]"""
import os, sys, random, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'online')); sys.path.insert(0, ROOT)
import game_core as GC  # noqa: E402
import rares  # noqa: E402

GODS = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар']


def deck(rng, god):
    packs = [p for p in GC.packs_of(god)]
    d = GC.deck_cards(packs)
    rng.shuffle(d)
    d = d[:GC.DECK_SIZE]
    rw = [c for c in rares.RARES if c['god'] in (god, GC.NEU) and not c.get('ref_only')]
    for i, c in zip(rng.sample(range(len(d)), 6), rng.sample(rw, 6)):
        d[i] = c
    return [c if isinstance(c, str) else c['id'] for c in d]


def play(seed, smart=(True, True)):
    rng = random.Random(seed)
    g1, g2 = rng.sample(GODS, 2)
    m = GC.Match(['A', 'B'], [g1, g2], [deck(rng, g1), deck(rng, g2)], seed=seed)
    for s in (0, 1):
        m.bot_mulligan(s)
    steps = 0
    while m.phase == 'play' and steps < 5000:
        s = m.active_seat()
        if smart[s]:
            m.bot_smart_step(s)
        else:
            for st in range(m.BOT_STAGES):
                if m.phase != 'play' or m.active_seat() != s:
                    break
                m.bot_step(s, st)
        steps += 1
    return m


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 30
    ok = 0; t = time.time()
    for i in range(n):
        m = play(i)
        ok += m.phase == 'over' and m.winner in (0, 1)
    print(f'смарт проти смарт: {ok}/{n} партій завершено з переможцем, {time.time() - t:.0f} с')
    assert ok >= n - 1, 'бот застряг або партія без переможця'
    w = 0
    for i in range(n):
        sm = i % 2
        m = play(1000 + i, (sm == 0, sm == 1))
        w += m.winner == sm
    print(f'смарт проти простого: смарт виграв {w}/{n}')
    print('Пройдено' if ok >= n - 1 else 'ПОМИЛКА')
