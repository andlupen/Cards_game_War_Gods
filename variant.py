import sys, sim
from collections import Counter
from cards import TOKENS, friends, dmg_any, best_kill, biggest_enemy, GODS
from engine import BOARD_MAX
orig = sim.use_power
def make(yasna, zoryan, morana='base', vovkun='base'):
    def up(g, p):
        if p.power_used: return
        cost = sim.power_cost(p)
        if p.god == 'Аурелія' and yasna != 'base':
            if yasna == 'notaunt':
                if p.mana < 2 or len(p.board) >= BOARD_MAX: return
                p.mana -= 2; p.power_used = True
                g.summon(p, dict(TOKENS['Вартовий'], kws=()), token=True)
            elif yasna == 'heal2':
                if p.mana < 2 or p.hp > 22: return
                p.mana -= 2; p.power_used = True; g.heal(p, 2)
            elif yasna == 'cost3':
                if p.mana < 3 or len(p.board) >= BOARD_MAX: return
                p.mana -= 3; p.power_used = True
                g.summon(p, TOKENS['Вартовий'], token=True)
            elif yasna == 'shield01':   # 0/1 Охоронець
                if p.mana < 2 or len(p.board) >= BOARD_MAX: return
                p.mana -= 2; p.power_used = True
                g.summon(p, dict(TOKENS['Вартовий'], atk=0, hp=2), token=True)
            g.cleanup(); return
        if p.god == 'Селестор' and zoryan != 'base':
            if zoryan == 'cost1':
                if p.mana < 1: return
                p.mana -= 1; p.power_used = True; dmg_any(g, p, 1, spell=False)
            elif zoryan == 'freeze':
                if p.mana < 2: return
                p.mana -= 2; p.power_used = True
                t = best_kill(g, p, 1)
                if t: g.damage(p, t, 1)
                else:
                    b = biggest_enemy(g, p)
                    if b and b.atk(g) >= 3: g.damage(p, b, 1); g.freeze(b)
                    else: g.damage(p, p.opp, 1)
            elif zoryan == 'spell':  # 1 шкоди + Чари
                if p.mana < 2: return
                p.mana -= 2; p.power_used = True; dmg_any(g, p, 1, spell=True)
            g.cleanup(); return
        orig(g, p)
    return up
def run(N, y, z):
    sim.use_power = make(y, z)
    gw = Counter(); gn = Counter(); L=[]; fw=0; d=0
    for s in range(N):
        g, k, err = sim.run_game(5000+s)
        assert not err, err
        if g.winner in ('draw','timeout'): continue
        d+=1; L.append(g.turn); fw += g.winner is g.p[0]
        for pl in g.p:
            gn[pl.god]+=1; gw[pl.god]+= pl is g.winner
    print(f"Аурелія={y:9s} Селестор={z:7s}", {k: round(gw[k]/gn[k]*100,1) for k in sorted(gn)}, 'перший', round(fw/d*100,1), 'дов', round(sum(L)/len(L),1))
for y in ['base','notaunt','heal2','cost3','shield01']:
    run(3000, y, 'base')
for z in ['cost1','freeze','spell']:
    run(3000, 'notaunt', z)
