# Win rate кожної з 60 можливих колод проти випадкових суперників
import os; os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), '_tmp'), exist_ok=True)
import sys, random, itertools, time
from collections import Counter
import sim
from cards import PACKS
NEU='Нейтральні'
gods=sorted({v[0] for v in PACKS.values()}-{NEU})
neu=[k for k,v in PACKS.items() if v[0]==NEU]
decks=[]
for g in gods:
    own=[k for k,v in PACKS.items() if v[0]==g]
    decks += [(g,tuple(p)) for p in itertools.combinations(own,2)]
    decks += [(g,(o,n)) for o in own for n in neu]
N=int(sys.argv[1]) if len(sys.argv)>1 else 150
rng=random.Random(7); w=Counter(); n=Counter(); t0=time.time()
for i,d in enumerate(decks):
    for j in range(N):
        while True:
            o=rng.choice(decks)
            if not set(o[1])&set(d[1]): break
        g,_,err=sim.run_game(100000+i*1000+j, forced=((d[1],d[0]),(o[1],o[0])))
        if err or g.winner in ('timeout','draw'): continue
        n[i]+=1
        if g.winner.name=='Андрій': w[i]+=1
res=sorted(((w[i]/n[i],i) for i in range(len(decks))),reverse=True)
import json
json.dump([(decks[i][0],decks[i][1],r,n[i]) for r,i in res],open('_tmp/deck_stats.json','w'),ensure_ascii=False)
print(len(decks),'decks',round(time.time()-t0),'s')
for r,i in res: print(f'{r*100:5.1f}%  {decks[i][0]:9s} {"+".join(PACKS[k][1] for k in decks[i][1])}')
