import sim
from collections import Counter
from cards import PACKS
def run(N, label):
    gw=Counter(); gn=Counter(); pw=Counter(); pn=Counter(); fw=0; d=0; L=[]
    for s in range(N):
        g,(k1,k2),err=sim.run_game(20000+s)
        assert not err, err
        if g.winner in ('draw','timeout'): continue
        d+=1; fw+= g.winner is g.p[0]; L.append(g.turn)
        for pl,ks in ((g.p[0],k1),(g.p[1],k2)):
            gn[pl.god]+=1; gw[pl.god]+= pl is g.winner
            for k in ks: pn[k]+=1; pw[k]+= pl is g.winner
    print(f"{label:28s} перший {fw/d*100:4.1f}% дов {sum(L)/len(L):4.1f} | " +
          ' '.join(f"{k}:{gw[k]/gn[k]*100:4.1f}" for k in sorted(gn)) + ' | ' +
          ' '.join(f"{k}:{pw[k]/pn[k]*100:2.0f}" for k in PACKS))
for y in ['base','w02','heal2']:
    sim.YASNA=y; sim.EXTRA2=1
    run(6000, f"Аурелія:{y}")
