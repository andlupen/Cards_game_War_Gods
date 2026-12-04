import random, sim
from collections import Counter
from engine import Player
from cards import PACKS, pack_list
from rares import RARES
orig_build = sim.build
MODE = {'nR': 3, 'nL': 1}
def run(N, nR, nL, seed0=50000, nZ=0):
    wins = Counter(); n = Counter(); card_w = Counter(); card_n = Counter()
    for s in range(N):
        rng = random.Random(seed0 + s)
        taken = set()
        p1, k1 = orig_build(rng, taken, 'A', 0)
        p2, k2 = orig_build(rng, taken, 'B', 1)
        # A отримує карти скарбниці свого бога
        pool_r = [c for c in RARES if c['god'] == p1.god and c['rarity'] == 'Р']
        pool_l = [c for c in RARES if c['god'] == p1.god and c['rarity'] == 'Л']
        pool_z = [c for c in RARES if c['god'] == p1.god and c['rarity'] == 'З']
        add = rng.sample(pool_z, nZ) + rng.sample(pool_r, nR) + rng.sample(pool_l, nL)
        p1.deck.sort(key=lambda c: c['cost'])
        for _ in add: p1.deck.pop(0)
        p1.deck += add; rng.shuffle(p1.deck)
        first = rng.random() < .5
        a, b = (p1, p2) if first else (p2, p1)
        from engine import Game, GameOver
        g = Game(a, b, rng=rng)
        sim.mulligan(g, a, 3); sim.mulligan(g, b, 5); b.iskra = True
        try:
            while g.turn < 80: sim.ai_turn(g, g.p[g.turn % 2])
        except GameOver: pass
        if g.winner in (None, 'draw', 'timeout') or isinstance(g.winner, str): continue
        n[p1.god] += 1; wins[p1.god] += g.winner is p1
        for c in add:
            card_n[c['id']] += 1; card_w[c['id']] += g.winner is p1
    tot = sum(wins.values()) / sum(n.values())
    print(f"Z={nZ} R={nR} L={nL}: перемоги гравця зі скарбницею {tot*100:.1f}%  ",
          {k: round(wins[k] / n[k] * 100, 1) for k in n})
    return card_w, card_n
import sys
cw, cn = run(int(sys.argv[1]), int(sys.argv[3]), int(sys.argv[4]), nZ=int(sys.argv[2]))
from rares import RARES as RR
for c in RR:
    if cn[c['id']] and c['rarity']=='З': print(f"  {c['id']} {c['name']:24s} {cw[c['id']]/cn[c['id']]*100:5.1f}% ({cn[c['id']]})")
