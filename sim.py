# -*- coding: utf-8 -*-
"""ШІ-гравець і прогін партій."""
import random
import sys
import json
from collections import defaultdict
from engine import Game, Player, Minion, GameOver, BOARD_MAX, TRAP_MAX
from cards import PACKS, GODS, TOKENS, pack_list, friends, enemies, best_kill, killable, dmg_any, CARDS


EXTRA2 = 1
SKIP1 = False
YASNA = 'base'


def power_cost(p):
    c = GODS[p.god]['power_cost'] - getattr(p, 'power_disc', 0)
    return max(0, c - 1) if p.awakened else c


def use_power(g, p):
    if p.power_used:
        return
    cost = power_cost(p)
    if p.mana < cost:
        return
    god = p.god
    if god == 'Аурелія' and YASNA == 'heal2':
        if p.hp > 22:
            return
        p.mana -= cost; p.power_used = True
        g.log(f"  {p.name}: сила «Промінь світанку»")
        g.heal(p, 2)
    elif god == 'Аурелія':
        if len(p.board) >= BOARD_MAX:
            return
        p.mana -= cost; p.power_used = True
        g.log(f"  {p.name}: сила «Вартовий світанку»")
        tok = TOKENS['Вартовий']
        g.summon(p, tok, token=True)
    elif god == 'Мортесса':
        if p.hp <= 10 or len(p.hand) >= 8 or not p.deck:
            return
        p.mana -= cost; p.power_used = True
        g.log(f"  {p.name}: сила «Жнива душ»")
        g.hit_hero(p, 1); g.draw(p)
    elif god == 'Ферон':
        f = [m for m in friends(g, p)]
        if not f:
            return
        p.mana -= cost; p.power_used = True
        t = max(f, key=lambda m: (m.can_attack(), m.value(g)))
        g.log(f"  {p.name}: сила «Дикий поклик» → {t.name}")
        g.grow(t, 1)
    elif god == 'Селестор':
        p.mana -= cost; p.power_used = True
        g.log(f"  {p.name}: сила «Зоряна іскра»")
        dmg_any(g, p, 1, spell=False)
    elif god == 'Каліксар':
        es = [m for m in p.opp.board if not m.dead]
        if not es:
            return
        p.mana -= cost; p.power_used = True
        t = max(es, key=lambda m: (m.debt, m.value(g)))      # добиваємо Борг тієї, що найближча до переходу
        g.log(f"  {p.name}: сила «Пропозиція» → {t.name}")
        g.add_debt(p, t, 1)
    g.cleanup()


def can_play(g, p, c):
    if g.cost(p, c) > p.mana:
        return False
    t = c['type']
    if t == 'creature':
        return len(p.board) < BOARD_MAX
    if t == 'trap':
        return len(p.traps) < TRAP_MAX
    if t == 'relic':
        return p.relic is None or p.relic['dur'] <= 1
    if t == 'spell':
        f = c.get('can')
        return f(g, p) if f else True
    return True


def play_phase(g, p):
    guard = 0
    while guard < 30:
        guard += 1
        # Іскра
        if p.iskra and any(g.cost(p, c) == p.mana + 1 for c in p.hand if c['type'] != 'trap'):
            p.iskra = False
            p.mana += 1
            p.turn_mana += 1
            g.log(f"  {p.name} використовує Іскру")
        opts = [(c, False) for c in p.hand if can_play(g, p, c)]
        opts += [(c, True) for c in p.echo_zone if can_play(g, p, c)]
        if not opts:
            break
        # пріоритет: найдорожча, далі істоти з Наскоком/Ривком
        def score(c):
            s = g.cost(p, c) * 10
            if c['type'] == 'creature' and ('Ривок' in c['kws'] or 'Наскок' in c['kws']):
                s += 3
            if c['type'] == 'spell' and c['cost'] == 0:
                s += 50
            if c.get('emp') and g.spent(p) < c['emp'] and len(opts) > 1:
                s -= 100          # Посилення: спершу витратити ману на інше
            return s
        c, ech = max(opts, key=lambda o: score(o[0]) - (1 if o[1] else 0))
        g.play(p, c, None, from_echo=ech, pos=choose_pos(g, p, c))


def choose_pos(g, p, c):
    """Сусідство: ставимо істоту поруч із найціннішими друзями (інакше — у кінець)."""
    if c['type'] != 'creature' or not c.get('adj') or not p.board:
        return None
    n = len(p.board)
    best, bp = -1, None
    for pos in range(n, -1, -1):          # з кінця: за рівних — правий край
        s = 0
        for j in (pos - 1, pos):
            if 0 <= j < n and not p.board[j].dead:
                x = p.board[j]
                v = x.value(g)
                if c.get('aura_adj_atk') and not x.can_attack() and x.exhausted is False and x.attacked:
                    v *= 0.5
                if c.get('bc') is not None and x.shield:
                    v *= 0.2           # Щит ще раз давати марно
                s += v
        if s > best:
            best, bp = s, pos
    return bp


def use_orders(g, p):
    """Наказ: ШІ віддає накази перед атаками."""
    for m in list(p.board):
        if m.dead or not g.order_ok(m):
            continue
        k = m.card.get('order_kind')
        if k == 'friend' and not any(not x.shield for x in friends(g, p)):
            continue
        if k == 'enemy':
            es = [e for e in enemies(g, p) if not e.frozen]
            if not es or max(e.value(g) for e in es) < 4:
                continue
        if k is None and not (m.can_attack() and enemies(g, p) + [1]):
            continue
        g.use_order(p, m)


def threat(g, p):
    return sum(m.atk(g) for m in enemies(g, p))


def choose_target(g, p, a, targets):
    opp = p.opp
    hero_ok = opp in targets
    aa = a.atk(g)
    if aa <= 0:
        return None
    minions = [t for t in targets if isinstance(t, Minion)]

    def kills(t):
        return (not t.shield) and aa >= t.armor and (t.hp <= aa or a.has('Смертоносність'))

    def survives(t):
        ta = t.atk(g)
        if a.armor and ta < a.armor:
            ta = 0
        th = 0 if t.silenced else t.card.get('thorns', 0)
        if a.shield:
            return th < a.hp
        return ta + th < a.hp

    good = [t for t in minions if kills(t) and (survives(t) or t.value(g) >= a.value(g))]
    # збити Щит дешевою істотою
    pops = [t for t in minions if t.shield and t.value(g) >= 6 and a.value(g) <= 4]
    if pops and not (hero_ok and opp.hp <= aa):
        return max(pops, key=lambda t: t.value(g))
    if hero_ok:
        if opp.hp <= aa:
            return opp
        danger = threat(g, p) >= p.hp * 0.5
        if good and (danger or max(t.value(g) for t in good) >= a.value(g) + 2):
            return max(good, key=lambda t: t.value(g))
        return opp
    # лише істоти (Охоронці або Наскок)
    if good:
        return max(good, key=lambda t: t.value(g))
    taunts = [t for t in minions if t.has('Охоронець')]
    if taunts:
        # треба пробити охоронця: б'ємо того, кого вб'ємо, інакше найслабшого
        k = [t for t in taunts if kills(t) or t.shield]
        return (k or sorted(taunts, key=lambda t: t.hp))[0]
    return None


def attack_phase(g, p):
    use_orders(g, p)
    guard = 0
    while guard < 20:
        guard += 1
        attackers = [m for m in p.board if m.can_attack() and m.atk(g) > 0]
        if not attackers:
            break
        # летал-перевірка
        taunts = [m for m in p.opp.board if m.has('Охоронець')]
        a = max(attackers, key=lambda m: m.atk(g))
        rushing = a.exhausted and not a.has('Ривок')
        targets = g.legal_targets(p, rushing)
        t = choose_target(g, p, a, targets)
        if t is None:
            a.attacked = True
            continue
        g.minion_attack(p, a, t)
    # герой
    r = p.relic
    if r and not r['card'].get('no_attack') and not p.hero_attacked and not p.hero_frozen and r['atk'] > 0:
        targets = g.legal_targets(p, False)
        opp = p.opp
        t = None
        if opp in targets:
            k = [m for m in targets if isinstance(m, Minion) and killable(m, r['atk']) and m.atk(g) <= 2]
            if k and opp.hp > r['atk'] and threat(g, p) >= p.hp * 0.4:
                t = max(k, key=lambda m: m.value(g))
            else:
                t = opp
        else:
            k = [m for m in targets if killable(m, r['atk']) or 'Смертоносність' in r['card']['kws']]
            if k and p.hp > 8:
                t = min(k, key=lambda m: m.atk(g))
        if t is not None and p.hp > (t.atk(g) if isinstance(t, Minion) else 0):
            g.hero_attack(p, t)


def ai_turn(g, p):
    g.start_turn(p)
    play_phase(g, p)
    if p.god == 'Ферон':
        use_power(g, p)
    attack_phase(g, p)
    play_phase(g, p)
    use_power(g, p)
    attack_phase(g, p)   # для істот, що отримали Наскок/Ривок після розіграшу
    g.end_turn(p)
    if getattr(p, 'extra_turns', 0) > 0:      # Зупинене Небо: ще один хід
        p.extra_turns -= 1
        ai_turn(g, p)
        g.turn -= 1                             # черговість у циклі симулятора — за парністю ходу


def mulligan(g, p, n):
    for _ in range(n):
        p.hand.append(p.deck.pop())
    back = [c for c in p.hand if c['cost'] >= 5]
    for c in back:
        p.hand.remove(c)
        p.deck.insert(0, c)
    for _ in range(len(back)):
        p.hand.append(p.deck.pop())


NEUTRAL = 'Нейтральні'
P_NEUTRAL = 0.6


def build(rng, packs_taken, name, seat):
    """Колода = 2 знамена свого бога АБО 1 знамено бога + 1 нейтральне. Два боги в одній колоді заборонені."""
    gods = [g for g in {v[0] for v in PACKS.values()} if g != NEUTRAL]
    gods = [g for g in gods if sum(1 for k, v in PACKS.items() if v[0] == g and k not in packs_taken) >= 1]
    god = rng.choice(sorted(gods))
    own = [k for k, v in PACKS.items() if v[0] == god and k not in packs_taken]
    neu = [k for k, v in PACKS.items() if v[0] == NEUTRAL and k not in packs_taken]
    if (rng.random() < P_NEUTRAL and neu) or len(own) < 2:
        two = [rng.choice(own), rng.choice(neu)]
    else:
        two = rng.sample(own, 2)
    packs_taken.update(two)
    deck = pack_list(two[0]) + pack_list(two[1])
    rng.shuffle(deck)
    del deck[DECK_SIZE:]          # 2 знамена по 16 = 32 → 30 (зайві відкладаються)
    return Player(name, god, deck, seat), two


DECK_SIZE = 30


def run_game(seed, log=False, awakening=False, forced=None):
    rng = random.Random(seed)
    taken = set()
    if forced:
        (pa, ga), (pb, gb) = forced
        d1 = pack_list(pa[0]) + pack_list(pa[1]); rng.shuffle(d1); del d1[DECK_SIZE:]
        d2 = pack_list(pb[0]) + pack_list(pb[1]); rng.shuffle(d2); del d2[DECK_SIZE:]
        p1 = Player('Андрій', ga, d1, 0); p2 = Player('Дружина', gb, d2, 1)
        k1, k2 = list(pa), list(pb)
    else:
        p1, k1 = build(rng, taken, 'Андрій', 0)
        p2, k2 = build(rng, taken, 'Дружина', 1)
    if rng.random() < 0.5:
        p1, p2 = p2, p1
        k1, k2 = k2, k1
    g = Game(p1, p2, log=log, rng=rng, awakening=awakening)
    g.log(f"{p1.name}: {p1.god}, знамена {'+'.join(PACKS[k][1] for k in k1)} (ходить першим)")
    g.log(f"{p2.name}: {p2.god}, знамена {'+'.join(PACKS[k][1] for k in k2)}")
    mulligan(g, p1, 3)
    mulligan(g, p2, 4 + EXTRA2)
    p2.iskra = True
    g.skip_first_draw = SKIP1
    err = None
    try:
        while g.turn < 80:
            ai_turn(g, g.p[g.turn % 2])
        g.winner = 'timeout'
    except GameOver:
        pass
    except Exception as e:  # ловимо поломки логіки
        import traceback
        err = traceback.format_exc()
        g.winner = 'error'
    return g, (k1, k2), err


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    g, k, err = run_game(1, log=True)
    print('\n'.join(g.lines[:200]))
    print('ПЕРЕМОЖЕЦЬ:', getattr(g.winner, 'name', g.winner), 'ходів', g.turn)
    if err:
        print(err)
