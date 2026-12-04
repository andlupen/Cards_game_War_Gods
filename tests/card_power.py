# -*- coding: utf-8 -*-
"""Сила окремої карти: та сама партія (той самий seed) з 2 копіями карти замість 2 випадкових — і без них.
Запуск: python tests/card_power.py N [фільтр-назви]. Друк: Δ перемог у в.п. на карту (+ = сильніша за середню карту колоди)."""
import os, sys, random, multiprocessing as mp
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sim, rares
from engine import Player, Game, GameOver
from cards import PACKS, pack_list

BYID = {c['id']: c for c in rares.RARES}
OLD = os.environ.get('OLD') == '1'
W3 = {id(c) for c in rares.R if c.get('wave') == 3}
NEW = ([c for c in rares.RARES if id(c) in W3] if os.environ.get('WAVE') == '3' else [c for c in rares.RARES if id(c) not in W3 and c['god'] != 'Нейтральні' and (int(c['id'].split('-')[1]) > {'З': 12, 'Р': 6, 'Л': 3}[c['rarity']]) != OLD])


def one(args):
    cid, seed, use = args
    card = BYID[cid]
    rng = random.Random(seed)
    god = card['god'] if card['god'] != 'Нейтральні' else ('Аурелія', 'Мортесса', 'Ферон', 'Селестор')[seed % 4]
    own = [k for k, v in PACKS.items() if v[0] == god]
    opp_god = rng.choice([g for g in ('Аурелія', 'Мортесса', 'Ферон', 'Селестор') if g != god])
    oo = [k for k, v in PACKS.items() if v[0] == opp_god]
    d1 = pack_list(rng.choice(own)) + pack_list(rng.choice([k for k in own]))
    d1 = pack_list(own[seed % 3]) + pack_list(own[(seed + 1) % 3])
    d2 = pack_list(oo[seed % 3]) + pack_list(oo[(seed + 2) % 3])
    rng.shuffle(d1); rng.shuffle(d2); del d1[30:]; del d2[30:]
    if use:
        for i in rng.sample(range(30), 2):
            d1[i] = card
    else:
        rng.sample(range(30), 2)
    p1, p2 = Player('A', god, d1, 0), Player('B', opp_god, d2, 1)
    if seed % 2:
        p1, p2 = p2, p1
    g = Game(p1, p2, rng=rng)
    sim.mulligan(g, p1, 3); sim.mulligan(g, p2, 4 + sim.EXTRA2); p2.iskra = True; g.skip_first_draw = sim.SKIP1
    try:
        while g.turn < 80:
            sim.ai_turn(g, g.p[g.turn % 2])
    except GameOver:
        pass
    return card['id'], use, 1 if getattr(g.winner, 'name', None) == 'A' else 0, dict(g.events)


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    flt = sys.argv[2] if len(sys.argv) > 2 else ''
    cards = [c for c in NEW if flt in c['name']]
    jobs = [(c['id'], s, u) for c in cards for s in range(n) for u in (0, 1)]
    res = {}
    ev = {}
    with mp.Pool() as pool:
        for cid, use, w, e in pool.imap_unordered(one, jobs, chunksize=20):
            res.setdefault(cid, [0, 0])[use] += w
            if use:
                for k in ('transforms',):
                    ev[cid] = ev.get(cid, 0) + e.get(k, 0)
    by = {c['id']: c for c in cards}
    rows = sorted(((res[k][1] - res[k][0]) / n * 100, k) for k in res)
    for d, k in rows:
        c = by[k]
        print(f"{d:+6.1f}  {k}  {c['rarity']} {c['cost']}  {c['name']}  (перемог з/без: {res[k][1]}/{res[k][0]} з {n})")
