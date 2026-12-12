# -*- coding: utf-8 -*-
"""Велика симуляція балансу.
A) Боги: кожна пара з 5 богів, випадкові 2 знамена свого бога, ШІ проти ШІ. Перемоги бога, знамена, перший хід.
B) Карти-нагороди (усі RARES): та сама партія (той самий seed) з 2 копіями карти замість 2 випадкових — і без них.
Запуск: python tests/balance_all.py [N_пару_богів] [N_на_карту] > balance.txt"""
import os, sys, random, time, multiprocessing as mp
from collections import Counter, defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import sim, rares
from engine import Player, Game, GameOver
from cards import PACKS, pack_list

GODS5 = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар']
OWN = {g: [k for k, v in PACKS.items() if v[0] == g] for g in GODS5}
BYID = {c['id']: c for c in rares.RARES}
SIZE = 30


def deck(rng, god):
    a, b = rng.sample(OWN[god], 2)
    d = pack_list(a) + pack_list(b)
    rng.shuffle(d)
    return d[:SIZE], (a, b)


def play(rng, p1, p2):
    if rng.random() < 0.5:
        p1, p2 = p2, p1
    g = Game(p1, p2, rng=rng)
    sim.mulligan(g, p1, 3); sim.mulligan(g, p2, 4 + sim.EXTRA2); p2.iskra = True; g.skip_first_draw = sim.SKIP1
    try:
        while g.turn < 80:
            sim.ai_turn(g, g.p[g.turn % 2])
        g.winner = 'timeout'
    except GameOver:
        pass
    except Exception as e:
        g.winner = 'error:' + type(e).__name__ + ':' + str(e)[:80]
    return g, p1


def gods_job(args):
    ga, gb, seed = args
    rng = random.Random(seed)
    d1, k1 = deck(rng, ga); d2, k2 = deck(rng, gb)
    A, B = Player('A', ga, d1, 0), Player('B', gb, d2, 1)
    g, first = play(rng, A, B)
    w = g.winner
    wn = getattr(w, 'name', w)
    return ga, gb, k1, k2, wn, first.name, g.turn


def card_job(args):
    cid, seed, use = args
    card = BYID[cid]
    rng = random.Random(seed)
    god = card['god'] if card['god'] != 'Нейтральні' else GODS5[seed % 5]
    opp = [x for x in GODS5 if x != god][seed % 4]
    d1, _ = deck(rng, god); d2, _ = deck(rng, opp)
    idx = rng.sample(range(SIZE), 2)
    if use:
        for i in idx:
            d1[i] = card
    g, _ = play(rng, Player('A', god, d1, 0), Player('B', opp, d2, 1))
    wn = getattr(g.winner, 'name', g.winner)
    return cid, use, 1 if wn == 'A' else 0, wn if isinstance(wn, str) and wn.startswith('error') else None


def main():
    ng = int(sys.argv[1]) if len(sys.argv) > 1 else 400
    nc = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    t0 = time.time()
    pool = mp.Pool()
    # ---------- A: боги ----------
    jobs = [(a, b, 100000 + i * 7919 + j * 104729 + s) for i, a in enumerate(GODS5) for j, b in enumerate(GODS5) if i < j for s in range(ng)]
    W = Counter(); N = Counter(); M = defaultdict(lambda: [0, 0]); PW = Counter(); PN = Counter()
    first_w = 0; dec = 0; turns = []; to = 0; errs = Counter()
    for ga, gb, k1, k2, wn, fn, t in pool.imap_unordered(gods_job, jobs, chunksize=25):
        if wn == 'timeout' or wn == 'draw':
            to += 1; continue
        if isinstance(wn, str) and wn.startswith('error'):
            errs[wn] += 1; continue
        dec += 1; turns.append(t); first_w += (wn == fn)
        wg = ga if wn == 'A' else gb
        for gg, ks, me in ((ga, k1, 'A'), (gb, k2, 'B')):
            N[gg] += 1; W[gg] += (wn == me)
            for k in ks:
                PN[k] += 1; PW[k] += (wn == me)
        M[(ga, gb)][0] += (wn == 'A'); M[(ga, gb)][1] += 1
    print(f'=== A. БОГИ: {len(jobs)} партій ({ng} на пару), {time.time()-t0:.0f} с ===')
    print(f'Вирішено {dec}, нічиїх/таймаутів {to}, помилок {sum(errs.values())}')
    print(f'Перший хід виграє: {first_w/dec*100:.1f}%   середня довжина: {sum(turns)/len(turns):.1f} ходів')
    print('\nПеремоги бога (усі суперники):')
    for gg in sorted(GODS5, key=lambda x: -W[x] / N[x]):
        print(f'  {gg:10s} {W[gg]/N[gg]*100:5.1f}%  ({N[gg]} партій)')
    print('\nМатриця (рядок проти стовпця, % перемог рядка):')
    print('            ' + ''.join(f'{x[:8]:>10s}' for x in GODS5))
    for a in GODS5:
        row = ''
        for b in GODS5:
            if a == b:
                row += f'{"—":>10s}'
            elif (a, b) in M:
                w, n = M[(a, b)]; row += f'{w/n*100:9.1f}%'
            else:
                w, n = M[(b, a)]; row += f'{(n-w)/n*100:9.1f}%'
        print(f'  {a:10s}' + row)
    print('\nЗнамена (% перемог колод із цим знаменом):')
    for k in sorted(PN, key=lambda k: -PW[k] / PN[k]):
        print(f'  {k:4s} {PACKS[k][0]:9s} {PACKS[k][1]:28s} {PW[k]/PN[k]*100:5.1f}%  ({PN[k]})')
    for e, c in errs.most_common(10):
        print('  ПОМИЛКА', c, e)
    sys.stdout.flush()
    # ---------- B: карти-нагороди ----------
    t1 = time.time()
    cards = list(rares.RARES)
    jobs = [(c['id'], s, u) for c in cards for s in range(nc) for u in (0, 1)]
    res = defaultdict(lambda: [0, 0]); cerr = Counter()
    for cid, use, w, err in pool.imap_unordered(card_job, jobs, chunksize=40):
        res[cid][use] += w
        if err:
            cerr[(cid, err)] += 1
    pool.close()
    se = (0.5 / nc ** 0.5) * 100 * 1.41
    print(f'\n=== B. КАРТИ-НАГОРОДИ: {len(cards)} карт × {nc} пар партій ({len(jobs)} партій), {time.time()-t1:.0f} с ===')
    print(f'Δ = зміна % перемог від 2 копій карти замість 2 випадкових карт знамен. Шум ±{se*2:.1f} в.п. (2σ).')
    rows = sorted((((res[c['id']][1] - res[c['id']][0]) / nc * 100), c['id'], c) for c in cards)
    for d, _, c in rows[::-1]:
        print(f'{d:+6.1f}  {c["id"]:6s} {c["god"][:8]:8s} {c["rarity"]} {c["cost"]}м  {c["name"]}')
    for (cid, e), n in cerr.most_common(20):
        print('  ПОМИЛКА', cid, n, e)
    print(f'\nУсього {time.time()-t0:.0f} с')


if __name__ == '__main__':
    main()
