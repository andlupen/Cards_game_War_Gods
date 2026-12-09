# -*- coding: utf-8 -*-
"""Випадкові партії через онлайн Match API: випадкові дозволені дії й цілі. Шукає винятки (не ValueError).
python -I -X utf8 fuzz_match.py <viyna_bohiv> [N]"""
import sys, os, random, traceback, collections
ROOT = os.path.abspath(sys.argv[1]); N = int(sys.argv[2]) if len(sys.argv) > 2 else 500
REW = len(sys.argv) > 3 and sys.argv[3] == 'rew'   # колоди з усіма 21 нагородою бога + 9 карт знамен
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'online')); os.chdir(ROOT)
import game_core as GC, cards as C

errs = collections.Counter(); samples = {}; rejected = collections.Counter()
over = 0; turns = []; played = collections.Counter()


def allpairs():
    import itertools
    out = []
    for god in C.GODS:
        pool = GC.packs_of(god) + GC.neutral_packs()
        for comb in itertools.combinations(pool, GC.DECK['packs']):
            if GC.deck_ok(god, list(comb)):
                out.append((god, list(comb)))
    return out


DECKS = allpairs()
for n in range(N):
    rng = random.Random(n)
    while True:
        (g1, p1), (g2, p2) = rng.sample(DECKS, 2)
        if g1 != g2 and not set(p1) & set(p2):
            break
    if REW:
        rw = lambda g: (lambda pool: rng.sample(pool, min(26, len(pool))))([c['id'] for c in GC.REWARDS if c['god'] in (g, GC.NEU)])   # нагороди бога + нейтральні
        d1 = rw(g1); d1 += rng.sample(GC.deck_cards(p1), 30 - len(d1)); d2 = rw(g2); d2 += rng.sample(GC.deck_cards(p2), 30 - len(d2))
    else:
        d1 = rng.sample(GC.deck_cards(p1), GC.DECK_SIZE); d2 = rng.sample(GC.deck_cards(p2), GC.DECK_SIZE)
    m = GC.Match(['A', 'B'], [g1, g2], [d1, d2], seed=n)
    m.mulligan(0, [i for i in range(5) if rng.random() < .3]); m.mulligan(1, [])
    steps = 0
    while m.phase == 'play' and steps < 3000:
        steps += 1
        s = m.active_seat(); v = m.view(s); me = v['me']
        if me.get('foresee'):                       # Передбачення: спершу випадковий вибір
            m.foresee_pick(s, rng.choice(me['foresee'])['i'])
            continue
        acts = []
        for c in me['hand']:
            if c['playable']:
                acts.append(('play', c))
        for m_ in me['board']:
            if m_['can_attack'] and m_['targets']:
                acts.append(('attack', m_))
        for m_ in me['board']:
            if m_.get('order') and m_['order']['ok']:
                acts.append(('order', m_))
        if m.power_info(m.P(s))['ok']:
            acts.append(('power', None))
        if m.P(s).iskra and rng.random() < .3:
            acts.append(('iskra', None))
        if not acts or rng.random() < .12:
            acts = [('end', None)]
        kind, x = rng.choice(acts)
        try:
            if kind == 'play':
                tg = rng.choice(x['targets']) if x['targets'] and rng.random() < .9 else None
                played[x['id']] += 1
                pos = rng.choice([None, 0, 1, 2, 5, 9, -1]) if rng.random() < .7 else None
                m.play(s, x['i'], tg, echo=x['echo'], pos=pos)
            elif kind == 'order':
                o = x['order']
                tg = rng.choice(o['targets']) if o['targets'] and rng.random() < .95 else None
                m.order(s, x['uid'], tg)
            elif kind == 'attack':
                m.attack(s, x['uid'], rng.choice(x['targets']))
            elif kind == 'power':
                p = m.P(s); tg = None
                pi = m.power_info(p)
                if pi['target'] == 'friend' and p.board:
                    tg = {'kind': 'minion', 'uid': rng.choice(p.board).uid}
                elif pi['target'] == 'any':
                    cand = [{'kind': 'hero', 'seat': 1 - s}] + [{'kind': 'minion', 'uid': mm.uid} for pl in m.players for mm in pl.board]
                    tg = rng.choice(cand)
                m.power(s, tg)
            elif kind == 'iskra':
                m.iskra(s)
            else:
                m.end_turn(s)
        except ValueError as e:
            rejected[f'{kind}: {e}'] += 1
            if kind != 'end':
                m.end_turn(s) if m.phase == 'play' else None
        except Exception as e:
            key = f"{kind} {x.get('id', '') if isinstance(x, dict) else ''}: {type(e).__name__}: {e}"
            errs[key] += 1
            samples.setdefault(key, traceback.format_exc()[-900:])
            break
    if m.phase == 'over':
        over += 1; turns.append(m.g.turn)

print(f'Партій: {N}, завершено: {over}, середня к-сть півходів: {sum(turns)/max(1,len(turns)):.1f}')
POOL = GC.REWARDS if REW else C.CARDS
print(f'Різних карт зіграно: {len(set(played) & {c["id"] for c in POOL})} з {len(POOL)}')
never = [c['id'] + ' ' + c['name'] for c in POOL if c['id'] not in played and c['type'] != 'token']
print('Жодного разу не зіграні:', never[:20])
print('Відхилені дії (ValueError):', rejected.most_common(8))
print('ПОМИЛКИ:', sum(errs.values()))
for k, v in errs.most_common(15):
    print(f'  {v}× {k}')
for k in list(samples)[:6]:
    print('---', k, '\n', samples[k])
