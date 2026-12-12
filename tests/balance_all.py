# -*- coding: utf-8 -*-
"""Велика симуляція балансу за правилами живої гри (game_core: 3 знамена, 48 карт, 30 здоров'я).
ШІ: AI=smart (перебір дій, tests/ai_search.py) — за замовчуванням; AI=simple — простий ШІ з sim.py.
A) Боги: кожна пара з 5 богів. A1 — колоди лише зі знамен; A2 — плюс повна колекція (10 нагород: 8 + 2 легендарні).
B) Карти-нагороди: та сама партія (той самий seed) — карта лежить серед 10 верхніх карт колоди замість карти знамен, або без неї.
Запуск: python tests/balance_all.py N_пару_богів N_на_карту"""
import os, sys, random, time, multiprocessing as mp
from collections import Counter, defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in (ROOT, os.path.join(ROOT, 'online'), os.path.dirname(os.path.abspath(__file__))):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import game_core as GC            # noqa: E402  живі правила: HERO_HP 30, підміни вибору цілей
import sim, rares, ai_search as AS  # noqa: E402
from engine import Player, Game, GameOver  # noqa: E402
from cards import PACKS, pack_list, CARDS, TOKENS  # noqa: E402

AS.share(CARDS, rares.RARES, list(TOKENS.values()))
if os.environ.get('TWEAK'):           # експерименти без правок коду, напр. TWEAK="import engine; engine.DEBT_ATK_MAX=2"
    exec(os.environ['TWEAK'])
SMART = os.environ.get('AI', 'smart') == 'smart'
TURN = AS.smart_turn if SMART else sim.ai_turn
GODS5 = ['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар']
OWN = {g: [k for k, v in PACKS.items() if v[0] == g] for g in GODS5}
NEU = [k for k, v in PACKS.items() if v[0] == 'Нейтральні']
BYID = {c['id']: c for c in rares.RARES}
SIZE = GC.DECK_SIZE


def deck(rng, god, rewards=False):
    ps = list(OWN[god]) if rng.random() < .5 else rng.sample(OWN[god], 2) + [rng.choice(NEU)]
    d = [c for k in ps for c in pack_list(k)]
    rng.shuffle(d)
    d = d[:SIZE]
    if rewards:
        pool = [c for c in rares.RARES if c['god'] in (god, 'Нейтральні')]
        leg = [c for c in pool if c['rarity'] == 'Л']; oth = [c for c in pool if c['rarity'] != 'Л']
        rw = rng.sample(leg, min(GC.DECK['leg'], len(leg))) + rng.sample(oth, min(GC.DECK['other'], len(oth)))
        for i, c in zip(rng.sample(range(SIZE), len(rw)), rw):
            d[i] = c
    return d, ps


def play(rng, p1, p2):
    if rng.random() < 0.5:
        p1, p2 = p2, p1
    g = Game(p1, p2, rng=rng)
    sim.mulligan(g, p1, 3); sim.mulligan(g, p2, 4 + sim.EXTRA2); p2.iskra = True; g.skip_first_draw = sim.SKIP1
    try:
        while g.turn < 80:
            TURN(g, g.p[g.turn % 2])
        g.winner = 'timeout'
    except GameOver:
        pass
    except Exception as e:
        g.winner = 'error:' + type(e).__name__ + ':' + str(e)[:80]
    return g, p1


def gods_job(args):
    ga, gb, seed, rw = args
    rng = random.Random(seed)
    d1, k1 = deck(rng, ga, rw); d2, k2 = deck(rng, gb, rw)
    g, first = play(rng, Player('A', ga, d1, 0), Player('B', gb, d2, 1))
    return ga, gb, k1, k2, getattr(g.winner, 'name', g.winner), first.name, g.turn


def card_job(args):
    cid, seed, use = args
    card = BYID[cid]
    rng = random.Random(seed)
    god = card['god'] if card['god'] != 'Нейтральні' else GODS5[seed % 5]
    opp = [x for x in GODS5 if x != god][seed % 4]
    d1, _ = deck(rng, god); d2, _ = deck(rng, opp)
    i = rng.randrange(SIZE - 10, SIZE)          # колоду тягнуть з кінця (pop) — це 10 верхніх карт
    if use:
        d1[i] = card
    g, _ = play(rng, Player('A', god, d1, 0), Player('B', opp, d2, 1))
    wn = getattr(g.winner, 'name', g.winner)
    return cid, use, 1 if wn == 'A' else 0, wn if isinstance(wn, str) and wn.startswith('error') else None


def gods_report(pool, ng, rw, title):
    t0 = time.time()
    jobs = [(a, b, 100000 + i * 7919 + j * 104729 + s + (5000000 if rw else 0), rw)
            for i, a in enumerate(GODS5) for j, b in enumerate(GODS5) if i < j for s in range(ng)]
    W = Counter(); N = Counter(); M = defaultdict(lambda: [0, 0]); PW = Counter(); PN = Counter()
    first_w = dec = to = 0; turns = []; errs = Counter()
    for ga, gb, k1, k2, wn, fn, t in pool.imap_unordered(gods_job, jobs, chunksize=4):
        if wn in ('timeout', 'draw'):
            to += 1; continue
        if isinstance(wn, str) and wn.startswith('error'):
            errs[wn] += 1; continue
        dec += 1; turns.append(t); first_w += (wn == fn)
        for gg, ks, me in ((ga, k1, 'A'), (gb, k2, 'B')):
            N[gg] += 1; W[gg] += (wn == me)
            for k in ks:
                PN[k] += 1; PW[k] += (wn == me)
        M[(ga, gb)][0] += (wn == 'A'); M[(ga, gb)][1] += 1
    print(f'\n=== {title}: {len(jobs)} партій ({ng} на пару), {time.time()-t0:.0f} с ===')
    print(f'Вирішено {dec}, таймаутів {to}, помилок {sum(errs.values())}. Шум для бога ±{100/(N[GODS5[0]] or 1)**.5:.1f} в.п., для пари ±{100/ng**.5:.1f}')
    print(f'Перший хід виграє: {first_w/dec*100:.1f}%   середня довжина: {sum(turns)/len(turns):.1f} ходів')
    print('Перемоги бога:')
    for gg in sorted(GODS5, key=lambda x: -W[x] / N[x]):
        print(f'  {gg:10s} {W[gg]/N[gg]*100:5.1f}%')
    print('Матриця (рядок проти стовпця):')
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
    print('Знамена:')
    for k in sorted(PN, key=lambda k: -PW[k] / PN[k]):
        print(f'  {k:4s} {PACKS[k][0]:10s} {PACKS[k][1]:24s} {PW[k]/PN[k]*100:5.1f}%  ({PN[k]})')
    for e, c in errs.most_common(10):
        print('  ПОМИЛКА', c, e)
    sys.stdout.flush()


def main():
    ng = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    nc = int(sys.argv[2]) if len(sys.argv) > 2 else 300
    t0 = time.time()
    print(f'ШІ: {"сильний (перебір дій)" if SMART else "простий"}; колода {SIZE}, здоров\'я {GC.E.HERO_HP}, нагород до {GC.DECK["other"]}+{GC.DECK["leg"]}')
    pool = mp.Pool(max(1, (os.cpu_count() or 4) - int(os.environ.get("FREE_CPU", "2"))))   # лишаємо ядра вільними
    parts = os.environ.get('PARTS', 'A1,A2,B').split(',')   # напр. PARTS=A1 — лише боги без нагород
    if 'A1' in parts:
        gods_report(pool, ng, False, 'A1. БОГИ, лише знамена')
    if 'A2' in parts:
        gods_report(pool, ng, True, 'A2. БОГИ, повна колекція (10 нагород)')
    t1 = time.time()
    if 'B' not in parts:
        pool.close(); print(f'\nУсього {time.time()-t0:.0f} с'); return
    cards = list(rares.RARES)
    jobs = [(c['id'], s, u) for c in cards for s in range(nc) for u in (0, 1)]
    res = defaultdict(lambda: [0, 0]); cerr = Counter()
    for cid, use, w, err in pool.imap_unordered(card_job, jobs, chunksize=8):
        res[cid][use] += w
        if err:
            cerr[(cid, err)] += 1
    pool.close()
    print(f'\n=== B. КАРТИ-НАГОРОДИ: {len(cards)} карт × {nc} пар ({len(jobs)} партій), {time.time()-t1:.0f} с ===')
    print(f'Δ = зміна % перемог, коли карта є серед 10 верхніх карт колоди (замість карти знамен). Шум ≈ ±{100/nc**.5:.1f} в.п.')
    rows = sorted((((res[c['id']][1] - res[c['id']][0]) / nc * 100), c['id'], c) for c in cards)
    for d, _, c in rows[::-1]:
        print(f'{d:+6.1f}  {c["id"]:6s} {c["god"][:8]:8s} {c["rarity"]} {c["cost"]}м  {c["name"]}')
    for (cid, e), n in cerr.most_common(20):
        print('  ПОМИЛКА', cid, n, e)
    print(f'\nУсього {time.time()-t0:.0f} с')


if __name__ == '__main__':
    main()
