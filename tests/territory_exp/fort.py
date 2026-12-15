"""Як додаткове здоров'я захисника міняє шанс нападника (сильний бот проти сильного).
python tests/territory_exp/fort.py 400"""
import sys,os,time
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0]=[R+'/online',R,R+'/tests']
import random, game_core as GC, test_bot_smart as T
import engine as E
_h=E.Game.heal
def heal(self,t,n):
    if isinstance(t,E.Player):
        o=E.HERO_HP; E.HERO_HP=o+getattr(t,'xb',0)
        try: return _h(self,t,n)
        finally: E.HERO_HP=o
    return _h(self,t,n)
E.Game.heal=heal
def play(seed,b,smart=(True,True)):
    rng=random.Random(seed); g1,g2=rng.sample(T.GODS,2)
    m=GC.Match(['A','B'],[g1,g2],[T.deck(rng,g1),T.deck(rng,g2)],seed=seed)
    p=m.players[1]; p.hp+=b; p.xb=b
    if hasattr(p,'max_hp'): p.max_hp+=b
    for s in (0,1): m.bot_mulligan(s)
    n=0
    while m.phase=='play' and n<5000:
        s=m.active_seat()
        if smart[s]: m.bot_smart_step(s)
        else:
            for st in range(m.BOT_STAGES):
                if m.phase!='play' or m.active_seat()!=s: break
                m.bot_step(s,st)
        n+=1
    return m.winner
N=int(sys.argv[1])
for b in (0,5,10):
    t=time.time(); w=sum(play(i,b)==0 for i in range(N)); print(f'defender +{b} hp: attacker wins {w}/{N} = {w/N:.1%}  {time.time()-t:.0f}s',flush=True)
