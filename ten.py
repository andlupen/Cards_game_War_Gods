import sim
from cards import PACKS
# 10 партій: усі 4 боги, кожна мініколода хоча б раз
matchups = [
 ((('А1','А3'),'Аурелія'), (('М1','М3'),'Мортесса')),
 ((('Ф1','Ф3'),'Ферон'), (('С1','С3'),'Селестор')),
 ((('А2','М2'),'Аурелія'), (('Ф2','С2'),'Ферон')),
 ((('М2','Ф1'),'Мортесса'), (('С2','А1'),'Селестор')),
 ((('С1','А2'),'Селестор'), (('М3','Ф2'),'Мортесса')),
 ((('Ф3','А3'),'Ферон'), (('М1','С3'),'Мортесса')),
 ((('А1','Ф2'),'Аурелія'), (('С1','С2'),'Селестор')),
 ((('М1','М2'),'Мортесса'), (('Ф1','Ф2'),'Ферон')),
 ((('С3','Ф3'),'Селестор'), (('А2','А3'),'Аурелія')),
 ((('М3','С2'),'Мортесса'), (('Ф1','А1'),'Ферон')),
]
out=[]; summ=[]
for i,(a,b) in enumerate(matchups,1):
    g,k,err=sim.run_game(777+i, log=True, forced=(a,b))
    assert not err, err
    w = g.winner.name if hasattr(g.winner,'name') else g.winner
    loser = [p for p in g.p if p is not g.winner][0]
    out.append(f"\n================ ПАРТІЯ {i} ================")
    out += g.lines
    out.append(f"РЕЗУЛЬТАТ: перемога — {w} ({g.winner.god}), ходів: {g.turn}, здоров'я переможця {g.winner.hp}")
    ev = g.events
    summ.append((i, f"{g.p[0].name}({g.p[0].god}: {'+'.join(PACKS[x][1] for x in k[0])})",
                 f"{g.p[1].name}({g.p[1].god}: {'+'.join(PACKS[x][1] for x in k[1])})",
                 w, g.winner.god, g.turn, g.winner.hp, ev['traps'], ev['shield_pops'], ev['fatigue'], ev['board_full_blocks']))
open('logs_10_partiy.txt','w').write('\n'.join(out))
for s in summ: print(s)
