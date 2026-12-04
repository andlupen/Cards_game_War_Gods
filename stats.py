# -*- coding: utf-8 -*-
import sys
from collections import defaultdict, Counter
import sim
from engine import Game
from cards import PACKS, CARDS

N = int(sys.argv[1]) if len(sys.argv) > 1 else 2000
AW = len(sys.argv) > 2 and sys.argv[2] == 'aw'

# інструментуємо хід, щоб міряти сплески шкоди
orig = sim.ai_turn
bursts = []


def turn_wrap(g, p):
    before = p.opp.hp
    try:
        orig(g, p)
    finally:
        bursts.append((before - p.opp.hp, g.turn))


sim.ai_turn = turn_wrap

god_w = Counter(); god_n = Counter()
pack_w = Counter(); pack_n = Counter()
first_w = 0; decided = 0
lengths = []
errors = []
timeouts = 0
fatigue = 0
ev_tot = Counter()
card_w = Counter(); card_n = Counter()
draws = 0
for s in range(N):
    g, (k1, k2), err = sim.run_game(1000 + s, awakening=AW)
    if err:
        errors.append((s, err)); continue
    if g.winner == 'timeout':
        timeouts += 1; continue
    for k, v in g.events.items():
        ev_tot[k] += v
    lengths.append(g.turn)
    if g.winner == 'draw':
        draws += 1; continue
    decided += 1
    w = g.winner
    if w is g.p[0]:
        first_w += 1
    for pl, ks in ((g.p[0], k1), (g.p[1], k2)):
        god_n[pl.god] += 1
        if pl is w:
            god_w[pl.god] += 1
        for k in ks:
            pack_n[k] += 1
            if pl is w:
                pack_w[k] += 1
    played = defaultdict(set)
    for seat, cid in g.card_play_log:
        played[seat].add(cid)
    for pl in g.p:
        for cid in played[pl.seat]:
            card_n[cid] += 1
            if pl is w:
                card_w[cid] += 1

print(f"Партій: {N}, помилок: {len(errors)}, таймаутів: {timeouts}, нічиїх: {draws}")
if errors:
    print(errors[0][1])
lengths.sort()
print(f"Тривалість (півходів): середня {sum(lengths)/len(lengths):.1f}, медіана {lengths[len(lengths)//2]}, "
      f"10%: {lengths[len(lengths)//10]}, 90%: {lengths[len(lengths)*9//10]}, макс {lengths[-1]}")
print(f"Перший гравець виграє: {first_w/decided*100:.1f}%")
print("Боги:", {k: f"{god_w[k]/god_n[k]*100:.1f}% ({god_n[k]})" for k in god_n})
print("Знамена:")
for k in PACKS:
    print(f"  {k} {PACKS[k][1]:22s} {pack_w[k]/max(1,pack_n[k])*100:5.1f}%  ({pack_n[k]})")
b = sorted(bursts, reverse=True)
print("Найбільші сплески шкоди за хід:", [x[0] for x in b[:10]],
      " ходів зі шкодою ≥12:", sum(1 for x in bursts if x[0] >= 12))
print("Події (сума):", dict(ev_tot))
print("Виснаження у % партій:", )
byname = {c['id']: c['name'] for c in CARDS}
rows = [(card_w[c]/card_n[c], card_n[c], c) for c in card_n if card_n[c] >= 60]
rows.sort(reverse=True)
print("ТОП-12 карт (вінрейт, коли зіграна):")
for r, n, c in rows[:12]:
    print(f"  {c} {byname[c]:28s} {r*100:5.1f}% ({n})")
print("АНТИТОП-12:")
for r, n, c in rows[-12:]:
    print(f"  {c} {byname[c]:28s} {r*100:5.1f}% ({n})")
