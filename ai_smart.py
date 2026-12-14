# -*- coding: utf-8 -*-
"""Сильніший ШІ (симуляції tests/balance_all.py і комп'ютер у грі, online/game_core.py): перебір дій з оцінкою позиції.
На кожному кроці ходу пробує кожну доступну дію (зіграти карту, атакувати конкретну ціль, сила бога, кінець ходу)
на копії гри, дограє хід простим ШІ (sim.py), оцінює позицію й виконує найкращу дію."""
import copy
import os
import random
import sim
from engine import Minion, GameOver
from cards import friends, enemies

_SHARED = {}


def share(*card_lists):
    """Картки (dict) не змінюються під час гри — не копіюємо їх, щоб копія гри була швидкою."""
    for lst in card_lists:
        for c in lst:
            _SHARED[id(c)] = c


def clone(g):
    memo = dict(_SHARED)
    g2 = copy.deepcopy(g, memo)
    g2.log_on = False
    return g2


def evaluate(g, p):
    o = p.opp
    if g.winner is p:
        return 1e6
    if g.winner is o:
        return -1e6
    mine = [m for m in p.board if not m.dead]
    theirs = [m for m in o.board if not m.dead]
    s = (p.hp - o.hp) * 1.0
    s += sum(m.value(g) for m in mine) - 1.15 * sum(m.value(g) for m in theirs)
    s += 1.2 * (len(p.hand) - len(o.hand))
    s += 0.6 * (len(p.deck) > 0) - 0.6 * (len(o.deck) > 0)
    # загроза смертельного удару наступного ходу
    their_atk = sum(m.atk(g) for m in theirs)
    if their_atk >= p.hp:
        s -= 40
    my_atk = sum(m.atk(g) for m in mine)
    if my_atk >= o.hp and not any(m.has('Охоронець') for m in theirs):
        s += 25
    return s


def finish_turn(g, p):
    """Дограти хід простим ШІ (без start_turn) і завершити його."""
    sim.play_phase(g, p)
    sim.attack_phase(g, p)
    sim.play_phase(g, p)
    sim.use_power(g, p)
    sim.attack_phase(g, p)
    g.end_turn(p)


def actions(g, p):
    acts = [('end',)]
    seen = set()
    for i, c in enumerate(p.hand):
        if sim.can_play(g, p, c) and c['id'] not in seen:
            seen.add(c['id']); acts.append(('play', i, False))
    for i, c in enumerate(p.echo_zone):
        if sim.can_play(g, p, c):
            acts.append(('play', i, True))
    if not p.power_used and p.mana >= sim.power_cost(p):
        acts.append(('power',))
    for ai, m in enumerate(p.board):
        if m.dead or not m.can_attack() or m.atk(g) <= 0:
            continue
        rushing = m.exhausted and not m.has('Ривок')
        for t in g.legal_targets(p, rushing):
            if t is p.opp:
                acts.append(('atk', ai, 'hero'))
            elif isinstance(t, Minion):
                acts.append(('atk', ai, p.opp.board.index(t)))
    r = p.relic
    if r and not r['card'].get('no_attack') and not p.hero_attacked and not p.hero_frozen and r['atk'] > 0:
        for t in g.legal_targets(p, False):
            acts.append(('hero', 'hero' if t is p.opp else p.opp.board.index(t)))
    return acts


def apply(g, p, a):
    k = a[0]
    if k == 'play':
        c = (p.echo_zone if a[2] else p.hand)[a[1]]
        g.play(p, c, None, from_echo=a[2], pos=sim.choose_pos(g, p, c))
    elif k == 'power':
        sim.use_power(g, p)
        return 'noop' if not p.power_used else None
    elif k == 'atk':
        m = p.board[a[1]]
        t = p.opp if a[2] == 'hero' else p.opp.board[a[2]]
        g.minion_attack(p, m, t)
    elif k == 'hero':
        t = p.opp if a[1] == 'hero' else p.opp.board[a[1]]
        g.hero_attack(p, t)
    g.cleanup() if hasattr(g, 'cleanup') else None


DEPTH = int(os.environ.get('DEPTH', '3'))   # скільки ходів ПІСЛЯ поточного дограти (суперник, ми, суперник)
TOPK = int(os.environ.get('TOPK', '4'))     # скільки найкращих дій перевіряти глибоко
ROLLS = int(os.environ.get('ROLLS', '2'))   # скільки варіантів майбутнього (добори, кубики) усереднювати
WDEEP = float(os.environ.get('WDEEP', '0.65'))


def rollout(g2, p2, depth):
    """Дограти ще depth ходів простим ШІ (суперник, ми, ...), не виходячи за межі гри."""
    try:
        who = p2.opp
        for _ in range(depth):
            if g2.winner:
                break
            sim.ai_turn(g2, who)
            who = who.opp
    except GameOver:
        pass
    except Exception:
        pass


def after_action(g, p, a):
    g2 = clone(g)
    p2 = g2.p[g.p.index(p)]
    try:
        if a[0] == 'end':
            g2.end_turn(p2)
        else:
            if apply(g2, p2, a) == 'noop':
                return None, None
            finish_turn(g2, p2)
    except GameOver:
        pass
    except Exception:
        return None, None
    return g2, p2


def score_action(g, p, a):
    g2, p2 = after_action(g, p, a)
    if g2 is None:
        return -1e9
    return evaluate(g2, p2)


def deep_score(g, p, a, base):
    """Оцінка дії з поглядом на DEPTH ходів уперед: дограємо поточний хід, потім ходи по черзі простим ШІ."""
    if base <= -1e8 or base >= 1e6 or DEPTH <= 0:
        return base
    tot = 0.0
    for r in range(ROLLS):
        g2, p2 = after_action(g, p, a)
        if g2 is None:
            return -1e9
        if not g2.winner:
            g2.rng = random.Random(g.rng.random())
            rollout(g2, p2, DEPTH)
        # дисконтований підсумок: позиція після нашого ходу + позиція через DEPTH ходів
        tot += (1 - WDEEP) * base + WDEEP * evaluate(g2, p2)
    return tot / ROLLS


def choose(g, p):
    """Найкраща дія зараз (g не змінюється: усе пробуємо на копіях). ('end',) — завершити хід."""
    acts = actions(g, p)
    if len(acts) == 1:
        return acts[0]
    sc = [(score_action(g, p, a), k) for k, a in enumerate(acts)]
    sc.sort(reverse=True)
    top = [(deep_score(g, p, acts[k], v), -k) for v, k in sc[:TOPK]]
    return acts[-max(top)[1]]


def smart_turn(g, p):
    g.start_turn(p)
    if p.iskra and any(g.cost(p, c) == p.mana + 1 for c in p.hand if c['type'] != 'trap'):
        p.iskra = False; p.mana += 1; p.turn_mana += 1
    sim.use_orders(g, p)
    for _ in range(25):
        best = choose(g, p)
        if best[0] == 'end':
            break
        if apply(g, p, best) == 'noop':
            break
    g.end_turn(p)
    if getattr(p, 'extra_turns', 0) > 0:
        p.extra_turns -= 1
        smart_turn(g, p)
        g.turn -= 1
