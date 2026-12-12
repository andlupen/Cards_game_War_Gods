# -*- coding: utf-8 -*-
"""Цільові тести механік «Знамен Богів» (рушій + онлайн Match API).
Запуск: python -I test_mech.py <шлях до viyna_bohiv>"""
import sys, os, random, copy, traceback
ROOT = os.path.abspath(sys.argv[1])
sys.path.insert(0, ROOT); sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(ROOT)
import engine as E, cards as C
import game_core as GC
E.HERO_HP = 25    # механічні тести рушія розраховані на 25; онлайн-режим duo має 30 (GC.DECK['hp'])
from engine import Game, Player, Minion, GameOver

B = {c['id']: c for c in C.CARDS}
RES = []


def vanilla(atk, hp, name='Манекен', kws=(), **kw):
    d = dict(id='T-' + name, name=name, type='creature', cost=1, atk=atk, hp=hp, kws=tuple(kws), text='', sub='Людина')
    d.update(kw)
    return d


def game(deck_n=10):
    filler = vanilla(1, 1, 'Наповнювач')
    p1 = Player('A', 'Аурелія', [dict(filler) for _ in range(deck_n)], 0)
    p2 = Player('B', 'Мортесса', [dict(filler) for _ in range(deck_n)], 1)
    g = Game(p1, p2, rng=random.Random(1), log=True)
    g.active = p1; g.turn = 1
    for p in (p1, p2):
        p.max_mana = p.mana = 10
    return g, p1, p2


def put(g, p, card, ready=True):
    m = g.summon(p, card)
    if ready:
        m.exhausted = False
    return m


def check(name, cond, detail=''):
    RES.append((name, bool(cond), detail))


def run(name, fn):
    try:
        fn()
    except Exception as e:
        RES.append((name, False, 'ВИНЯТОК: ' + ''.join(traceback.format_exception_only(type(e), e)).strip()))


def safe(fn):
    try:
        fn()
    except GameOver:
        pass

# ------------------------------------------------------------------ базовий бій

def t_combat():
    g, a, b = game()
    x = put(g, a, vanilla(3, 4)); y = put(g, b, vanilla(2, 3))
    g.minion_attack(a, x, y)
    check('Бій: обидві істоти б’ють одна одну', x.hp == 2 and y not in b.board, f'x.hp={x.hp}')
    check('Бій: атакувати двічі за хід не можна', not x.can_attack())


def t_summoning_sickness():
    g, a, b = game()
    x = put(g, a, vanilla(3, 3), ready=False)
    check('Хвороба виклику: нова істота не атакує', not x.can_attack())
    r = put(g, a, B['Ф1-04'], ready=False)
    check('Ривок: атакує одразу', r.can_attack() and b in g.legal_targets(a, False))
    n = put(g, a, B['Ф1-06'], ready=False)
    rushing = n.exhausted and not n.has('Ривок')
    check('Наскок: атакує одразу, але лише істот (не бога)', n.can_attack() and b not in g.legal_targets(a, rushing))


def t_taunt():
    g, a, b = game()
    x = put(g, a, vanilla(3, 3)); put(g, b, vanilla(1, 1)); t = put(g, b, B['Ф2-03'])
    lt = g.legal_targets(a)
    check('Охоронець: можна атакувати лише Охоронця', lt == [t], str([getattr(m, 'name', 'БОГ') for m in lt]))


def t_shield():
    g, a, b = game()
    x = put(g, a, vanilla(5, 5)); s = put(g, b, B['А2-05'])
    g.minion_attack(a, x, s)
    check('Щит: поглинає перший удар повністю', s.hp == s.maxhp and not s.shield and s in b.board)
    g, a, b = game()
    p = put(g, a, B['М2-01']); s = put(g, b, vanilla(3, 5, kws=('Щит',)))
    g.minion_attack(a, p, s)
    check('Щит + Смертоносність: Щит рятує від отрути', s in b.board and not s.dead)


def t_poison():
    g, a, b = game()
    p = put(g, a, B['М2-01']); big = put(g, b, vanilla(8, 8))
    g.minion_attack(a, p, big)
    check('Смертоносність: будь-яке пошкодження вбиває', big not in b.board)


def t_lifesteal():
    g, a, b = game()
    a.hp = 15
    v = put(g, a, B['А2-05'])
    g.minion_attack(a, v, b)
    check('Вампіризм: лікує бога на завдану шкоду', a.hp == 19, f'hp={a.hp}')
    g, a, b = game(); a.hp = 15
    v = put(g, a, vanilla(4, 6, kws=('Вампіризм',))); t = put(g, b, vanilla(1, 1))
    g.minion_attack(a, v, t)
    check('Вампіризм: рахує лише реально втрачене здоров’я (4 по істоті 1/1 → +1)', a.hp == 16, f'hp={a.hp}')


def t_armor():
    g, a, b = game()
    w = put(g, a, vanilla(1, 5)); arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)  # Броня 1 + 1 = 2
    g.minion_attack(a, w, arm)
    check('Броня 2: удар 1 не проходить', arm.dmg == 0)
    g, a, b = game()
    w = put(g, a, vanilla(2, 5)); arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)
    g.minion_attack(a, w, arm)
    check('Броня 2: удар 2 не проходить (рівний Броні)', arm.dmg == 0)
    g, a, b = game()
    w = put(g, a, vanilla(3, 5)); arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)
    g.minion_attack(a, w, arm)
    check('Броня 2: удар 3 завдає 1', arm.dmg == 1)
    g, a, b = game()
    w = put(g, a, vanilla(5, 5)); arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)
    g.minion_attack(a, w, arm)
    check('Броня 2: удар 5 завдає 3', arm.dmg == 3)
    g, a, b = game()
    p = put(g, a, B['М2-01']); arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)
    g.minion_attack(a, p, arm)
    check('Броня 2 проти Смертоносності 1/1: удар не пройшов — отрута не діє', arm in b.board)
    g, a, b = game()
    arm = put(g, b, B['Н2-02']); g.add_armor(arm, 1)
    g.casting = a; g.damage(a, arm, 1, spell=True); g.casting = None
    check('Броня: закляття її ігнорують', arm.dmg == 1)
    g, a, b = game()
    arm = put(g, a, B['Н2-02']); g.add_armor(arm, 1); att = put(g, b, vanilla(1, 3))
    g.active = a
    g.minion_attack(a, arm, att)
    check('Броня діє і на контратаку', arm.dmg == 0 and att.dmg == 2)
    g, a, b = game()
    m = put(g, a, B['Н2-02']); g.add_armor(m, 2)
    check('Підняття Броні: +2 → Броня 3', m.armor == 3)
    g.silence(m)
    check('Прокляття знімає Броню (і бонусну)', m.armor == 0)


def t_thorns():
    g, a, b = game()
    x = put(g, a, vanilla(1, 5)); t = put(g, b, B['Ф2-03'])  # 2/4 Шипи 1
    g.minion_attack(a, x, t)
    check('Шипи 1: атакувальник отримує контратаку + 1', x.dmg == 3, f'dmg={x.dmg}')
    g, a, b = game()
    a.relic = {'card': dict(id='R', name='Меч', type='relic', atk=2, hp=2, kws=()), 'atk': 2, 'dur': 2}
    t = put(g, b, B['Ф2-03'])
    hp0 = a.hp
    g.hero_attack(a, t)
    check('Шипи діють і на бога, що атакує реліквією', a.hp == hp0 - 3, f'{hp0}->{a.hp}')


def t_ward():
    g, a, b = game()
    w = put(g, b, B['А1-13'])
    g.casting = a; g.damage(a, w, 3, spell=True); g.casting = None
    check('Оберіг: перше вороже закляття не діє', w.dmg == 0 and not w.ward)
    g.casting = a; g.damage(a, w, 1, spell=True); g.casting = None
    check('Оберіг: друге закляття вже діє', w.dmg == 1)
    g, a, b = game()
    w = put(g, b, B['А1-13']); x = put(g, a, vanilla(1, 5))
    g.minion_attack(a, x, w)
    check('Оберіг не захищає від атак істот', w.dmg == 1 and w.ward)
    g, a, b = game()
    w = put(g, a, B['А1-13'])
    g.casting = a; g.damage(a, w, 1, spell=True); g.casting = None
    check('Оберіг не блокує власні закляття', w.dmg == 1 and w.ward)


def t_stealth():
    g, a, b = game()
    x = put(g, a, vanilla(3, 3)); s = put(g, b, B['М3-03'])
    check('Тінь: не можна атакувати', s not in g.legal_targets(a))
    g.active = b
    g.minion_attack(b, s, a)
    check('Тінь знімається після атаки', not s.stealth)
    g, a, b = game()
    put(g, a, vanilla(3, 3)); s = put(g, b, vanilla(1, 1, kws=('Тінь', 'Охоронець')))
    check('Тінь + Охоронець: невидимий Охоронець не блокує бога', b in g.legal_targets(a))


def t_rage():
    g, a, b = game()
    r = put(g, a, B['Н1-07'])  # 4/3 Лють
    a0 = r.atk(g); r.dmg = 1
    check('Лють: +2 Атаки, поки поранена', a0 == 4 and r.atk(g) == 6)
    g.heal(r, 5)
    check('Лють: після зцілення бонус зникає', r.atk(g) == 4)


def t_double_strike():
    g, a, b = game()
    d = put(g, a, B['Н4-13'])
    g.minion_attack(a, d, b)
    ok1 = d.can_attack()
    g.minion_attack(a, d, b)
    check('Подвійний удар: дві атаки за хід, третьої немає', ok1 and not d.can_attack() and b.hp == 25 - 4, f'hp={b.hp}')
    g.end_turn(a); g.start_turn(b); g.end_turn(b); g.start_turn(a)
    check('Подвійний удар: наступного ходу знову дві атаки', d.can_attack() and not d.ds_used)


def t_regen():
    g, a, b = game()
    z = put(g, a, B['Ф2-05']); z.dmg = 3
    g.end_turn(a)
    check('Регенерація 2: в кінці свого ходу лікує 2', z.dmg == 1)


def t_reborn():
    g, a, b = game()
    r = put(g, a, B['М3-01']); x = put(g, b, vanilla(5, 5))
    g.damage(b, r, 5); g.cleanup()
    nr = [m for m in a.board if m.name == r.name]
    check('Відродження: повертається з 1 здоров’ям', len(nr) == 1 and nr[0].hp == 1 and nr[0].reborn)
    g.damage(b, nr[0], 1); g.cleanup()
    check('Відродження: лише один раз', not any(m.name == r.name for m in a.board) and r.card in a.grave)
    g, a, b = game()
    r = put(g, a, B['М3-01']); g.silence(r); g.damage(b, r, 5); g.cleanup()
    check('Прокляття вимикає Відродження', not a.board)


def t_statuses():
    g, a, b = game()
    m = put(g, a, vanilla(3, 5)); g.add_burn(m, 2)
    g.start_turn(a)
    check('Опік: 1 пошкодження на початку ходу власника', m.dmg == 1 and m.burn == 1)
    g.start_turn(a)
    check('Опік N: діє N ходів', m.dmg == 2 and m.burn == 0)
    g, a, b = game()
    m = put(g, a, vanilla(3, 5)); g.add_rot(m)
    g.start_turn(a)
    check('Гниль: -1 Атаки на початку кожного ходу', m.atk(g) == 2)
    g.heal(m, 1)
    check('Зцілення знімає Гниль (і повертає Атаку)', m.atk(g) == 3 and not m.rot_on)
    g, a, b = game()
    m = put(g, a, vanilla(2, 5)); g.add_bleed(m)
    g.minion_attack(a, m, b)
    check('Кровотеча: після атаки істота втрачає 1', m.dmg == 1)


def t_freeze():
    g, a, b = game()
    m = put(g, b, vanilla(3, 3))
    g.active = a; g.freeze(m)
    g.end_turn(a); g.start_turn(b)
    check('Сон: не атакує в наступний свій хід', not m.can_attack())
    g.end_turn(b); g.start_turn(a); g.end_turn(a); g.start_turn(b)
    check('Сон: прокидається через хід', m.can_attack())


def t_silence():
    g, a, b = game()
    m = put(g, b, vanilla(3, 3, kws=('Щит', 'Охоронець', 'Смертоносність')))
    g.silence(m)
    check('Прокляття: знімає Щит, Охоронця, Смертоносність', not m.shield and not m.has('Охоронець') and not m.has('Смертоносність'))


def t_limits():
    g, a, b = game()
    for _ in range(7):
        g.summon(a, vanilla(1, 1))
    check('Поле: максимум 6 істот', len(a.board) == 6)
    g, a, b = game()
    a.hand = [vanilla(1, 1, name=f'К{i}', cost=i) for i in range(11)]
    g.end_turn(a)
    check('Рука: в кінці ходу скидається до 9', len(a.hand) == 9)
    g, a, b = game(deck_n=0)
    safe(lambda: g.draw(a)); safe(lambda: g.draw(a))
    check('Виснаження: 2, потім 3', a.hp == 25 - 2 - 3, f'hp={a.hp}')


def t_traps():
    g, a, b = game()
    a.traps = [B['С2-10']]
    x = put(g, b, vanilla(3, 5))
    g.active = b
    g.minion_attack(b, x, a)
    check('Руна розриву: 4 пошкодження атакувальнику до бою', x.dmg == 4 and a.hp == 25 - 3 and not a.traps, f'x.dmg={x.dmg} hp={a.hp}')
    g, a, b = game()
    a.traps = [B['С2-11']]
    x = put(g, b, vanilla(3, 5))
    g.active = b
    g.minion_attack(b, x, a)
    check('Пастка дзеркал: атака на бога скасована, істота в руці', a.hp == 25 and x not in b.board and x.card in b.hand)
    g, a, b = game()
    a.traps = [B['С2-10']]
    x = put(g, a, vanilla(3, 5))
    g.active = a
    g.minion_attack(a, x, b)
    check('Пастка не спрацьовує у хід власника', a.traps)
    g, a, b = game()
    a.traps = [B['С2-12']]
    m = put(g, a, B['Н2-06'])
    g.active = b
    g.damage(b, m, 10); g.cleanup()
    check('Відлуння душі: загибла істота повертається в руку', any(c['id'] == 'Н2-06' for c in a.hand))
    g, a, b = game()
    a.traps = [B['С2-09']]; a.hand = []
    b.hand = [B['Н2-06']]; g.active = b
    g.play(b, b.hand[0], None)
    mm = b.board[-1]
    check('Руна варти: розіграна істота 3+ засинає, власник пастки бере карту', mm.frozen and len(a.hand) == 1)


def t_echo_foresee():
    g, a, b = game()
    t = put(g, b, vanilla(2, 9))
    c = B['С3-14']; a.hand = [c]
    g.play(a, c, None)
    ok1 = c in a.echo_zone and c not in a.grave
    g.play(a, c, None, from_echo=True)
    check('Відлуння: закляття грається вдруге з Склепу, потім іде в Склеп', ok1 and c in a.grave and c not in a.echo_zone and t.dmg == 4, f'dmg={t.dmg}')
    g, a, b = game()
    a.deck = [vanilla(1, 1, name=f'D{i}', cost=i % 5) for i in range(10)]
    a.hand = [B['С1-13']]
    top = [x['name'] for x in a.deck[-4:]]
    g.play(a, a.hand[0], None)
    got = a.hand[-1]['name']; bottom = [x['name'] for x in a.deck[:3]]
    check('Передбачення 4: 1 з 4 верхніх у руку, 3 під низ', got in top and set(bottom) == set(top) - {got} and len(a.deck) == 9)


def t_powers():
    m = GC.Match(['A', 'B'], ['Аурелія', 'Селестор'], [GC.deck_cards(['А1', 'А2'])[:30], GC.deck_cards(['С1', 'С2'])[:30]], seed=3)
    m.mulligan(0, []); m.mulligan(1, [])
    s = m.active_seat(); p = m.P(s)
    p.mana = 5
    if p.god == 'Аурелія':
        m.power(s)
        check('Сила Аурелії: Вартовий на полі, сила раз за хід', len(p.board) == 1 and not m.power_info(p)['ok'])
    else:
        m.power(s, {'kind': 'hero', 'seat': 1 - s})
        check('Сила Селестора: 1 пошкодження у вибрану ціль', m.P(1 - s).hp == 24)
    try:
        m.power(s); check('Сила бога: повторно не можна', False)
    except ValueError:
        check('Сила бога: повторно не можна', True)


def t_match_api():
    m = GC.Match(['A', 'B'], ['Мортесса', 'Ферон'], [GC.deck_cards(['М1', 'М2'])[:30], GC.deck_cards(['Ф1', 'Ф2'])[:30]], seed=7)
    first = m.P(m.first); second = m.P(1 - m.first)
    check('Старт: перший 3 карти, другий 4 + Іскра', len(first.hand) == 3 and len(second.hand) == 4 and second.iskra and not first.iskra)
    m.mulligan(m.first, [0, 1]); m.mulligan(1 - m.first, [])
    check('Перездача: розмір руки зберігся; після добору 4', len(first.hand) == 4)
    try:
        m.end_turn(1 - m.first); check('Не можна ходити в хід суперника', False)
    except ValueError:
        check('Не можна ходити в хід суперника', True)
    m.end_turn(m.first)
    s = m.active_seat()
    m.iskra(s)
    check('Іскра: +1 мана, одноразова', m.P(s).mana == 2 and not m.P(s).iskra)
    # Тінь онлайн: ворожа Тінь не в списку цілей атаки
    p = m.P(s); o = m.P(1 - s)
    sh = m.g.summon(o, B['М2-13']); x = m.g.summon(p, vanilla(2, 2)); x.exhausted = False
    v = m.minion_view(x, s)
    check('Онлайн: Тінь не пропонується як ціль атаки', {'kind': 'minion', 'uid': sh.uid} not in v['targets'])
    try:
        m.attack(s, x.uid, {'kind': 'minion', 'uid': sh.uid}); check('Онлайн: атака в Тінь відхиляється', False)
    except ValueError:
        check('Онлайн: атака в Тінь відхиляється', True)


def t_target_pick():
    """Вибір цілі гравцем: ефект б'є саме вибрану ціль."""
    bad = []
    for c in C.CARDS:
        kind = GC.TARGET.get(c['id'])
        if kind not in ('enemy', 'any') or c['type'] != 'spell':
            continue
        m = GC.Match(['A', 'B'], ['Аурелія', 'Мортесса'], [GC.deck_cards(['А1', 'А2'])[:30], GC.deck_cards(['М1', 'М2'])[:30]], seed=1)
        m.mulligan(0, []); m.mulligan(1, [])
        s = m.active_seat(); p = m.P(s); o = m.P(1 - s)
        p.mana = p.max_mana = 10
        e1 = m.g.summon(o, vanilla(6, 9, name='Великий')); e2 = m.g.summon(o, vanilla(1, 1, name='Малий'))
        e1.dmg = 3                                     # поранена — щоб і Зцілення було видно
        p.hand.append(c)
        if e1 not in m.targets_for_card(p, c):         # ціль не дозволена текстом карти — гра її й не пропонує
            continue
        before = (e1.dmg, e1.silenced, e1.frozen, e1.counters, e1.rot_on, e1.burn, e1.bleed)
        try:
            m.play(s, len(p.hand) - 1, {'kind': 'minion', 'uid': e1.uid})
        except ValueError as ex:
            bad.append(f"{c['id']} {c['name']}: {ex}"); continue
        after = (e1.dmg, e1.silenced, e1.frozen, e1.counters, e1.rot_on, e1.burn, e1.bleed)
        hit = before != after or e1.dead or e1 not in o.board
        if not hit and not m.g.pick_used:
            bad.append(f"{c['id']} {c['name']} — вибрана ціль проігнорована")
    check(f'Онлайн: закляття з ціллю б’ють вибрану ворожу істоту', not bad, '; '.join(bad[:12]))


def t_target_rules():
    """Цілі з обмеженням у тексті: пропонуються лише дозволені, вибрана ціль поважається."""
    m = GC.Match(['A', 'B'], ['Аурелія', 'Ферон'], [GC.deck_cards(['А1', 'А2'])[:30], GC.deck_cards(['Ф1', 'Ф2'])[:30]], seed=1)
    m.mulligan(0, []); m.mulligan(1, []); s = m.active_seat(); p = m.P(s); o = m.P(1 - s)
    small = m.g.summon(o, vanilla(1, 3, name='Малий')); big = m.g.summon(o, vanilla(6, 6, name='Великий'))
    beast = m.g.summon(p, vanilla(2, 2, name='Вовк', sub='Звір')); man = m.g.summon(p, vanilla(2, 2, name='Воїн'))
    B2 = {c['id']: c for c in list(C.CARDS) + list(GC.REWARDS)}
    ok1 = m.targets_for_card(p, B2['А1-10']) == [big]
    ok2 = m.targets_for_card(p, B2['Ф2-09']) == [small]
    ok3 = m.targets_for_card(p, B2['ФР-03']) == [beast]
    check('Онлайн: Вирок Зорі / Терновий полон / «дружній Звір» пропонують лише дозволені цілі', ok1 and ok2 and ok3, f'{ok1} {ok2} {ok3}')


def t_nine_mana():
    """Легендарні нагороди за 9 мани."""
    RB = {c['id']: c for c in GC.REWARDS}
    # Сонце в зеніті
    g, a, b = game(); a.hp = 10; c = RB['АЛ-06']; a.hand = [c]
    g.play(a, c, None); m = a.board[-1]
    check('9 мани: Сонце в зеніті — Зцілення 8, Щит, Охоронець, Вампіризм',
          a.hp == 18 and m.shield and m.has('Охоронець') and m.has('Вампіризм'), f'hp={a.hp}')
    # Жниця Світів
    g, a, b = game(); put(g, a, vanilla(2, 2)); [put(g, b, vanilla(3, 3)) for _ in range(3)]
    c = RB['МЛ-06']; a.hand = [c]; g.play(a, c, None)
    names = sorted(x.name for x in a.board)
    check('9 мани: Жниця Світів — знищує всіх інших, 3 Кістяки за 3 ворогів',
          not b.board and names.count('Кістяк') == 3 and len(a.board) == 4, f'a={names} b={len(b.board)}')
    # Прадавній Звір
    g, a, b = game(); c = RB['ФЛ-06']; a.hand = [c]; g.play(a, c, None)
    big = [x for x in a.board if x.name == 'Прадавній Звір'][0]
    check('9 мани: Прадавній Звір — 9/9 з Ривком, два Вовченята',
          big.can_attack() and sum(x.name == 'Вовченя' for x in a.board) == 2 and big.atk(g) == 9)
    # Зорепад
    g, a, b = game(); e1 = put(g, b, vanilla(2, 5)); e2 = put(g, b, vanilla(1, 3)); hand0 = 0
    c = RB['СЛ-06']; a.hand = [c]; hp0 = b.hp; g.play(a, c, None)
    check('9 мани: Зорепад — 4 усім ворожим істотам, 4 богові, 2 карти',
          e1.dmg == 4 and e2 not in b.board and b.hp == hp0 - 4 and len(a.hand) == 2, f'e1={e1.dmg} hp={b.hp} hand={len(a.hand)}')


def t_target_text():
    """Тип цілі в онлайні проти тексту карти."""
    odd = []
    for c in C.CARDS:
        k = GC.TARGET.get(c['id']); t = c.get('text', '').lower()
        if k == 'any' and ('істоті' in t or 'істоту' in t) and 'бог' not in t:
            odd.append(f"{c['id']} {c['name']}: можна цілити бога, хоча в тексті лише істота")
        if k == 'enemy' and 'дружн' in t and 'ворож' not in t:
            odd.append(f"{c['id']} {c['name']}: ціль ворожа, а в тексті дружня")
        if k == 'friend' and 'ворож' in t and 'дружн' not in t:
            odd.append(f"{c['id']} {c['name']}: ціль дружня, а в тексті ворожа")
    check('Онлайн: тип цілі відповідає тексту карт', not odd, ' | '.join(odd[:15]) + (f' …(+{len(odd)-15})' if len(odd) > 15 else ''))


def t_turret():
    """Вежа-самостріл: наприкінці свого ходу б'є 1 випадкову ворожу істоту, свою — ні; без ворогів нічого не робить."""
    import rares
    T = next(c for c in rares.RARES if c['name'] == 'Вежа-самостріл')
    g, p1, p2 = game()
    tw = put(g, p1, T)
    g.end_turn(p1)
    check('Вежа: без ворожих істот — без помилок', tw.hp == 5 and p2.hp == E.HERO_HP)
    f = put(g, p1, vanilla(1, 3, 'Свій'))
    e1 = put(g, p2, vanilla(1, 3, 'В1')); e2 = put(g, p2, vanilla(1, 3, 'В2'))
    g.end_turn(p1)
    check('Вежа: рівно 1 пошкодження одній ворожій істоті', sorted([e1.hp, e2.hp]) == [2, 3] and f.hp == 3 and tw.hp == 5,
          f'{e1.hp} {e2.hp} {f.hp}')
    g.end_turn(p2)
    check('Вежа: у хід суперника не стріляє', sorted([e1.hp, e2.hp]) == [2, 3])


def t_kaliksar():
    """Каліксар: Борг, Найм, повернення, Склеп справжнього власника, повне поле, Печатка, сила бога."""
    import rares
    K = {c['name']: c for c in list(C.CARDS) + list(rares.RARES) if c['god'] == 'Каліксар'}
    # Борг 3 у свій хід — одразу переходить, втомлена
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 3, 'Боржник'))
    g.add_debt(p1, e, 2)
    check('Борг: 2 мітки — ще у власника', e.owner is p2 and e.debt == 2)
    g.add_debt(p1, e, 1)
    check('Борг: на 3 мітках у свій хід переходить одразу', e in p1.board and e.owner is p1 and e.debt == 0 and e.exhausted)
    # смерть забраної — карта у Склеп справжнього власника
    e.dead = True; g.cleanup()
    check('Забрана істота гине — у Склеп справжнього власника', any(c['name'] == 'Боржник' for c in p2.grave)
          and not any(c['name'] == 'Боржник' for c in p1.grave))
    # Борг 3 у хід суперника — перехід на початку ходу кредитора
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 2, 'Б2'))
    g.active = p2
    g.add_debt(p1, e, 3)
    check('Борг у хід суперника: поки що не переходить', e.owner is p2)
    g.active = p1; safe(lambda: g.start_turn(p1))
    check('Борг: переходить на початку ходу кредитора', e.owner is p1)
    # сильніша істота (Атака 3+) — потрібно 4 мітки; Атака 2 — 3
    g, p1, p2 = game()
    big = put(g, p2, vanilla(4, 4, 'Сильний'))
    g.add_debt(p1, big, 3)
    check('Борг: істота з Атакою 4 на 3 мітках ще у власника', big.owner is p2 and big.debt == 3 and g.debt_need(big) == 4)
    g.add_debt(p1, big, 1)
    check('Борг: істота з Атакою 4 переходить на 4 мітках', big.owner is p1)
    g, p1, p2 = game()
    mid = put(g, p2, vanilla(3, 5, 'Середній'))
    g.add_debt(p1, mid, 3)
    check('Борг: істота з Атакою 3 на 3 мітках ще у власника', mid.owner is p2 and g.debt_need(mid) == 4)
    low = put(g, p2, vanilla(2, 5, 'Слабкий'))
    g.add_debt(p1, low, 3)
    check('Борг: істота з Атакою 2 переходить на 3 мітках', low.owner is p1)
    # Найм: готова атакувати, повертається наприкінці ходу
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 4, 'Найм'))
    g.hire(p1, e)
    check('Найм: істота у вас і може атакувати', e.owner is p1 and e.can_attack())
    safe(lambda: g.minion_attack(p1, e, p2))
    check('Найм: б’є ворожого бога', p2.hp == E.HERO_HP - 2)
    g.end_turn(p1)
    check('Найм: наприкінці ходу повертається власнику', e.owner is p2 and e in p2.board and not e.hired and e.orig is None)
    # Печатка вірності
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 2, 'П'))
    g.hire(p1, e); K['Печатка вірності']['spell'](g, p1); g.end_turn(p1)
    check('Печатка вірності: найнята лишається назавжди', e.owner is p1)
    # повне поле: забрати не можна
    g, p1, p2 = game()
    for i in range(6):
        put(g, p1, vanilla(1, 1, f'Ф{i}'))
    e = put(g, p2, vanilla(2, 2, 'Повне'))
    g.add_debt(p1, e, 3); g.hire(p1, e)
    check('Повне поле: істота не переходить, Борг лишається', e.owner is p2 and e.debt == 3)
    # Найм, а поле власника заповнилось — найнята гине і йде у Склеп власника
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 2, 'Втікач'))
    g.hire(p1, e)
    for i in range(6):
        put(g, p2, vanilla(1, 1, f'В{i}'))
    g.end_turn(p1)
    check('Найм: повертатись нікуди — гине, у Склеп власника', e.dead and any(c['name'] == 'Втікач' for c in p2.grave))
    # Оберіг відбиває закляття Боргу
    g, p1, p2 = game()
    e = put(g, p2, vanilla(2, 2, 'Обережний', kws=('Оберіг',)))
    g.casting = p1; g.add_debt(p1, e, 1); g.casting = None
    check('Оберіг: перше закляття Боргу не діє', e.debt == 0 and not e.ward)
    # Посол у масці не віддає сам себе
    g, p1, p2 = game()
    big = put(g, p2, vanilla(7, 7, 'Велет'))
    p1.hand.append(dict(K['Посол у масці'])); safe(lambda: g.play(p1, p1.hand[-1], None))
    check('Посол у масці: без власних істот обміну немає (себе не віддає)', big.owner is p2 and any(m.name == 'Посол у масці' for m in p1.board))


# ------------------------------------------------------------------ Наказ, Поглинання, Сусідство, Пара (30.11)

def _online():
    """Партія через Match API: колоди з трьох знамен."""
    deck = lambda: [c['id'] for c in C.CARDS if c['pack'] in ('А1', 'А3', 'С2')][:40]
    m = GC.Match(['A', 'B'], ['Аурелія', 'Аурелія'], [deck(), deck()], seed=3)
    m.mulligan(0, []); m.mulligan(1, [])
    return m


def _next_turn(g, p1, p2):
    g.end_turn(p1); g.start_turn(p2); g.end_turn(p2); safe(lambda: g.start_turn(p1))


def t_order():
    K = {c['name']: c for c in C.CARDS}
    # Дзеркальний вартовий: Наказ (3) приспати ворога; не в хід розіграшу; перезарядка 3 ходи
    g, p1, p2 = game()
    e = put(g, p2, vanilla(3, 3, 'Ворог'))
    w = g.summon(p1, K['Дзеркальний вартовий']); w.exhausted = False
    check('Наказ: у хід розіграшу недоступний', not g.order_ok(w))
    _next_turn(g, p1, p2)
    check('Наказ: у наступний хід доступний', g.order_ok(w))
    g.use_order(p1, w)
    check('Наказ: ворог приспаний', e.frozen)
    check('Наказ: атака не витрачена', w.can_attack() and w.order_cd == 3)
    check('Наказ: одразу вдруге не можна', not g.order_ok(w))
    _next_turn(g, p1, p2); _next_turn(g, p1, p2)
    check('Наказ (3): ще перезаряджається на 2-й хід', not g.order_ok(w) and w.order_cd == 1)
    _next_turn(g, p1, p2)
    check('Наказ (3): знову доступний на 3-й хід', g.order_ok(w))
    # Вільний клинок: +2 Атаки собі
    g, p1, p2 = game()
    f = g.summon(p1, K['Вільний клинок']); f.exhausted = False; f.fresh = False
    g.use_order(p1, f)
    check('Вільний клинок: +2 Атаки до кінця ходу', f.atk(g) == f.base_atk + 2)
    g.end_turn(p1)
    check('Вільний клинок: бонус зникає', f.atk(g) == f.base_atk)
    # прокляття забирає Наказ
    g, p1, p2 = game()
    w = g.summon(p1, K['Вартовий Сяйної брами']); w.fresh = False
    g.silence(w)
    check('Наказ: прокляття його забирає', not g.order_ok(w))
    # Online
    m = _online(); g = m.g; s = g.active.seat; p = m.P(s)
    w = g.summon(p, K['Вартовий Сяйної брами']); w.fresh = False; w.exhausted = False
    a = g.summon(p, K['Послушниця Солмару']); a.fresh = False
    v = m.view(s)['me']['board']
    o = [x for x in v if x['uid'] == w.uid][0]['order']
    check('Online: у стані видно готовий Наказ з цілями', o and o['ok'] and o['n'] == 3 and len(o['targets']) == 2)
    try:
        m.order(s, w.uid, None); bad = False
    except ValueError:
        bad = True
    check('Online: Наказ без цілі відхиляється', bad and w.order_cd == 0)
    m.order(s, w.uid, {'kind': 'minion', 'uid': a.uid})
    check('Online: Наказ дав Щит обраній істоті', a.shield and w.order_cd == 3)
    try:
        m.order(s, w.uid, {'kind': 'minion', 'uid': a.uid}); bad = False
    except ValueError:
        bad = True
    check('Online: повторний Наказ відхиляється', bad)


def t_absorb():
    K = {c['name']: c for c in C.CARDS}
    g, p1, p2 = game()
    t = put(g, p1, vanilla(2, 5, 'Жертва'))
    t.dmg = 1
    m = g.summon(p1, K['Гуль-ненажера'])
    g.absorb(m, t)
    g.cleanup()
    check("Поглинання: істота отримує Атаку і здоров'я жертви", m.atk(g) == 3 + 2 and m.maxhp == 5 + 4)
    check('Поглинання: жертва гине і йде у Склеп', t.dead and any(c['name'] == 'Жертва' for c in p1.grave))
    # Передсмертний хрип поглиненої спрацьовує
    g, p1, p2 = game()
    rat = g.summon(p1, K['Падальний щур'])
    m = g.summon(p1, K['Гуль-ненажера'])
    g.absorb(m, rat); g.cleanup()
    check('Поглинання: Хрип жертви спрацьовує', any(x.name == 'Кістяк' for x in p1.board))
    check('Поглинання: чужу істоту поглинути не можна', not g.absorb(m, put(g, p2, vanilla(1, 1, 'Чужа'))))
    # Online: людина обирає жертву; без вибору — не поглинає
    mt = _online(); gg = mt.g; s = gg.active.seat; p = mt.P(s)
    p.mana = 10
    big = gg.summon(p, vanilla(4, 4, 'Своя велика'))
    p.hand.append(dict(K['Гуль-ненажера']))
    i = len(p.hand) - 1
    cv = mt.view(s)['me']['hand'][i]
    check('Online: Поглинання просить дружню ціль', cv['target'] == 'friend' and len(cv['targets']) == 1)
    mt.play(s, i, {'kind': 'minion', 'uid': big.uid})
    gh = [x for x in p.board if x.name == 'Гуль-ненажера'][0]
    check('Online: обрана жертва поглинена', big not in p.board and gh.atk(gg) == 7)
    mt = _online(); gg = mt.g; s = gg.active.seat; p = mt.P(s); p.mana = 10
    keep = gg.summon(p, vanilla(4, 4, 'Лишається'))
    p.hand.append(dict(K['Гуль-ненажера']))
    mt.play(s, len(p.hand) - 1, None)
    check('Online: без вибору людини Гуль нічого не поглинає', keep in p.board and keep.hp == 4)


def t_adj():
    K = {c['name']: c for c in C.CARDS}
    g, p1, p2 = game()
    a, b, c3 = (put(g, p1, vanilla(2, 2, n)) for n in 'abc')
    s = g.summon(p1, K['Вивідач Сірої зграї'], pos=1)
    check('Сусідство: summon ставить на вказане місце', p1.board.index(s) == 1 and p1.board[0] is a)
    check('Сусідство: аура дає сусідам +1 Атаки, іншим ні',
          a.atk(g) == 3 and b.atk(g) == 3 and c3.atk(g) == 2 and s.atk(g) == 1)
    g.destroy(s); g.cleanup()
    check('Сусідство: аура зникає разом із джерелом', a.atk(g) == 2 and b.atk(g) == 2)
    # Клич: Щит сусідам
    g, p1, p2 = game()
    a, b, c3 = (put(g, p1, vanilla(2, 2, n)) for n in 'abc')
    p1.hand.append(dict(K['Зброєносець Ордену'])); safe(lambda: g.play(p1, p1.hand[-1], None, pos=2))
    check('Сусідство: Клич дає Щит лише двом сусідам', b.shield and c3.shield and not a.shield)
    # Online: pos через Match.play (поза межами — у кінець)
    mt = _online(); gg = mt.g; s = gg.active.seat; p = mt.P(s); p.mana = 10
    x, y = gg.summon(p, vanilla(2, 2, 'x')), gg.summon(p, vanilla(2, 2, 'y'))
    p.hand.append(dict(K['Присяжний лицар'])); mt.play(s, len(p.hand) - 1, None, pos=1)
    names = [m.name for m in p.board]
    check('Online: play приймає pos', names == ['x', 'Присяжний лицар', 'y'], str(names))
    p.hand.append(dict(K['Вивідач Сірої зграї'])); mt.play(s, len(p.hand) - 1, None, pos=99)
    check('Online: pos поза межами = у кінець', p.board[-1].name == 'Вивідач Сірої зграї')


def t_pair():
    K = {c['name']: c for c in C.CARDS}
    g, p1, p2 = game()
    p1.hand += [dict(K['Гоблін-шкуродер']), dict(K['Гоблін-шкуродер'])]
    safe(lambda: g.play(p1, p1.hand[-1], None))
    first = p1.board[0]
    check('Пара: сама по собі без бонусу', first.atk(g) == 2 and first.maxhp == 2)
    safe(lambda: g.play(p1, p1.hand[-1], None))
    second = p1.board[1]
    check('Пара: друга така сама — обидві +1/+1', first.atk(g) == 3 and first.maxhp == 3 and second.atk(g) == 3 and second.maxhp == 3)
    g, p1, p2 = game()
    put(g, p2, dict(K['Гоблін-шкуродер']))
    p1.hand.append(dict(K['Гоблін-шкуродер'])); safe(lambda: g.play(p1, p1.hand[-1], None))
    check('Пара: ворожа така сама не рахується', p1.board[0].atk(g) == 2)
    g, p1, p2 = game()
    put(g, p1, vanilla(1, 1, 'Інша'))
    p1.hand.append(dict(K['Найманий арбалетник'])); safe(lambda: g.play(p1, p1.hand[-1], None))
    p1.hand.append(dict(K['Найманий арбалетник'])); safe(lambda: g.play(p1, p1.hand[-1], None))
    check('Пара: Найманий арбалетник теж', [m.atk(g) for m in p1.board if m.name == 'Найманий арбалетник'] == [3, 3])


def t_classic_variant():
    """Класичні карти (variants.py): у гравця з classic — Броня 2/2/3/2/2 і Заклепки +2, в інших — збалансовані."""
    import variants as V
    check('classic: зараз нікого в списку', not V.is_classic('tg550714485') and not V.is_classic('tg1'))
    deck = ['Н2-02', 'Н2-03', 'Н2-06', 'Н2-13', 'НР-03', 'Н2-11'] * 5
    m = GC.Match(['A', 'B'], ['Аурелія', 'Мортесса'], [list(deck), list(deck)], seed=3, classic=(True, False))
    ps = list(m.g.p)
    a = next(p for p in ps if p.classic); b = next(p for p in ps if not p.classic)
    arm = lambda p: sorted({(c['id'], c.get('armor', 0)) for c in p.deck + p.hand if c.get('armor')})
    check('classic: у класичного гравця старі значення',
          dict(arm(a)) == {'Н2-02': 2, 'Н2-03': 2, 'Н2-06': 3, 'Н2-13': 2, 'НР-03': 2}, str(arm(a)))
    check('classic: у звичайного — збалансовані', dict(arm(b)) == {'Н2-02': 1, 'Н2-03': 1, 'Н2-06': 2, 'Н2-13': 1, 'НР-03': 1}, str(arm(b)))
    check('classic: базові карти не змінено', GC.BYID['Н2-02']['armor'] == 1 and GC.BYID['Н2-06']['armor'] == 2)
    g, x, y = game()
    t = put(g, x, vanilla(1, 5)); x.mana = 10
    V.CARDS['Н2-11']['spell'](g, x)
    check('classic: Нові заклепки дають +2 Броні', t.armor == 2, str(t.armor))
    g, x, y = game()
    t = put(g, x, vanilla(1, 5))
    GC.BYID['Н2-11']['spell'](g, x)
    check('balanced: Нові заклепки дають +1 Броні', t.armor == 1, str(t.armor))


def t_test_hp_bonus():
    """Тест «більше здоров'я»: з hp_bonus=1 у обох гравців істоти мають +1 здоров'я, інші карти й база — без змін."""
    import variants as V
    check('hp_bonus: тест завершено, нікому не діє', V.hp_bonus(['tg8959369026', 'tg550714485']) == 0)
    check('+1 здоров\'я вписано в карти: Заводний солдат 2/4', GC.BYID['Н2-02']['hp'] == 4 and C.TOKENS['Кістяк']['hp'] == 1)
    check('hp_bonus: чужим гравцям — 0', V.hp_bonus(['tg1', 'tg2']) == 0)
    deck = ['Н2-02', 'С2-09'] * 15
    m = GC.Match(['A', 'B'], ['Аурелія', 'Мортесса'], [list(deck), list(deck)], seed=3, hp_bonus=1)
    for p in m.g.p:
        cr = [c for c in p.deck + p.hand if c['id'] == 'Н2-02']
        check('hp_bonus: істота +1', all(c['hp'] == GC.BYID['Н2-02']['hp'] + 1 for c in cr), str([c['hp'] for c in cr][:3]))
    check('hp_bonus: базова карта не змінена', GC.BYID['Н2-02']['hp'] == 4)
    p = m.g.active
    v = m.view(p.seat)['me']['hand']
    cv = [c for c in v if c['id'] == 'Н2-02']
    check('hp_bonus: у руці видно нове й базове здоров\'я', all(c['hp'] == 5 and c['base_hp'] == 4 for c in cv), str(cv[:1]))


def t_trap_hidden():
    """Викладену пастку суперник не бачить: у його журналі «X ставить пастку», у власника — назва карти."""
    from i18n import runtime as R
    m = GC.Match(['A', 'B'], ['Селестор', 'Ферон'], [['С2-09'] * 30, ['С2-09'] * 30], seed=5)
    g = m.g
    p = g.active
    c = dict(GC.BYID['С2-09']); p.hand.append(c); p.mana = 10
    g.play(p, c, None)
    mine, theirs = m.view(p.seat)['log'], m.view(1 - p.seat)['log']
    check('пастка: власник бачить назву', any('Руна варти' in l for l in mine), str(mine[-3:]))
    check('пастка: суперник не бачить назву', not any('Руна варти' in l for l in theirs), str(theirs[-3:]))
    check('пастка: суперник бачить «ставить пастку»', any(l.strip() == f'{p.name} ставить пастку (1)' for l in theirs), str(theirs[-3:]))
    check('пастка: переклад EN', R.log_line('en', f'  {p.name} ставить пастку (1)') == f'  {p.name} sets a trap (1)')


def t_hammer_armor():
    g, a, b = game()
    t = put(g, a, vanilla(1, 5))
    B['Н2-10']['after_hero_attack'](g, a, None)
    check('Молот майстра горна: +1 Броні дружній істоті', t.armor_bonus == 1, str(t.armor_bonus))
    g, a, b = game()
    safe(lambda: B['Н2-10']['after_hero_attack'](g, a, None))
    check('Молот майстра горна: без істот не падає', True)


def t_foresee_choice():
    """Онлайн: Передбачення дає людині вибір; поки не обрано — інші дії заборонені; кінець ходу обирає сам."""
    m = GC.Match(['A', 'B'], ['Селестор', 'Мортесса'], [GC.deck_cards(['С1', 'С2'])[:30], GC.deck_cards(['М1', 'М2'])[:30]], seed=5)
    m.mulligan(0, []); m.mulligan(1, [])
    s = m.active_seat(); p = m.P(s)
    p.max_mana = p.mana = 10
    p.hand.append(dict(next(c for c in GC.BYID.values() if c['name'] == 'Зоряна мапа')))
    top = [c['id'] for c in p.deck[-4:]][::-1]
    hn, dn = len(p.hand), len(p.deck)
    m.play(s, len(p.hand) - 1)
    v = m.view(s)['me']
    check('Передбачення: показує 4 верхні карти', v['foresee'] and [c['id'] for c in v['foresee']] == top, str(v.get('foresee')))
    check('Передбачення: суперник не бачить вибору', 'foresee' not in m.view(1 - s)['opp'])
    try:
        m.iskra(s); blocked = False
    except ValueError:
        blocked = True
    check('Передбачення: поки не обрано — дії заборонені', blocked)
    pick = v['foresee'][2]['id']
    m.foresee_pick(s, 2)
    check('Передбачення: обрана карта в руці', p.hand[-1]['id'] == pick and len(p.hand) == hn, str(len(p.hand)))
    check('Передбачення: решта під низом колоди', len(p.deck) == dn - 1 and sorted(c['id'] for c in p.deck[:3]) == sorted(top[:2] + top[3:]))
    check('Передбачення: вибір закрито', m.view(s)['me']['foresee'] is None)
    # автовибір при кінці ходу
    p.hand.append(dict(next(c for c in GC.BYID.values() if c['name'] == 'Зоряна мапа'))); p.mana = 10
    m.play(s, len(p.hand) - 1)
    m.end_turn(s)
    check('Передбачення: кінець ходу обирає автоматично', not getattr(p, 'foresee_cur', None) and m.active_seat() == 1 - s)


def t_feron_regen():
    import rares
    RR = {c['id']: c for c in rares.RARES}
    g, a, b = game()
    h = put(g, a, RR['ФЗ-27']); h.dmg = 2
    g.end_turn(a)
    check('Лісовий їжак: Регенерація 1 наприкінці ходу', h.dmg == 1, str(h.dmg))
    g, a, b = game()
    x = put(g, a, vanilla(1, 5)); x.dmg = 3
    a.hand.append(dict(RR['ФР-15'])); safe(lambda: g.play(a, a.hand[-1], None))
    check('Ведмідь живого кореня: Клич лікує інших на 2', x.dmg == 1, str(x.dmg))
    g, a, b = game()
    x = put(g, a, vanilla(1, 5))
    a.hand.append(dict(RR['ФЛ-07'])); safe(lambda: g.play(a, a.hand[-1], None))
    hy = [m for m in a.board if m.name == 'Гідра праліса'][0]
    check('Гідра праліса: інші отримують Зростання 1', x.atk(g) == 2 and x.maxhp == 6 and hy.atk(g) == 6, f'{x.atk(g)}/{x.maxhp}')
    hy.dmg = 6; g.end_turn(a)
    check('Гідра праліса: Регенерація 4', hy.dmg == 2, str(hy.dmg))


def t_purify():
    import rares
    RR = {c['id']: c for c in rares.RARES}
    c = RR['НР-08']
    g, a, b = game()
    m = put(g, a, vanilla(2, 5, kws=('Вампіризм',)))
    g.silence(m); m.burn = 2; m.bleed = True; m.dmg = 3
    check('Очисне світло: можна зіграти на прокляту істоту', c['can'](g, a))
    c['spell'](g, a)
    check('Очисне світло: Прокляття знято, вміння повернулись', not m.silenced and m.has('Вампіризм'))
    check('Очисне світло: Опік і Кровотеча зняті, Зцілення 2', m.burn == 0 and not m.bleed and m.dmg == 1, f'{m.burn} {m.bleed} {m.dmg}')
    g, a, b = game()
    put(g, a, vanilla(2, 5))
    check('Очисне світло: без поганих станів ШІ не грає', not c['can'](g, a))


def t_ten_mana_legends():
    """Легендарні карти на 10 мани і карта за друзів."""
    import rares as R
    by = {c['name']: c for c in R.RARES}
    # Світанок Вічності
    g, a, b = game(); x = put(g, a, vanilla(2, 2)); a.hp = 5
    m = put(g, a, by['Світанок Вічності']); by['Світанок Вічності']['bc'](g, a, m)
    check('Світанок: Щит і +2 здоров\'я іншим', x.shield and x.maxhp == 4, f'{x.shield} {x.maxhp}')
    check('Світанок: Зцілення 10 богові', a.hp == min(E.HERO_HP, 15), str(a.hp))
    # Мортесса: 3 найсильніші з Склепу з 1 здоров'ям
    g, a, b = game()
    for i, (at, hp, cost) in enumerate([(1, 1, 1), (5, 5, 5), (4, 4, 4), (3, 3, 3), (6, 6, 6)]):
        a.grave.append(vanilla(at, hp, f'Мрець{i}', cost=cost))
    a.grave.append(dict(id='S', name='Закляття', type='spell', cost=9))
    m = put(g, a, by['Мортесса, Повелителька Склепу']); by['Мортесса, Повелителька Склепу']['bc'](g, a, m)
    back = [x for x in a.board if x is not m]
    check('Мортесса: повернулись 3 найсильніші', sorted(x.base_atk for x in back) == [4, 5, 6], str([x.base_atk for x in back]))
    check('Мортесса: з 1 здоров\'ям', all(x.hp == 1 for x in back), str([x.hp for x in back]))
    check('Мортесса: вони зникли зі Склепу', len(a.grave) == 3, str(len(a.grave)))
    g, a, b = game()
    m = put(g, a, by['Мортесса, Повелителька Склепу']); safe(lambda: by['Мортесса, Повелителька Склепу']['bc'](g, a, m))
    check('Мортесса: порожній Склеп — без помилок', len(a.board) == 1)
    # Серце Дикої Пущі
    g, a, b = game(); w = put(g, a, vanilla(2, 2, sub='Звір'), ready=False); h = put(g, a, vanilla(2, 2), ready=False)
    m = put(g, a, by['Серце Дикої Пущі']); by['Серце Дикої Пущі']['bc'](g, a, m)
    check('Серце Пущі: Звір +3/+3 і Наскок', w.atk(g) == 5 and w.maxhp == 5 and w.has('Наскок') and not w.exhausted)
    check('Серце Пущі: не-Звір без змін', h.atk(g) == 2 and h.maxhp == 2)
    # Ціна Цілого Світу
    g, a, b = game(); big = put(g, b, vanilla(6, 6)); s1 = put(g, b, vanilla(1, 1))
    m = put(g, a, by['Ціна Цілого Світу']); by['Ціна Цілого Світу']['bc'](g, a, m)
    check('Ціна Світу: найсильніша ворожа — у вас', big.owner is a and big in a.board)
    check('Ціна Світу: решта — Борг 2', s1.debt == 2 and s1.owner is b, f'{s1.debt}')
    # Зупинене Небо: онлайн — ще один хід того самого гравця
    deck = ['С2-09'] * 30
    mt = GC.Match(['A', 'B'], ['Селестор', 'Ферон'], [list(deck), list(deck)], seed=5)
    mt.mulligan(0, []); mt.mulligan(1, [])
    s = mt.active_seat(); p = mt.P(s); p.max_mana = p.mana = 10
    p.hand.append(dict(by['Зупинене Небо']))
    mt.play(s, len(p.hand) - 1)
    if p.foresee_q if hasattr(p, 'foresee_q') else False:
        mt._foresee_auto(p)
    mt.end_turn(s)
    check('Зупинене Небо: знову ваш хід', mt.active_seat() == s, str(mt.active_seat()))
    mt.end_turn(s)
    check('Зупинене Небо: потім хід суперника', mt.active_seat() == 1 - s)
    # Знаменосець Союзу — лише за друзів
    nb = by['Знаменосець Союзу']
    check('Знаменосець: ref_only, нейтральний', nb.get('ref_only') and nb['god'] == R.NEU)
    g, a, b = game(); x = put(g, a, vanilla(1, 1)); m = put(g, a, nb); nb['bc'](g, a, m)
    check('Знаменосець: +1/+1 іншим', x.atk(g) == 2 and x.maxhp == 2 and m.atk(g) == 3)


def t_fire_elementals_draw():
    """Вогняні Елементалі: Сильф вітрів — Передбачення 2, Ланцюг блискавиць — +1 карта."""
    g, a, b = game(); put(g, b, vanilla(1, 5)); put(g, b, vanilla(1, 5))
    hn = len(a.hand); B['С3-10']['spell'](g, a)
    check('Ланцюг блискавиць: +1 карта', len(a.hand) == hn + 1, f'{hn} -> {len(a.hand)}')
    g, a, b = game(); hn, dn = len(a.hand), len(a.deck)
    m = put(g, a, B['С3-02']); B['С3-02']['bc'](g, a, m)
    check('Сильф вітрів: Передбачення 2 (1 карта в руку)', len(a.hand) == hn + 1 and len(a.deck) == dn - 1, f'{len(a.hand)} {len(a.deck)}')


def t_kaliksar_rewards():
    """Каліксар: звичайні й рідкісні нагороди."""
    import rares as R
    by = {c['name']: c for c in R.RARES}
    g, a, b = game(); e = put(g, b, vanilla(3, 3)); m = put(g, a, by['Дрібний позикодавець'])
    by['Дрібний позикодавець']['dr'](g, a, m)
    check('Дрібний позикодавець: Борг 1 при смерті', e.debt == 1)
    g, a, b = game(); hn = len(a.hand); m = put(g, a, by['Нотаріус гільдії']); by['Нотаріус гільдії']['bc'](g, a, m)
    check('Нотаріус: без боржників — без карти', len(a.hand) == hn)
    e = put(g, b, vanilla(2, 2)); e.debt = 1; by['Нотаріус гільдії']['bc'](g, a, m)
    check('Нотаріус: є боржник — +1 карта', len(a.hand) == hn + 1)
    g, a, b = game(); m = put(g, a, by['Найманий мечник']); by['Найманий мечник']['bc'](g, a, m)
    check('Найманий мечник: кличе Найманця', len(a.board) == 2 and a.board[1].name == 'Найманець')
    g, a, b = game(); x, y, z = put(g, b, vanilla(1, 1)), put(g, b, vanilla(3, 3)), put(g, b, vanilla(5, 5))
    by['Розписка']['spell'](g, a)
    check('Розписка: Борг 1 істотам з Атакою ≤3', x.debt == 1 and y.debt == 1 and z.debt == 0)
    g, a, b = game(); w, s_ = put(g, b, vanilla(1, 1)), put(g, b, vanilla(5, 5)); m = put(g, a, by['Казначей угод'])
    by['Казначей угод']['eot'](g, a, m)
    check('Казначей угод: Борг найслабшій', w.debt == 1 and s_.debt == 0)
    g, a, b = game(); lo, hi = put(g, b, vanilla(3, 3)), put(g, b, vanilla(6, 6)); m = put(g, a, by['Аукціоніст'])
    by['Аукціоніст']['bc'](g, a, m)
    check('Аукціоніст: забирає істоту з Атакою ≤3', lo.owner is a and hi.owner is b)
    g, a, b = game(); d1, d2 = put(g, b, vanilla(4, 4)), put(g, b, vanilla(2, 2)); d1.debt = 2; d2.debt = 1; hn = len(a.hand)
    by['Боргова яма']['spell'](g, a); g.cleanup()
    check('Боргова яма: знищує з Боргом 2+, +1 карта', d1.dead and not d2.dead and len(a.hand) == hn + 1)


def t_give_regen():
    import rares
    RR = {c['id']: c for c in rares.RARES}
    keeper, weaver = RR['АР-15'], RR['МР-14']
    check('Хранителька: 3 мана, Людина', keeper['cost'] == 3 and keeper['god'] == 'Аурелія')
    check('Плетільниця: 4 мана, Нежить', weaver['cost'] == 4 and weaver['god'] == 'Мортесса')
    g, a, b = game()
    m = put(g, a, vanilla(3, 6))
    k = put(g, a, keeper)
    keeper['bc'](g, a, k)
    check('Хранителька: інша істота отримує Регенерацію 2', m.regen == 2 and k.regen == 0, f'{m.regen} {k.regen}')
    m.dmg = 3
    g.end_turn(a)
    check('Надана Регенерація лікує наприкінці ходу', m.dmg == 1, str(m.dmg))
    g.silence(m)
    check('Прокляття знімає надану Регенерацію', m.regen == 0 and m.regen_bonus == 0)
    g, a, b = game()
    m1 = put(g, a, vanilla(1, 4)); m2 = put(g, a, vanilla(2, 4))
    e = put(g, b, vanilla(2, 4))
    w = put(g, a, weaver)
    weaver['bc'](g, a, w)
    check('Плетільниця: усі інші ваші — Регенерація 1', m1.regen == 1 and m2.regen == 1 and w.regen == 0 and e.regen == 0)
    import rares as _r
    hed = put(g, a, RR['ФЗ-27'])
    g.give_regen(hed, 1)
    check('Надана додається до власної (Їжак 1+1)', hed.regen == 2, str(hed.regen))

for n, f in list(globals().items()):
    if n.startswith('t_') and callable(f):
        run(n, f)

ok = sum(1 for r in RES if r[1])
for name, good, d in RES:
    print(('OK   ' if good else 'FAIL ') + name + (('  — ' + d) if (d and not good) else ''))
print(f'\nПройдено {ok} з {len(RES)}')
