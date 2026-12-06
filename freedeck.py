# -*- coding: utf-8 -*-
"""Режим «Кузня колод» (колишня «вільна колода»): перевірка балансу. Збирач найсильніших колод (hill-climb) + перехресні матчі."""
import sys, random, itertools, json, time
from collections import Counter
import sim
from engine import Game, Player, GameOver
from cards import CARDS, PACKS

NEU = 'Нейтральні'
GODS = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор']
DECK, MAXNEU, MAXCOPY = 30, 10, 2
BAN = {}          # id -> макс. копій у цьому режимі (обмеження за підсумками тестів)
byid = {c['id']: c for c in CARDS}


def pool(god):
    """Скільки копій кожної карти дозволено (надруковано, але не більше MAXCOPY/BAN)."""
    out = {}
    for c in CARDS:
        g = PACKS[c['pack']][0]
        if g in (god, NEU):
            out[c['id']] = min(c['n'], MAXCOPY, BAN.get(c['id'], 99))
    return {k: v for k, v in out.items() if v > 0}


def is_neu(cid): return PACKS[byid[cid]['pack']][0] == NEU


def valid(deck, god):
    p = pool(god); cnt = Counter(deck)
    return (len(deck) == DECK and all(cnt[k] <= p.get(k, 0) for k in cnt)
            and sum(v for k, v in cnt.items() if is_neu(k)) <= MAXNEU)


def random_deck(god, rng):
    p = pool(god)
    own = [k for k, v in p.items() if not is_neu(k) for _ in range(v)]
    neu = [k for k, v in p.items() if is_neu(k) for _ in range(v)]
    rng.shuffle(own); rng.shuffle(neu)
    nn = rng.randint(0, MAXNEU)
    d = own[:DECK - nn] + neu[:nn]
    while len(d) < DECK: d.append(neu[len(d) - DECK + nn])
    return d


def mutate(deck, god, rng):
    p = pool(god)
    for _ in range(50):
        d = deck[:]
        for _ in range(rng.choice((1, 1, 2))):
            d.pop(rng.randrange(len(d)))
            cnt = Counter(d)
            cand = [k for k, v in p.items() if cnt[k] < v]
            d.append(rng.choice(cand))
        if valid(d, god): return d
    return deck


def play(d1, g1, d2, g2, seed):
    rng = random.Random(seed)
    a = [byid[k] for k in d1]; b = [byid[k] for k in d2]
    rng.shuffle(a); rng.shuffle(b)
    p1 = Player('Андрій', g1, a, 0); p2 = Player('Дружина', g2, b, 1)
    if rng.random() < .5: p1, p2 = p2, p1
    g = Game(p1, p2, rng=rng)
    sim.mulligan(g, p1, 3); sim.mulligan(g, p2, 4 + sim.EXTRA2); p2.iskra = True
    try:
        while g.turn < 80: sim.ai_turn(g, g.p[g.turn % 2])
        return None
    except GameOver:
        pass
    if g.winner in ('draw', None) or isinstance(g.winner, str): return None
    return g.winner.name == 'Андрій'


def std_decks():
    out = []
    for g in GODS:
        own = [k for k, v in PACKS.items() if v[0] == g]
        neu = [k for k, v in PACKS.items() if v[0] == NEU]
        for pk in list(itertools.combinations(own, 2)) + [(o, n) for o in own for n in neu]:
            d = [c['id'] for k in pk for c in CARDS if c['pack'] == k for _ in range(c['n'])]
            out.append((g, d))
    return out


STD = std_decks()


def score(deck, god, seeds):
    opp = [s for s in STD if s[0] != god]
    w = n = 0
    for s in seeds:
        og, od = opp[s % len(opp)]
        r = play(deck, god, od, og, s)
        if r is None: continue
        n += 1; w += r
    return w / max(n, 1)


def optimize(god, iters=60, games=300, seed=1):
    rng = random.Random(seed)
    best = random_deck(god, rng)
    seeds = [rng.randrange(10 ** 9) for _ in range(games)]
    bs = score(best, god, seeds)
    for it in range(iters):
        if it % 15 == 14:   # нові сіди, щоб не підганяти під шум
            seeds = [rng.randrange(10 ** 9) for _ in range(games)]; bs = score(best, god, seeds)
        cand = mutate(best, god, rng)
        cs = score(cand, god, seeds)
        if cs >= bs: best, bs = cand, cs
    return best


if __name__ == '__main__':
    t0 = time.time()
    iters = int(sys.argv[1]) if len(sys.argv) > 1 else 60
    decks = {g: optimize(g, iters, seed=11 + i) for i, g in enumerate(GODS)}
    print('optimized in', round(time.time() - t0), 's')
    res = {}
    for g, d in decks.items():
        fresh = list(range(7_000_000 + GODS.index(g) * 10000, 7_000_000 + GODS.index(g) * 10000 + 2000))
        res[g] = score(d, g, fresh)
        neu = sum(is_neu(k) for k in d)
        print(f'{g:9s} vs стандартні колоди: {res[g] * 100:5.1f}%  (нейтральних {neu})')
    print('--- Кузня проти Кузні ---')
    tot = Counter(); cnt = Counter()
    for a, b in itertools.combinations(GODS, 2):
        w = n = 0
        for s in range(1500):
            r = play(decks[a], a, decks[b], b, 9_000_000 + s + GODS.index(a) * 100000 + GODS.index(b) * 10000)
            if r is None: continue
            n += 1; w += r
        print(f'{a} – {b}: {w / n * 100:5.1f}%')
        tot[a] += w; tot[b] += n - w; cnt[a] += n; cnt[b] += n
    for g in GODS: print(f'{g:9s} загалом серед колод Кузні: {tot[g] / cnt[g] * 100:5.1f}%')
    allc = Counter(k for d in decks.values() for k in d)
    print('--- найчастіші карти ---')
    for k, v in allc.most_common(25): print(k, byid[k]['name'], v)
    json.dump({g: d for g, d in decks.items()}, open('free_decks.json', 'w'), ensure_ascii=False)
