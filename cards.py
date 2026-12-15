# -*- coding: utf-8 -*-
"""Усі карти гри + їхні ефекти для симулятора."""
from engine import Player, Minion, BOARD_MAX

GODS = {
    'Аурелія':   {'title': 'Владарка Світанку', 'domain': 'Світло / Захист',
               'power': 'Вартовий світанку', 'power_cost': 2,
               'power_text': 'Покличте жетон Вартовий 1/3 з Охоронцем.'},
    'Мортесса': {'title': 'Королева Зими', 'domain': 'Смерть / Некромантія',
               'power': 'Жнива душ', 'power_cost': 2,
               'power_text': 'Ваш бог отримує 1 пошкодження. Візьміть 1 карту.'},
    'Ферон': {'title': 'Владика Звірів', 'domain': 'Природа / Звірі',
               'power': 'Дикий поклик', 'power_cost': 1,
               'power_text': 'Дружня істота отримує Зростання 1.'},
    'Селестор':  {'title': 'Ткач Зірок', 'domain': 'Магія / Контроль',
               'power': 'Зоряна іскра', 'power_cost': 3,
               'power_text': 'Завдайте 1 пошкодження будь-якій цілі.'},
    'Каліксар':  {'title': 'Пан Угод', 'domain': 'Золото / Угоди',
               'power': 'Пропозиція', 'power_cost': 3,
               'power_text': 'Дайте ворожій істоті Борг 1.'},
}

PACKS = {
    'А1': ('Аурелія', 'Небесна Варта', 'Охоронці та Щити'),
    'А2': ('Аурелія', 'Священне Полум\'я', 'Лікування, що б\'є'),
    'А3': ('Аурелія', 'Орден Сонця', 'Щити й посилення'),
    'М1': ('Мортесса', 'Кістяний Легіон', 'Кістяки та Передсмертні хрипи'),
    'М2': ('Мортесса', 'Чорна Кров', 'Смертоносність, Вампіризм, ціна кров\'ю'),
    'М3': ('Мортесса', 'Жертовний Вівтар', 'Жертвування власних істот'),
    'Ф1': ('Ферон', 'Вовча Зграя', 'Швидкий натиск, Зграя'),
    'Ф2': ('Ферон', 'Древній Гай', 'Зростання та великі звірі'),
    'Ф3': ('Ферон', 'Лісова Буря', 'Стихійні духи та громи'),
    'С1': ('Селестор', 'Зоряне Сховище', 'Закляття та Чари'),
    'С2': ('Селестор', 'Дзеркальна Вежа', 'Пастки та контроль'),
    'С3': ('Селестор', 'Вогняні Елементалі', 'Елементалі та полум\'я'),
    'К1': ('Каліксар', 'Золоті Векселі', 'Борг: ворожі істоти переходять до вас'),
    'К2': ('Каліксар', 'Найманий Легіон', 'Найм ворожих істот на один хід'),
    'К3': ('Каліксар', 'Маски й Змови', 'Обмін, зрада й пастки'),
    'Н1': ('Нейтральні', 'Найманці', 'Дешеві бійці й натиск'),
    'Н2': ('Нейтральні', 'Механізми', 'Конструкти, захист і зброя'),
    'Н3': ('Нейтральні', 'Мандрівні Маги', 'Загальні закляття й лікування'),
    'Н4': ('Нейтральні', 'Чудовиська', 'Великі істоти пізньої гри'),
}

# ======================= ШІ-хелпери вибору цілей =======================

def enemies(g, p):
    return [m for m in p.opp.board if not m.dead]


def friends(g, p, exclude=None):
    return [m for m in p.board if not m.dead and m is not exclude]


def killable(m, n):
    return (not m.shield) and m.hp <= n


def best_kill(g, p, n, pred=lambda m: True):
    c = [m for m in enemies(g, p) if pred(m) and killable(m, n)]
    return max(c, key=lambda m: m.value(g)) if c else None


def biggest_enemy(g, p, pred=lambda m: True):
    c = [m for m in enemies(g, p) if pred(m)]
    return max(c, key=lambda m: m.value(g)) if c else None


def foresee(n):
    """Передбачення N: подивіться N верхніх карт, одну візьміть у руку, решту — під низ колоди."""
    def f(g, p, *a):
        if getattr(g, 'human', False) and g.active is p:     # онлайн, грає людина: вибір робить гравець (Match.foresee_pick)
            p.foresee_q = getattr(p, 'foresee_q', []) + [n]
            return
        top = p.deck[-n:]
        if not top:
            return
        del p.deck[-len(top):]
        ok = [x for x in top if x['cost'] <= p.max_mana + 1]
        pick = max(ok, key=lambda x: x['cost']) if ok else min(top, key=lambda x: x['cost'])
        top.remove(pick); p.hand.append(pick)
        for x in top:
            p.deck.insert(0, x)
    return f


def best_friend(g, p, exclude=None, pred=lambda m: True):
    c = [m for m in friends(g, p, exclude) if pred(m)]
    return max(c, key=lambda m: m.value(g)) if c else None


def worst_friend(g, p, exclude=None):
    c = friends(g, p, exclude)
    return min(c, key=lambda m: (not m.token, m.value(g))) if c else None


def dmg_any(g, p, n, spell=True):
    """Пошкодження будь-якій цілі: летал → обличчя, інакше найкраще вбивство, інакше обличчя."""
    sp = p.spellpower() if spell else 0
    n += sp
    if p.opp.hp <= n:
        g.damage(p, p.opp, n, spell=spell)
        return
    t = best_kill(g, p, n)
    sh = [m for m in enemies(g, p) if m.shield and m.value(g) >= 6]
    if t and t.value(g) >= 3:
        g.damage(p, t, n, spell=spell)
    elif sh and n <= 2:
        g.damage(p, max(sh, key=lambda m: m.value(g)), n, spell=spell)
    else:
        g.damage(p, p.opp, n, spell=spell)


def dmg_minion(g, p, n, spell=True):
    n += p.spellpower() if spell else 0
    t = best_kill(g, p, n) or biggest_enemy(g, p)
    if t:
        g.damage(p, t, n, spell=spell)


def aoe_enemy(g, p, n, spell=True):
    n += p.spellpower() if spell else 0
    for m in enemies(g, p):
        g.damage(p, m, n, spell=spell)


def aoe_others(g, p, src, n):
    for m in [x for pl in g.p for x in pl.board if x is not src and not x.dead]:
        g.damage(p, m, n)


def heal_hero(n):
    return lambda g, p, m=None: g.heal(p, n)


def summon_n(tok, n, extra=()):
    def f(g, p, m=None):
        for _ in range(n):
            g.summon(p, TOKENS[tok], token=True, extra_kws=extra)
    return f


def sacrifice(g, p, exclude=None):
    m = worst_friend(g, p, exclude)
    if m:
        g.log(f"  жертва: {m.name}")
        m.dead = True
        return m
    return None


def absorb_bc(g, p, m):
    """Поглинання: людина обирає жертву сама (g.pick); ШІ поглинає лише жетон чи слабку істоту."""
    t = worst_friend(g, p, m)
    if t is None:
        return
    if getattr(g, 'human', False):
        if not getattr(g, 'pick_used', False):
            return
    elif not (t.token or t.value(g) <= 3):
        return
    g.absorb(m, t)


def adj_shield(g, p, m):
    for x in g.neighbors(m):
        g.give_shield(x)


def adj_grow(g, p, m):
    for x in g.neighbors(m):
        g.grow(x, 1)


def useful_kill(g, p, n):
    return best_kill(g, p, n + p.spellpower()) is not None


# ======================= Жетони =======================
TOKENS = {
    'Вартовий': dict(id='Т1', name='Вартовий', god='Аурелія', type='creature', sub='Людина', cost=0, atk=1, hp=3,
                     kws=('Охоронець',), text='Охоронець'),
    'Кістяк': dict(id='Т2', name='Кістяк', god='Мортесса', type='creature', sub='Нежить', cost=0, atk=1, hp=1,
                   text=''),
    'Вовченя': dict(id='Т3', name='Вовченя', god='Ферон', type='creature', sub='Звір', cost=0, atk=1, hp=1,
                    text=''),
    'Жаба': dict(id='Т4', name='Зачарована жаба', god='Селестор', type='creature', sub='', cost=0, atk=1, hp=1,
                 text=''),
    'Найманець': dict(id='Т5', name='Найманець', god='Каліксар', type='creature', sub='Людина', cost=0, atk=2, hp=1,
                      kws=('Наскок',), text='Наскок'),
}

# ======================= Карти =======================
# Кожен запис: pack, n(копій), name, type, sub, cost, atk, hp, kws, text, +ефекти
C = []


def card(pack, n, name, type_, cost, atk=0, hp=0, kws=(), text='', sub='', **fx):
    C.append(dict(pack=pack, n=n, name=name, type=type_, cost=cost, atk=atk, hp=hp, kws=tuple(kws),
                  text=text, sub=sub, **fx))


# ---------------- ЯСНА 1: Небесна Варта ----------------
card('А1', 2, 'Послушниця Солмару', 'creature', 1, 1, 2, ['Охоронець'], 'Охоронець', 'Людина')
card('А1', 2, 'Щитоносець Зорі', 'creature', 2, 2, 2, ['Щит'], 'Щит. Пара: якщо у вас уже є така сама істота — обидві отримують Зростання 1.', 'Людина', pair=True)
card('А1', 1, 'Вартовий Сяйної брами', 'creature', 3, 2, 5, ['Охоронець'],
     'Охоронець. Наказ (3): дайте дружній істоті Щит.', 'Людина', order_n=3, order_kind='friend',
     order=lambda g, p, m: g.give_shield(best_friend(g, p, pred=lambda x: not x.shield)))
card('А1', 1, 'Лучник Ранкової вежі', 'creature', 2, 2, 2, [], 'Клич: Зцілення 2 вашому богові.', 'Людина',
     bc=heal_hero(2))
card('А1', 1, 'Грифон золотого пера', 'creature', 4, 3, 2, ['Щит', 'Наскок'], 'Щит. Наскок.', 'Звір')
card('А1', 1, 'Паладин Сяйного щита', 'creature', 5, 4, 4, ['Охоронець', 'Щит'], 'Охоронець. Щит.', 'Ангел')
card('А1', 1, 'Архангел Першого променя', 'creature', 6, 6, 6, ['Охоронець'],
     'Охоронець. Клич: усі інші ваші істоти отримують Щит.', 'Ангел',
     bc=lambda g, p, m: [g.give_shield(x) for x in friends(g, p, m)])
card('А1', 2, 'Благословення Солмару', 'spell', 1, text='Дайте дружній істоті Щит. Візьміть 1 карту.',
     spell=lambda g, p: (g.give_shield(best_friend(g, p, pred=lambda m: not m.shield)), g.draw(p)),
     can=lambda g, p: any(not m.shield for m in friends(g, p)))
card('А1', 1, 'Стіна сяйва', 'spell', 3, text='Покличте двох Вартових. Зцілення 3 вашому богові.',
     spell=lambda g, p: (summon_n('Вартовий', 2)(g, p), g.heal(p, 3)),
     can=lambda g, p: len(p.board) <= 4)
card('А1', 1, 'Вирок Зорі', 'spell', 4, text='Знищте ворожу істоту з Атакою 4 або більше.',
     spell=lambda g, p: g.destroy(biggest_enemy(g, p, lambda m: m.atk(g) >= 4)),
     can=lambda g, p: biggest_enemy(g, p, lambda m: m.atk(g) >= 4) is not None)
card('А1', 1, 'Булава присяжного', 'relic', 2, 2, 3, [],
     'Після атаки вашого бога: Зцілення 2 вашому богові.',
     after_hero_attack=lambda g, p, t: g.heal(p, 2))

# ---------------- ЯСНА 2: Священне Полум'я ----------------
card('А2', 2, 'Ревна неофітка', 'creature', 1, 2, 1, ['Щит'], 'Щит', 'Людина')
card('А2', 2, 'Жриця Священного вогню', 'creature', 2, 2, 3, [],
     'Щоразу, коли ваш бог відновлює здоров\'я, завдайте 1 пошкодження ворожому богові.', 'Людина',
     on_hero_heal=lambda g, p, m: g.damage(p, p.opp, 1, src=m))
card('А2', 2, 'Клинок Ранкової зорі', 'creature', 3, 3, 4, [], 'Клич: Зцілення 2 вашому богові.', 'Людина',
     bc=heal_hero(2))
card('А2', 1, 'Сонцегривий скакун', 'creature', 2, 2, 2, ['Наскок'], 'Наскок. Клич: Зцілення 2 вашому богові.',
     'Звір', bc=heal_hero(2))
card('А2', 1, 'Лицар Палаючого кола', 'creature', 4, 4, 3, ['Щит', 'Вампіризм'], 'Щит. Вампіризм.', 'Людина')
card('А2', 1, 'Верховна жриця Солмару', 'creature', 5, 4, 5, [],
     'Наприкінці вашого ходу: Зцілення 2 вашому богові та всім вашим істотам.', 'Людина',
     eot=lambda g, p, m: (g.heal(p, 2), [g.heal(x, 2) for x in friends(g, p)]))
card('А2', 1, 'Серафим відплати', 'creature', 6, 5, 5, ['Ривок', 'Вампіризм'], 'Ривок. Вампіризм.', 'Ангел')
card('А2', 2, 'Карний промінь', 'spell', 2, text='Завдайте 3 пошкодження будь-якій цілі. Зцілення 2 вашому богові.',
     spell=lambda g, p: (dmg_any(g, p, 3), g.heal(p, 2)))
card('А2', 1, 'Ранкова літанія', 'spell', 3, text='Зцілення 4 вашому богові. Візьміть 2 карти.',
     spell=lambda g, p: (g.heal(p, 4), g.draw(p, 2)), can=lambda g, p: len(p.hand) <= 7)
card('А2', 1, 'Спалах полудня', 'spell', 5,
     text='Завдайте 2 пошкодження всім ворожим істотам. Зцілення 4 вашому богові.',
     spell=lambda g, p: (aoe_enemy(g, p, 2), g.heal(p, 4)), can=lambda g, p: len(enemies(g, p)) >= 2)
card('А2', 1, 'Меч сонцестояння', 'relic', 3, 3, 2, ['Вампіризм'], 'Вампіризм.')

# ---------------- ЯСНА 3: Орден Сонця ----------------
card('А3', 2, 'Зброєносець Ордену', 'creature', 1, 1, 2, [], 'Сусідство. Клич: сусідні дружні істоти отримують Щит.', 'Людина',
     bc=adj_shield, adj=True)
card('А3', 2, 'Вершниця Золотої гриви', 'creature', 2, 2, 2, [],
     'Щоразу, коли дружня істота втрачає Щит: ця істота отримує Зростання 1.', 'Людина',
     on_shield_lost=lambda g, p, m, who: g.grow(m, 1))
card('А3', 1, 'Присяжний лицар', 'creature', 3, 3, 2, ['Щит'], 'Щит. Сусідство: сусідні дружні істоти мають +1 Атаки.', 'Людина',
     aura_adj_atk=1, adj=True)
card('А3', 1, 'Капітан Сяйної варти', 'creature', 4, 3, 4, [], 'Клич: усі інші ваші істоти отримують Зростання 1.',
     'Людина', bc=lambda g, p, m: [g.grow(x, 1) for x in friends(g, p, m)])
card('А3', 1, 'Глашатай небес', 'creature', 5, 4, 4, ['Щит'], 'Щит. Клич: дайте іншій дружній істоті Щит.', 'Ангел',
     bc=lambda g, p, m: g.give_shield(best_friend(g, p, m, lambda x: not x.shield)))
card('А3', 1, 'Великий магістр Ордену', 'creature', 6, 4, 5, ['Охоронець', 'Щит', 'Оберіг'], 'Охоронець. Щит. Оберіг.', 'Людина')
card('А3', 2, 'Обряд посвяти', 'spell', 2, text='Дружня істота отримує Зростання 1 і Щит.',
     spell=lambda g, p: (lambda m: (g.grow(m, 1), g.give_shield(m)))(best_friend(g, p)),
     can=lambda g, p: len(friends(g, p)) > 0)
card('А3', 1, 'Коло щитів', 'spell', 3, text='До трьох ваших істот отримують Щит.',
     spell=lambda g, p: [g.give_shield(x) for x in sorted(friends(g, p), key=lambda m: -m.value(g)) if not x.shield][:3],
     can=lambda g, p: sum(1 for m in friends(g, p) if not m.shield) >= 3)
card('А3', 1, 'Присуд світла', 'spell', 3, text='Завдайте 4 пошкодження істоті.',
     spell=lambda g, p: dmg_minion(g, p, 4), can=lambda g, p: useful_kill(g, p, 4))
card('А3', 1, 'Свята обітниця', 'spell', 1, text='Зцілення 2 будь-якій цілі. Візьміть 1 карту.',
     spell=lambda g, p: (g.heal(p, 2), g.draw(p)))
card('А3', 1, 'Спис присяги', 'relic', 3, 2, 2, [], 'Після атаки вашого бога: дайте дружній істоті Щит.',
     after_hero_attack=lambda g, p, t: g.give_shield(best_friend(g, p, pred=lambda m: not m.shield)))

# ---------------- МОРАНА 1: Кістяний Легіон ----------------
card('М1', 1, 'Падальний щур', 'creature', 1, 1, 1, [], 'Передсмертний хрип: покличте Кістяка.', 'Звір',
     dr=summon_n('Кістяк', 1))
card('М1', 2, 'Копач безіменних могил', 'creature', 2, 3, 3, [], 'Передсмертний хрип: візьміть 1 карту.', 'Людина',
     dr=lambda g, p, m: g.draw(p))
card('М1', 2, 'Страж Кістяної брами', 'creature', 3, 2, 4, ['Охоронець'],
     'Охоронець. Передсмертний хрип: покличте Кістяка.', 'Нежить', dr=summon_n('Кістяк', 1))
card('М1', 1, 'Плакальниця Морвену', 'creature', 3, 3, 3, [],
     'Передсмертний хрип: завдайте 2 пошкодження ворожій істоті й накладіть Гниль.', 'Дух',
     dr=lambda g, p, m: (lambda t: (g.damage(p, t, 2), g.add_rot(t)) if t else None)(best_kill(g, p, 2) or biggest_enemy(g, p)))
card('М1', 1, 'Некромант Морвену', 'creature', 4, 3, 5, [], 'Наприкінці вашого ходу: покличте Кістяка.', 'Людина',
     eot=summon_n('Кістяк', 1))
card('М1', 1, 'Голем із надгробків', 'creature', 5, 4, 6, [], 'Передсмертний хрип: покличте двох Кістяків.', 'Нежить',
     dr=summon_n('Кістяк', 2))
card('М1', 1, 'Кістяний вирм', 'creature', 7, 6, 6, [],
     'Клич: покличте Кістяка за кожну істоту у вашому Склепі (не більше 3).', 'Нежить',
     bc=lambda g, p, m: summon_n('Кістяк', min(3, sum(1 for c in p.grave if c['type'] == 'creature')))(g, p))
card('М1', 2, 'Дотик мерзлоти', 'spell', 1, text='Завдайте 1 пошкодження ворожій істоті й накладіть Гниль.',
     spell=lambda g, p: (lambda t: (g.damage(p, t, 1 + p.spellpower(), spell=True), g.add_rot(t)) if t else None)(
         biggest_enemy(g, p, lambda m: not m.rot_on) or biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('М1', 1, 'Поклик із могили', 'spell', 2, text='Поверніть до руки істоту з вашого Склепу.',
     spell=lambda g, p: (lambda cs: (p.grave.remove(cs[0]), p.hand.append(cs[0])) if cs else None)(
         sorted([c for c in p.grave if c['type'] == 'creature'], key=lambda c: -c['cost'])),
     can=lambda g, p: any(c['type'] == 'creature' and c['cost'] >= 3 for c in p.grave))
card('М1', 1, 'Легіон безіменних', 'spell', 3, text='Покличте трьох Кістяків.',
     spell=summon_n('Кістяк', 3), can=lambda g, p: len(p.board) <= 3)
card('М1', 1, 'Коса Останньої зими', 'relic', 3, 2, 3, [], 'Коли ваш бог знищує істоту: покличте Кістяка.',
     on_kill=lambda g, p: g.summon(p, TOKENS['Кістяк'], token=True))

# ---------------- МОРАНА 2: Чорна Кров ----------------
card('М2', 2, 'Павук чорної роси', 'creature', 1, 1, 2, ['Смертоносність'], 'Смертоносність', 'Звір')
card('М2', 2, 'Нічний кровопивця', 'creature', 2, 2, 3, ['Вампіризм'], 'Вампіризм', 'Нежить')
card('М2', 2, 'Відьма Багряної книги', 'creature', 3, 3, 2, [],
     'Клич: ваш бог отримує 2 пошкодження. Візьміть 2 карти.', 'Людина',
     bc=lambda g, p, m: (g.hit_hero(p, 2), g.draw(p, 2)))
card('М2', 1, 'Гадюка мертвих боліт', 'creature', 3, 2, 3, ['Смертоносність'], 'Смертоносність.', 'Звір')
card('М2', 1, 'Голодний граф', 'creature', 4, 4, 5, ['Вампіризм'],
     "Вампіризм. Поглинання: знищте дружню істоту — ця отримує її Атаку й здоров'я.", 'Нежить', bc=absorb_bc)
card('М2', 1, 'Багряний князь', 'creature', 6, 5, 6, ['Вампіризм'],
     'Вампіризм. Клич: завдайте 2 пошкодження всім іншим істотам.', 'Нежить',
     bc=lambda g, p, m: aoe_others(g, p, m, 2))
card('М2', 1, 'Угода на крові', 'spell', 0, text='Ваш бог отримує 5 пошкоджень. Отримайте 2 мани цього ходу.',
     spell=lambda g, p: (g.hit_hero(p, 5), setattr(p, 'mana', p.mana + 2)),
     can=lambda g, p: p.hp > 13 and any(c['cost'] == p.mana + 2 or c['cost'] == p.mana + 1
                                         for c in p.hand if c['name'] != 'Угода на крові'))
card('М2', 1, 'Сльоза гадюки', 'spell', 1, text='Дружня істота отримує Смертоносність і +1 Атаки до кінця ходу.',
     spell=lambda g, p: (lambda m: (m.kws.add('Смертоносність'), setattr(m, 'temp_atk', m.temp_atk + 1)) if m else None)(
         best_friend(g, p, pred=lambda m: m.can_attack() and not m.has('Смертоносність'))),
     can=lambda g, p: biggest_enemy(g, p) is not None and
     best_friend(g, p, pred=lambda m: m.can_attack() and not m.has('Смертоносність')) is not None
     and biggest_enemy(g, p).value(g) >= 6)
card('М2', 1, 'Колискова Мортесси', 'spell', 6, text='Знищте істоту.',
     spell=lambda g, p: g.destroy(biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None and biggest_enemy(g, p).value(g) >= 8)
card('М2', 1, 'Поцілунок вампіра', 'spell', 3,
     text='Завдайте 3 пошкодження будь-якій цілі. Зцілення 3 вашому богові.',
     spell=lambda g, p: (dmg_any(g, p, 3), g.heal(p, 3)))
card('М2', 1, 'Кинджал отруйника', 'relic', 2, 1, 2, ['Смертоносність'], 'Смертоносність.')

# ---------------- МОРАНА 3: Жертовний Вівтар ----------------
card('М3', 2, 'Покірний мрець', 'creature', 1, 1, 2, ['Відродження'], 'Відродження', 'Нежить')
card('М3', 2, 'Вівтарний жрець', 'creature', 2, 2, 3, [],
     'Щоразу, коли гине інша дружня істота: ця істота отримує Зростання 1.', 'Людина',
     on_friend_dies=lambda g, p, m, who: g.grow(m, 1))
card('М3', 2, 'Заблукана душа', 'creature', 2, 2, 1, ['Тінь'],
     'Тінь. Передсмертний хрип: завдайте 1 пошкодження всім ворожим істотам.', 'Дух',
     dr=lambda g, p, m: aoe_enemy(g, p, 1, spell=False))
card('М3', 2, 'Гуль-ненажера', 'creature', 3, 3, 4, [],
     "Поглинання: знищте дружню істоту — ця отримує її Атаку й здоров'я.", 'Нежить', bc=absorb_bc)
card('М3', 1, 'Демон тисячі душ', 'creature', 5, 5, 5, [],
     'Клич: можете пожертвувати іншу дружню істоту. Якщо так — завдайте 4 пошкодження будь-якій цілі.', 'Демон',
     bc=lambda g, p, m: dmg_any(g, p, 4, spell=False) if sacrifice(g, p, m) else None)
card('М3', 1, 'Кістяний колос', 'creature', 6, 5, 6, ['Охоронець'],
     'Охоронець. Передсмертний хрип: покличте двох Кістяків.', 'Нежить', dr=summon_n('Кістяк', 2))
card('М3', 2, 'Чорна пожертва', 'spell', 1, text='Пожертвуйте дружню істоту. Візьміть 2 карти.',
     spell=lambda g, p: (sacrifice(g, p), g.draw(p, 2)),
     can=lambda g, p: worst_friend(g, p) is not None and (worst_friend(g, p).token or
                                                          worst_friend(g, p).value(g) <= 3) and len(p.hand) <= 7)
card('М3', 1, 'Пітьма Морвену', 'spell', 3, text='Пожертвуйте дружню істоту. Знищте ворожу істоту.',
     spell=lambda g, p: (sacrifice(g, p), g.destroy(biggest_enemy(g, p))),
     can=lambda g, p: worst_friend(g, p) is not None and biggest_enemy(g, p) is not None
     and biggest_enemy(g, p).value(g) >= worst_friend(g, p).value(g) + 4)
card('М3', 1, 'Обряд повстання', 'spell', 5,
     text='Покличте з вашого Склепу істоту вартістю 5 або менше.',
     spell=lambda g, p: (lambda cs: (p.grave.remove(cs[0]), g.summon(p, cs[0])) if cs else None)(
         sorted([c for c in p.grave if c['type'] == 'creature' and c['cost'] <= 5], key=lambda c: -c['cost'])),
     can=lambda g, p: any(c['type'] == 'creature' and 3 <= c['cost'] <= 5 for c in p.grave) and len(p.board) < 6)
card('М3', 1, 'Серп вівтаря', 'relic', 2, 2, 2, ['Вампіризм'], 'Вампіризм.')

# ---------------- ВОВКУН 1: Вовча Зграя ----------------
card('Ф1', 2, 'Вивідач Сірої зграї', 'creature', 1, 1, 1, [], 'Сусідство: сусідні дружні істоти мають +1 Атаки.', 'Звір',
     aura_adj_atk=1, adj=True)
card('Ф1', 2, 'Мисливиця з Вовчого яру', 'creature', 2, 2, 3, [], 'Клич: покличте Вовченя.', 'Людина',
     bc=summon_n('Вовченя', 1))
card('Ф1', 2, 'Шрамований ватажок', 'creature', 3, 3, 4, [], 'Зграя: +1 Атаки.', 'Звір', pack_bonus=1)
card('Ф1', 1, 'Буйний тур', 'creature', 4, 5, 3, ['Ривок'], 'Ривок', 'Звір')
card('Ф1', 1, 'Чорний вожак зграї', 'creature', 4, 3, 4, [], 'Ваші інші Звірі мають +1 Атаки.', 'Звір',
     aura_beast_atk=1)
card('Ф1', 1, 'Ведмідь зимової люті', 'creature', 5, 5, 5, ['Наскок'],
     'Наскок. Щоразу, коли ця істота завдає пошкодження істоті: накладіть на неї Кровотечу.', 'Звір',
     on_damage_minion=lambda g, p, m, t: g.add_bleed(t))
card('Ф1', 1, 'Перевертень повні', 'creature', 6, 6, 5, ['Ривок'], 'Ривок', 'Звір')
card('Ф1', 1, 'Виття повні', 'spell', 1, text='Ваші істоти отримують +1 Атаки до кінця ходу. Візьміть 1 карту.',
     spell=lambda g, p: ([setattr(m, 'temp_atk', m.temp_atk + 1) for m in friends(g, p)], g.draw(p)),
     can=lambda g, p: sum(1 for m in friends(g, p) if m.can_attack()) >= 2)
card('Ф1', 1, 'Загінне полювання', 'spell', 2,
     text='Дружній Звір завдає ворожій істоті пошкодження, рівне своїй Атаці (без відповіді). Накладіть на неї Кровотечу.',
     spell=lambda g, p: (lambda b: (lambda t: (g.damage(p, t, b.atk(g), src=b), g.add_bleed(t)))(best_kill(g, p, b.atk(g)) or biggest_enemy(g, p)))(
         best_friend(g, p, pred=lambda m: 'Звір' in m.card['sub'])),
     can=lambda g, p: (lambda b: b is not None and best_kill(g, p, b.atk(g)) is not None)(
         best_friend(g, p, pred=lambda m: 'Звір' in m.card['sub'])))
card('Ф1', 1, 'Скликання ікол', 'spell', 3, text='Покличте трьох Вовченят. Вони мають Наскок.',
     spell=summon_n('Вовченя', 3, ('Наскок',)), can=lambda g, p: len(p.board) <= 3)
card('Ф1', 1, 'Рукавиці перевертня', 'relic', 2, 2, 3, [], 'Після атаки вашого бога по істоті: накладіть на неї Кровотечу.',
     after_hero_attack=lambda g, p, t: g.add_bleed(t))

# ---------------- ВОВКУН 2: Древній Гай ----------------
card('Ф2', 2, 'Паросток праліса', 'creature', 2, 0, 2, [], 'Наприкінці вашого ходу: ця істота отримує Зростання 1.',
     'Дух', eot=lambda g, p, m: g.grow(m, 1))
card('Ф2', 1, 'Друїд Рогатого кола', 'creature', 2, 2, 2, [], 'Клич: інша дружня істота отримує Зростання 1.', 'Людина',
     bc=lambda g, p, m: g.grow(best_friend(g, p, m), 1))
card('Ф2', 1, 'Мохостраж', 'creature', 3, 2, 4, ['Охоронець', 'Шипи'], 'Охоронець. Шипи 1.', 'Дух', thorns=1)
card('Ф2', 2, 'Дух Старого гаю', 'creature', 4, 3, 4, [],
     'Наприкінці вашого ходу: інша дружня істота отримує Зростання 1.', 'Дух',
     eot=lambda g, p, m: g.grow(best_friend(g, p, m), 1))
card('Ф2', 1, 'Зубр праліса', 'creature', 5, 5, 5, ['Охоронець', 'Регенерація'], 'Охоронець. Регенерація 2.', 'Звір', regen=2)
card('Ф2', 1, 'Старійшина гаю', 'creature', 7, 6, 6, ['Охоронець'], 'Охоронець. Клич: Зцілення 3 вашому богові.',
     'Дух', bc=heal_hero(3))
card('Ф2', 1, 'Праматір ведмедів', 'creature', 8, 7, 7, ['Наскок'],
     'Наскок. Клич: усі інші ваші істоти отримують Зростання 1.', 'Звір',
     bc=lambda g, p, m: [g.grow(x, 1) for x in friends(g, p, m)])
card('Ф2', 2, 'Живиця праліса', 'spell', 1, text='Дружня істота отримує Зростання 1. Візьміть 1 карту.',
     spell=lambda g, p: (g.grow(best_friend(g, p), 1), g.draw(p)), can=lambda g, p: len(friends(g, p)) > 0)
card('Ф2', 1, 'Терновий полон', 'spell', 3, text='Знищте ворожу істоту з Атакою 3 або менше.',
     spell=lambda g, p: g.destroy(biggest_enemy(g, p, lambda m: m.atk(g) <= 3)),
     can=lambda g, p: biggest_enemy(g, p, lambda m: m.atk(g) <= 3) is not None and
     biggest_enemy(g, p, lambda m: m.atk(g) <= 3).value(g) >= 5)
card('Ф2', 1, 'Хода праліса', 'spell', 3, text='Отримайте 1 порожній кристал мани (назавжди). Візьміть 1 карту.',
     spell=lambda g, p: (setattr(p, 'max_mana', min(10, p.max_mana + 1)), g.draw(p)),
     can=lambda g, p: p.max_mana < 9)
card('Ф2', 1, 'Посох Живого кореня', 'relic', 3, 0, 3, [],
     'Не атакує. На початку вашого ходу: дружня істота отримує Зростання 1, Міцність −1.',
     sot=lambda g, p: (g.grow(best_friend(g, p), 1), p.relic.__setitem__('dur', p.relic['dur'] - 1))
     if friends(g, p) else None, no_attack=True)

# ---------------- ВОВКУН 3: Лісова Буря ----------------
card('Ф3', 2, 'Грозовий метелик', 'creature', 1, 1, 1, [], 'Клич: завдайте 1 пошкодження будь-якій цілі.', 'Дух',
     bc=lambda g, p, m: dmg_any(g, p, 1, spell=False))
card('Ф3', 2, 'Рись листопаду', 'creature', 2, 3, 2, ['Наскок'], 'Наскок', 'Звір')
card('Ф3', 2, 'Олень грозових рогів', 'creature', 3, 3, 4, [], 'Клич: Приспати ворожу істоту.', 'Звір',
     bc=lambda g, p, m: (lambda t: g.freeze(t) if t else None)(biggest_enemy(g, p)))
card('Ф3', 1, 'Шаман Грозового бубна', 'creature', 3, 2, 4, [], 'Чари +1', 'Людина', chars=1)
card('Ф3', 1, 'Тотем семи вітрів', 'creature', 2, 0, 4, ['Охоронець'],
     'Охоронець. Наприкінці вашого ходу: завдайте 1 пошкодження ворожому богові.', 'Тотем',
     eot=lambda g, p, m: g.damage(p, p.opp, 1, src=m))
card('Ф3', 1, 'Грозовий сокіл', 'creature', 4, 4, 4, ['Наскок'], 'Наскок. Клич: інший дружній Звір отримує Зростання 1.',
     'Звір', bc=lambda g, p, m: g.grow(best_friend(g, p, m, lambda x: 'Звір' in x.card['sub']), 1))
card('Ф3', 1, 'Хмарний орел', 'creature', 6, 5, 5, ['Наскок'],
     'Наскок. Клич: завдайте 2 пошкодження ворожій істоті.', 'Звір',
     bc=lambda g, p, m: dmg_minion(g, p, 2, spell=False))
card('Ф3', 2, 'Шквал', 'spell', 2, text='Завдайте 2 пошкодження двом різним ворожим істотам.',
     spell=lambda g, p: [g.damage(p, t, 2 + p.spellpower(), spell=True)
                         for t in sorted(enemies(g, p), key=lambda m: -m.value(g))[:2]],
     can=lambda g, p: len(enemies(g, p)) >= 2 or useful_kill(g, p, 2))
card('Ф3', 1, 'Гнів неба', 'spell', 4, text='Завдайте 5 пошкоджень істоті.',
     spell=lambda g, p: dmg_minion(g, p, 5), can=lambda g, p: useful_kill(g, p, 5) and
     best_kill(g, p, 5 + p.spellpower()).value(g) >= 6)
card('Ф3', 1, 'Око буревію', 'spell', 5, text='Завдайте 3 пошкодження всім ворожим істотам.',
     spell=lambda g, p: aoe_enemy(g, p, 3), can=lambda g, p: len(enemies(g, p)) >= 2)
card('Ф3', 1, 'Ріг Дикого гону', 'relic', 2, 0, 3, [],
     'Не атакує. Щоразу, коли ви розігруєте Звіра: він отримує Зростання 1, Міцність −1.',
     on_beast_play=lambda g, p, m: (g.grow(m, 1), p.relic.__setitem__('dur', p.relic['dur'] - 1)), no_attack=True)

# ---------------- ЗОРЯН 1: Зоряне Сховище ----------------
card('С1', 2, 'Учень Астральної вежі', 'creature', 1, 1, 3, [], 'Чари +1', 'Людина', chars=1)
card('С1', 2, 'Змій ефіру', 'creature', 2, 2, 3, [],
     'Щоразу, коли ви розігруєте закляття: ця істота отримує Зростання 1.', 'Дух',
     on_spell=lambda g, p, m: g.grow(m, 1))
card('С1', 1, 'Голем Вартової вежі', 'creature', 3, 2, 5, ['Охоронець', 'Оберіг'], 'Охоронець. Оберіг.', 'Конструкт')
card('С1', 1, 'Маг Срібних сфер', 'creature', 4, 3, 5, [], 'Клич: Передбачення 3.', 'Людина',
     bc=foresee(3))
card('С1', 1, 'Архімаг небосхилу', 'creature', 6, 5, 6, [], 'Чари +1. Клич: завдайте 3 пошкодження будь-якій цілі.',
     'Людина', chars=1, bc=lambda g, p, m: dmg_any(g, p, 3, spell=False))
card('С1', 1, 'Іскрова стріла', 'spell', 1, text='Завдайте 2 пошкодження будь-якій цілі.',
     spell=lambda g, p: dmg_any(g, p, 2))
card('С1', 2, 'Срібна блискавка', 'spell', 3, text='Завдайте 5 пошкоджень істоті.',
     spell=lambda g, p: dmg_minion(g, p, 5), can=lambda g, p: useful_kill(g, p, 5))
card('С1', 1, 'Таємне знання', 'spell', 2, text='Візьміть 2 карти.', spell=lambda g, p: g.draw(p, 2),
     can=lambda g, p: len(p.hand) <= 7)
card('С1', 1, 'Дощ падучих зір', 'spell', 3, text='Завдайте 2 пошкодження всім ворожим істотам.',
     spell=lambda g, p: aoe_enemy(g, p, 2), can=lambda g, p: len(enemies(g, p)) >= 2)
card('С1', 1, "Гнів сузір'я", 'spell', 5, text='Завдайте 6 пошкоджень істоті та 2 — ворожому богові.',
     spell=lambda g, p: (dmg_minion(g, p, 6), g.damage(p, p.opp, 2 + p.spellpower(), spell=True)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('С1', 1, 'Жезл звіздаря', 'relic', 1, 0, 3, [],
     'Не атакує. Ваші закляття коштують на 1 менше. Щоразу, коли ви розігруєте закляття: Міцність −1.',
     spell_discount=1, on_spell_dur=True, no_attack=True)

# ---------------- ЗОРЯН 2: Дзеркальна Вежа ----------------
card('С2', 2, 'Дзеркальний вартовий', 'creature', 2, 2, 4, ['Охоронець'], 'Охоронець. Наказ (3): Приспати ворожу істоту.',
     'Конструкт', order_n=3, order_kind='enemy', order=lambda g, p, m: g.freeze(biggest_enemy(g, p)))
card('С2', 2, 'Ткаля снів', 'creature', 2, 2, 3, [], 'Клич: Приспати ворожу істоту.', 'Людина',
     bc=lambda g, p, m: (lambda t: g.freeze(t) if t else None)(biggest_enemy(g, p)))
card('С2', 1, 'Рунописець', 'creature', 3, 3, 4, [], 'Щоразу, коли спрацьовує ваша Пастка: візьміть 1 карту.',
     'Людина', on_trap=lambda g, p, m: g.draw(p))
card('С2', 1, 'Сестра мовчання', 'creature', 3, 3, 4, [], 'Клич: Прокляти істоту.', 'Дух',
     bc=lambda g, p, m: (lambda t: g.silence(t) if t else None)(
         biggest_enemy(g, p, lambda x: x.shield or x.has('Охоронець') or x.fx('eot') or x.counters >= 2
                       or x.fx('aura_beast_atk') or x.fx('chars'))))
card('С2', 1, 'Провидиця Срібного ока', 'creature', 5, 4, 5, [], 'Клич: візьміть 2 карти.', 'Людина',
     bc=lambda g, p, m: g.draw(p, 2))
card('С2', 1, 'Дзеркальний змій', 'creature', 7, 6, 7, [], 'Клич: Приспати всіх ворожих істот.', 'Дракон',
     bc=lambda g, p, m: [g.freeze(x) for x in enemies(g, p)])
card('С2', 1, 'Вигнання за межу', 'spell', 3, text='Поверніть ворожу істоту до руки власника. Візьміть 1 карту.',
     spell=lambda g, p: (g.bounce(biggest_enemy(g, p)), g.draw(p)),
     can=lambda g, p: biggest_enemy(g, p) is not None and biggest_enemy(g, p).value(g) >= 5)
card('С2', 1, 'Спис інею', 'spell', 2, text='Приспати ворожу істоту. Візьміть 1 карту.',
     spell=lambda g, p: (g.freeze(biggest_enemy(g, p)), g.draw(p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('С2', 1, 'Руна варти', 'trap', 1, text='Пастка. Коли суперник розігрує істоту вартістю 3+: Приспати її. Візьміть 1 карту.',
     trap_on='enemy_plays_creature', trap_cond=lambda g, o, m: m is not None and m.card['cost'] >= 3,
     trap=lambda g, o, m: (g.freeze(m), g.draw(o)))
card('С2', 1, 'Руна розриву', 'trap', 2,
     text='Пастка. Коли ворожа істота атакує: завдайте їй 4 пошкодження до бою.',
     trap_on='enemy_attacks', trap_cond=lambda g, o, m: True,
     trap=lambda g, o, m: g.damage(o, m, 4 + o.spellpower(), spell=True))
card('С2', 1, 'Пастка дзеркал', 'trap', 2,
     text='Пастка. Коли ворожа істота атакує вашого бога: поверніть її до руки власника. Атака скасовується.',
     trap_on='enemy_attacks_hero', trap_cond=lambda g, o, m: True,
     trap=lambda g, o, m: (g.bounce(m), 'cancel')[1])
card('С2', 1, 'Відлуння душі', 'trap', 1,
     text='Пастка. Коли гине ваша істота (не жетон): поверніть її до своєї руки.',
     trap_on='friend_dies', trap_cond=lambda g, o, m: not m.token and m.card['cost'] >= 2,
     trap=lambda g, o, m: (o.grave.remove(m.card), o.hand.append(m.card)) if m.card in o.grave else None)
card('С2', 1, 'Посох дзеркал', 'relic', 2, 2, 3, [], 'Після атаки вашого бога: Приспати ціль, якщо вона вижила.',
     after_hero_attack=lambda g, p, t: g.freeze(t) if isinstance(t, Minion) and not t.dead and t.hp > 0 else None)

# ---------------- ЗОРЯН 3: Вогняні Елементалі ----------------
card('С3', 2, 'Жаринний бісик', 'creature', 1, 2, 1, [],
     'Передсмертний хрип: завдайте 1 пошкодження ворожому богові.', 'Елементаль',
     dr=lambda g, p, m: g.damage(p, p.opp, 1))
card('С3', 2, 'Сильф вітрів', 'creature', 2, 2, 3, [], 'Чари +1. Клич: Передбачення 2.', 'Елементаль', chars=1, bc=foresee(2))
card('С3', 1, 'Саламандра горнила', 'creature', 2, 3, 3, [],
     'Щоразу, коли ця істота завдає пошкодження істоті: Опік 2.', 'Елементаль',
     on_damage_minion=lambda g, p, m, t: g.add_burn(t, 2))
card('С3', 1, 'Гранітний страж', 'creature', 3, 2, 5, ['Охоронець'],
     'Охоронець. Наказ (2): завдайте 1 пошкодження будь-якій цілі.', 'Елементаль', order_n=2, order_kind='any',
     order=lambda g, p, m: dmg_any(g, p, 1, spell=False))
card('С3', 1, 'Дух Крижаного джерела', 'creature', 4, 3, 6, [],
     'Щоразу, коли ця істота завдає пошкодження істоті: Приспати ту істоту.', 'Елементаль',
     on_damage_minion=lambda g, p, m, t: g.freeze(t))
card('С3', 1, 'Вогняний смерч', 'creature', 5, 5, 5, [], 'Клич: накладіть Опік 2 на всіх ворожих істот.',
     'Елементаль', bc=lambda g, p, m: [g.add_burn(x, 2) for x in enemies(g, p)])
card('С3', 1, "Фенікс вічного полум'я", 'creature', 6, 5, 5, [], 'Передсмертний хрип: завдайте 3 пошкодження ворожому богові.',
     'Елементаль', dr=lambda g, p, m: g.damage(p, p.opp, 3))
card('С3', 1, 'Аватар стихій', 'creature', 8, 7, 7, ['Охоронець', 'Щит'], 'Охоронець. Щит.', 'Елементаль')
card('С3', 1, 'Розпечене тавро', 'spell', 2, text='Завдайте 3 пошкодження ворожій істоті й накладіть Опік 2.',
     spell=lambda g, p: (lambda t: (g.damage(p, t, 3 + p.spellpower(), spell=True), g.add_burn(t, 2)) if t else None)(
         best_kill(g, p, 3 + p.spellpower()) or biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('С3', 1, 'Ланцюг блискавиць', 'spell', 3,
     text='Завдайте 2 пошкодження ворожій істоті та 1 — усім іншим ворожим істотам. Візьміть 1 карту.',
     spell=lambda g, p: ((lambda t: ([g.damage(p, x, (2 if x is t else 1) + p.spellpower(), spell=True)
                                      for x in enemies(g, p)]))(best_kill(g, p, 2 + p.spellpower()) or biggest_enemy(g, p)),
                         g.draw(p)),
     can=lambda g, p: len(enemies(g, p)) >= 2)
card('С3', 1, 'Сонце в долоні', 'spell', 4, text='Завдайте 5 пошкоджень будь-якій цілі.',
     spell=lambda g, p: dmg_any(g, p, 5),
     can=lambda g, p: p.opp.hp <= 5 + p.spellpower() or (useful_kill(g, p, 5) and
                                                         best_kill(g, p, 5 + p.spellpower()).value(g) >= 6))
card('С3', 1, 'Кристал ефіру', 'relic', 1, 0, 3, [],
     'Не атакує. Чари +1. Щоразу, коли ви розігруєте закляття: Міцність −1.', chars=1, on_spell_dur=True,
     no_attack=True)


# ======================= КАРТИ ДОЛІ (кубик D6) =======================
def d6(g, p, name):
    r = g.rng.randint(1, 6)
    g.log(f"  🎲 {name}: випало {r}")
    g.events['dice'] = g.events.get('dice', 0) + 1
    return r


def _judgement(g, p):
    r = d6(g, p, 'Терези Аурелії')
    if r == 1:
        g.hit_hero(p, 2)
    elif r <= 3:
        g.heal(p, 3)
    elif r <= 5:
        t = best_friend(g, p)
        if t:
            g.give_shield(t); g.grow(t, 1)
    else:
        t = biggest_enemy(g, p)
        if t:
            g.destroy(t)


def _faith(g, p, m):
    r = d6(g, p, 'Неофіт випробування')
    if r == 1:
        g.damage(p.opp, m, 1)
    elif r <= 5:
        g.give_shield(m)
    else:
        g.give_shield(m); g.grow(m, 2)


def _bones(g, p):
    r = d6(g, p, 'Жереб мерців')
    if r == 1:
        g.hit_hero(p, 2)
    else:
        summon_n('Кістяк', {2: 1, 3: 2, 4: 2, 5: 3, 6: 3}[r])(g, p)


def _roulette(g, p):
    r = d6(g, p, 'Багряна рулетка')
    if r == 1:
        g.hit_hero(p, 4)
    elif r <= 4:
        g.draw(p, 1)
    else:
        g.draw(p, 2); g.heal(p, 2)


def _luck(g, p):
    r = d6(g, p, 'Вовчий жереб')
    t = best_friend(g, p, pred=lambda m: 'Звір' in m.card['sub']) or best_friend(g, p)
    if not t:
        return
    if r == 1:
        g.damage(p.opp, t, 2)
    else:
        g.grow(t, {2: 1, 3: 1, 4: 2, 5: 2, 6: 3}[r])


def _boar(g, p, m):
    r = d6(g, p, 'Скажений вепр')
    if r == 1:
        g.freeze(m)
    elif r <= 4:
        g.grow(m, 1)
    else:
        g.grow(m, 2)


def _wild(g, p):
    r = d6(g, p, 'Неприборкана магія')
    if r == 1:
        g.hit_hero(p, 2)
    else:
        t = best_kill(g, p, r + p.spellpower()) or biggest_enemy(g, p)
        if t:
            g.damage(p, t, r + p.spellpower(), spell=True)
        else:
            g.damage(p, p.opp, r + p.spellpower(), spell=True)


def _wheel(g, p):
    r = d6(g, p, "Колесо сузір'їв")
    if r == 1:
        if p.hand:
            cc = min(p.hand, key=lambda c: c['cost']); p.hand.remove(cc); p.grave.append(cc)
    elif r <= 3:
        g.draw(p, 1)
    elif r <= 5:
        g.draw(p, 2)
    else:
        g.draw(p, 3)


card('А1', 1, 'Терези Аурелії', 'spell', 2,
     text='Киньте кубик. 1 — ваш бог отримує 2 пошкодження. 2–3 — Зцілення 3 богові. '
          '4–5 — союзник отримує Щит і Зростання 1. 6 — знищте ворожу істоту.',
     spell=_judgement, can=lambda g, p: len(friends(g, p)) + len(enemies(g, p)) >= 1)
card('А3', 1, 'Неофіт випробування', 'creature', 3, 2, 3, [],
     'Клич: киньте кубик. 1 — ця істота отримує 1 пошкодження. 2–5 — отримує Щит. 6 — Щит і Зростання 2.',
     'Людина', bc=_faith)
card('М1', 1, 'Жереб мерців', 'spell', 2,
     text='Киньте кубик. 1 — ваш бог отримує 2 пошкодження. 2 — покличте Кістяка. 3–4 — двох Кістяків. 5–6 — трьох.',
     spell=_bones, can=lambda g, p: len(p.board) <= 4 and p.hp > 8)
card('М2', 1, 'Багряна рулетка', 'spell', 1,
     text='Киньте кубик. 1 — ваш бог отримує 4 пошкодження. 2–4 — візьміть 1 карту. 5–6 — візьміть 2 карти, Зцілення 2 вашому богові.',
     spell=_roulette, can=lambda g, p: p.hp > 10 and len(p.hand) <= 7)
card('Ф1', 1, 'Вовчий жереб', 'spell', 1,
     text='Дружній Звір: киньте кубик. 1 — він отримує 2 пошкодження. 2–3 — Зростання 1. 4–5 — Зростання 2. 6 — Зростання 3.',
     spell=_luck, can=lambda g, p: any('Звір' in m.card['sub'] and m.hp >= 3 for m in friends(g, p)))
card('Ф2', 1, 'Скажений вепр', 'creature', 4, 3, 3, [],
     'Клич: киньте кубик. 1 — Приспати цю істоту. 2–4 — Зростання 1. 5–6 — Зростання 2.', 'Звір', bc=_boar)
card('С1', 1, "Колесо сузір'їв", 'spell', 2,
     text='Киньте кубик. 1 — скиньте найдешевшу карту з руки. 2–3 — візьміть 1 карту. 4–5 — 2 карти. 6 — 3 карти.',
     spell=_wheel, can=lambda g, p: len(p.hand) <= 6)
card('С3', 1, 'Неприборкана магія', 'spell', 1,
     text='Киньте кубик. 1 — ваш бог отримує 2 пошкодження. 2–6 — завдайте ворожій істоті стільки пошкоджень, скільки випало.',
     spell=_wild)


# ======================= НЕЙТРАЛЬНІ ЗНАМЕНА =======================
def _bc_dmg_minion(n):
    return lambda g, p, m: dmg_minion(g, p, n, spell=False)


def _bc_dmg_any(n):
    return lambda g, p, m: dmg_any(g, p, n, spell=False)


def _rally(g, p, m):
    for x in friends(g, p, m):
        x.temp_atk += 1


def _end_all(g, p):
    for pl in g.p:
        for x in list(pl.board):
            g.destroy(x)


def _end_all_ok(g, p):
    ev = sum(x.value(g) for x in enemies(g, p)); fv = sum(x.value(g) for x in friends(g, p))
    return ev >= fv + 8 and len(enemies(g, p)) >= 3


# --- Н1 Найманці ---
card('Н1', 2, 'Нічний злодюжка', 'creature', 1, 2, 1, ['Тінь'], 'Тінь', 'Людина')
card('Н1', 2, 'Вільний клинок', 'creature', 2, 2, 2, [], 'Наказ (2): ця істота отримує +2 Атаки до кінця ходу.', 'Людина',
     order_n=2, order_kind=None, order=lambda g, p, m: setattr(m, 'temp_atk', m.temp_atk + 2))
card('Н1', 2, 'Щит за монету', 'creature', 2, 1, 4, ['Охоронець'], 'Охоронець', 'Людина')
card('Н1', 1, 'Арбалетниця з мурів', 'creature', 3, 2, 3, [], 'Клич: завдайте 2 пошкодження ворожій істоті.', 'Людина',
     bc=_bc_dmg_minion(2))
card('Н1', 1, 'Ветеран Кривавої арени', 'creature', 3, 3, 3, ['Наскок'], 'Наскок', 'Людина')
card('Н1', 1, 'Капітан наймитів', 'creature', 4, 3, 4, [], 'Сусідство. Клич: сусідні дружні істоти отримують Зростання 1.', 'Людина',
     bc=adj_grow, adj=True)
card('Н1', 1, 'Скажений берсерк', 'creature', 4, 4, 3, ['Ривок', 'Лють'], 'Ривок. Лють.', 'Людина')
card('Н1', 1, 'Залізний піхотинець', 'creature', 5, 4, 6, ['Охоронець'], 'Охоронець', 'Людина')
card('Н1', 1, 'Ватажок Чорної ватаги', 'creature', 6, 5, 5, ['Наскок'],
     'Наскок. Клич: ваші інші істоти отримують +1 Атаки до кінця ходу.', 'Людина', bc=_rally)
card('Н1', 1, 'Плата наперед', 'spell', 1, text='Візьміть 1 карту. Дружня істота отримує +1 Атаки до кінця ходу.',
     spell=lambda g, p: (g.draw(p), (lambda t: setattr(t, 'temp_atk', t.temp_atk + 1) if t else None)(best_friend(g, p))),
     can=lambda g, p: len(p.hand) <= 7)
card('Н1', 1, 'Засідка на тракті', 'spell', 2, text='Завдайте 3 пошкодження ворожій істоті.',
     spell=lambda g, p: dmg_minion(g, p, 3), can=lambda g, p: useful_kill(g, p, 3))
card('Н1', 1, 'Король Вільних клинків', 'creature', 8, 7, 6, ['Ривок'], 'Ривок', 'Людина')

# --- Н2 Механізми ---
card('Н2', 2, 'Мідний павук-сторож', 'creature', 1, 1, 3, ['Охоронець', 'Шипи'], 'Охоронець. Шипи 1.', 'Конструкт', thorns=1)
card('Н2', 2, 'Заводний солдат', 'creature', 2, 2, 3, ['Броня'], 'Броня 1', 'Конструкт', armor=1)
card('Н2', 2, 'Різьблений страж брами', 'creature', 3, 2, 5, ['Охоронець', 'Броня'], 'Охоронець. Броня 1.', 'Конструкт', armor=1)
card('Н2', 1, 'Майстер шестерень', 'creature', 3, 2, 4, [], 'Клич: інша дружня істота отримує +1 Броні. Візьміть 1 карту.', 'Людина',
     bc=lambda g, p, m: (g.add_armor(best_friend(g, p, m), 1), g.draw(p)))
card('Н2', 1, 'Іскрова бомба', 'creature', 2, 2, 2, [], 'Передсмертний хрип: завдайте 2 пошкодження ворожій істоті.',
     'Конструкт', dr=lambda g, p, m: dmg_minion(g, p, 2, spell=False))
card('Н2', 1, 'Голем горнила', 'creature', 4, 4, 5, ['Броня'], 'Броня 2', 'Конструкт', armor=2)
card('Н2', 1, 'Вежа-таран', 'creature', 5, 0, 8, ['Охоронець'],
     'Охоронець. Наприкінці вашого ходу: завдайте 2 пошкодження ворожому богові.', 'Конструкт',
     eot=lambda g, p, m: g.damage(p, p.opp, 2, src=m))
card('Н2', 1, 'Паровий дракон', 'creature', 6, 5, 6, ['Щит'], 'Щит', 'Конструкт')
card('Н2', 1, 'Самостріл мурів', 'relic', 1, 2, 2, [], '')
card('Н2', 1, 'Молот майстра горна', 'relic', 3, 3, 2, [], 'Після атаки вашого бога: дружня істота отримує +1 Броні.',
     after_hero_attack=lambda g, p, t: g.add_armor(best_friend(g, p), 1))
card('Н2', 1, 'Нові заклепки', 'spell', 1, text='Дружня істота: Зцілення 3 і +1 Броні.',
     spell=lambda g, p: (lambda t: (g.heal(t, 3), g.add_armor(t, 1)) if t else None)(best_friend(g, p)),
     can=lambda g, p: bool(friends(g, p)))
card('Н2', 1, 'Мідний колос', 'creature', 8, 6, 9, ['Охоронець', 'Щит'], 'Охоронець. Щит.', 'Конструкт')

# --- Н3 Мандрівні Маги ---
card('Н3', 2, 'Цілителька з дороги', 'creature', 1, 1, 2, [], 'Клич: Зцілення 2 вашому богові.', 'Людина',
     bc=heal_hero(2))
card('Н3', 2, 'Травниця трьох долин', 'creature', 2, 2, 3, [], 'Наприкінці вашого ходу: Зцілення 1 вашому богові.', 'Людина',
     eot=lambda g, p, m: g.heal(p, 1))
card('Н3', 2, 'Чародій за плату', 'creature', 3, 3, 4, [], 'Клич: завдайте 1 пошкодження будь-якій цілі.', 'Людина',
     bc=_bc_dmg_any(1))
card('Н3', 1, "Сувій полум'я", 'spell', 3, text='Завдайте 3 пошкодження істоті. Відлуння.', echo=True,
     spell=lambda g, p: dmg_minion(g, p, 3), can=lambda g, p: useful_kill(g, p, 3))
card('Н3', 1, 'Еліксир відновлення', 'spell', 1, text='Зцілення 4 вашому богові. Візьміть 1 карту.',
     spell=lambda g, p: (g.heal(p, 4), g.draw(p)), can=lambda g, p: p.hp <= 22)
card('Н3', 1, 'Вогняний вал', 'spell', 4, text='Завдайте 2 пошкодження всім ворожим істотам.',
     spell=lambda g, p: aoe_enemy(g, p, 2), can=lambda g, p: len(enemies(g, p)) >= 2)
card('Н3', 1, 'Записник мандрівника', 'spell', 3, text='Візьміть 2 карти.', spell=lambda g, p: g.draw(p, 2),
     can=lambda g, p: len(p.hand) <= 6)
card('Н3', 1, 'Сріблясті пута', 'spell', 1, text='Приспати ворожу істоту. Візьміть 1 карту.',
     spell=lambda g, p: (lambda t: (g.freeze(t), g.draw(p)) if t else None)(biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('Н3', 1, 'Печать прокляття', 'spell', 2, text='Прокляти ворожу істоту. Візьміть 1 карту.',
     spell=lambda g, p: (lambda t: (g.silence(t), g.draw(p)) if t else None)(biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None and biggest_enemy(g, p).value(g) >= 5)
card('Н3', 1, 'Маг битих шляхів', 'creature', 3, 2, 3, [],
     'Щоразу, коли ви розігруєте закляття: ця істота отримує Зростання 1.', 'Людина', on_spell=lambda g, p, m: g.grow(m, 1))
card('Н3', 1, 'Відлюдник Сивої гори', 'creature', 5, 4, 5, [], 'Клич: завдайте 3 пошкодження ворожій істоті.', 'Людина',
     bc=_bc_dmg_minion(3))
card('Н3', 1, 'Попіл усього сущого', 'spell', 6, text='Знищте всіх істот на полі (і своїх, і ворожих).',
     spell=_end_all, can=_end_all_ok)

# --- Н4 Чудовиська ---
card('Н4', 2, 'Гоблін-шкуродер', 'creature', 1, 2, 1, [], 'Пара: якщо у вас уже є така сама істота — обидві отримують Зростання 1.', 'Гоблін', pair=True)
card('Н4', 2, 'Гарпія з урвищ', 'creature', 2, 3, 2, ['Наскок'], 'Наскок', 'Звір')
card('Н4', 2, 'Троль гнилих боліт', 'creature', 3, 3, 4, ['Регенерація'], 'Регенерація 2', 'Чудовисько', regen=2)
card('Н4', 1, 'Мінотавр лабіринту', 'creature', 4, 4, 4, ['Наскок'], 'Наскок', 'Чудовисько')
card('Н4', 1, 'Триголова химера', 'creature', 4, 3, 3, [], 'Клич: завдайте 2 пошкодження будь-якій цілі.', 'Чудовисько',
     bc=_bc_dmg_any(2))
card('Н4', 1, 'Огр-людожер', 'creature', 5, 6, 6, [], '', 'Чудовисько')
card('Н4', 1, "Кам'янозорий василіск", 'creature', 4, 4, 5, [],
     'Щоразу, коли ця істота завдає пошкодження істоті: Приспати ту істоту.', 'Чудовисько',
     on_damage_minion=lambda g, p, m, t: g.freeze(t))
card('Н4', 1, 'Мантикора пустель', 'creature', 5, 4, 5, ['Смертоносність'], 'Смертоносність', 'Звір')
card('Н4', 1, 'Болотяна гідра', 'creature', 6, 4, 6, [], 'Наприкінці вашого ходу: ця істота отримує Зростання 1.', 'Чудовисько',
     eot=lambda g, p, m: g.grow(m, 1))
card('Н4', 1, 'Пробудження чудовиська', 'spell', 3, text='Дружня істота отримує Зростання 2.',
     spell=lambda g, p: (lambda t: g.grow(t, 2) if t else None)(best_friend(g, p)), can=lambda g, p: len(friends(g, p)) > 0)
card('Н4', 1, 'Гірський велетень', 'creature', 7, 7, 8, ['Охоронець'], 'Охоронець', 'Чудовисько')
card('Н4', 1, 'Дракон Попелястих гір', 'creature', 8, 8, 8, [], 'Клич: завдайте 3 пошкодження всім іншим істотам.', 'Дракон',
     bc=lambda g, p, m: aoe_others(g, p, m, 3))

# ======================= НОВІ МЕХАНІКИ (29.11) =======================
card('А1', 1, 'Хранителька обітниці', 'creature', 2, 2, 3, ['Оберіг'], 'Оберіг. Клич: дайте іншій дружній істоті Оберіг.', 'Людина',
     bc=lambda g, p, m: (lambda t: setattr(t, 'ward', True) if t else None)(best_friend(g, p, m, pred=lambda x: not x.ward)))
card('М1', 1, 'Лицар, що не впав', 'creature', 3, 3, 3, ['Відродження'], 'Відродження', 'Нежить')
card('М2', 1, 'Нічна примара', 'creature', 2, 2, 2, ['Тінь', 'Вампіризм'], 'Тінь. Вампіризм.', 'Нежить')
card('Ф1', 1, 'Вовк-підранок', 'creature', 3, 3, 4, ['Лють'], 'Лють', 'Звір')
card('Ф2', 1, 'Їжак-велет праліса', 'creature', 3, 3, 5, ['Шипи'], 'Шипи 2', 'Звір', thorns=2)
card('С1', 1, 'Зоряна мапа', 'spell', 1, text='Передбачення 4.', spell=lambda g, p: foresee(4)(g, p), can=lambda g, p: len(p.deck) > 0)
card('Н4', 1, 'Двоголовий огр', 'creature', 3, 2, 4, ['Подвійний удар'], 'Подвійний удар', 'Чудовисько')

card('А2', 1, 'Фенікс світанку', 'creature', 4, 3, 2, ['Відродження'], 'Відродження', 'Дух')
card('А3', 1, 'Сонячний меченосець', 'creature', 4, 3, 4, ['Подвійний удар'], 'Подвійний удар', 'Людина')
card('М3', 1, 'Фанатик вівтаря', 'creature', 3, 3, 4, ['Лють'],
     "Лють. Поглинання: знищте дружню істоту — ця отримує її Атаку й здоров'я.", 'Людина', bc=absorb_bc)
card('Ф3', 1, 'Блискавична куниця', 'creature', 2, 2, 2, ['Наскок', 'Подвійний удар'], 'Наскок. Подвійний удар.', 'Звір')
card('С2', 1, 'Відблиск у дзеркалі', 'creature', 2, 2, 3, ['Тінь'], 'Тінь. Клич: Передбачення 2.', 'Дух', bc=foresee(2))
card('С3', 1, 'Вогняне відлуння', 'spell', 2, text='Завдайте 2 пошкодження ворожій істоті й накладіть Опік 1. Відлуння.', echo=True,
     spell=lambda g, p: (lambda t: (g.damage(p, t, 2 + p.spellpower(), spell=True), g.add_burn(t, 1)) if t else None)(
         best_kill(g, p, 2 + p.spellpower()) or biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('Н1', 1, 'Ветеран-шрамоносець', 'creature', 3, 2, 5, ['Лють'], 'Лють', 'Людина')
card('Н2', 1, 'Колючий голем', 'creature', 4, 3, 5, ['Броня', 'Шипи'], 'Броня 1. Шипи 1.', 'Конструкт', armor=1, thorns=1)
card('Н3', 1, 'Мандрівний оракул', 'creature', 2, 2, 3, ['Оберіг'], 'Оберіг. Клич: Передбачення 2.', 'Людина', bc=foresee(2))

# ======================= КАЛІКСАР, ПАН УГОД =======================
# Борг X — мітки на ворожій істоті; на 3 мітках (Атака 3+ — на 4) вона переходить до вас (у ваш хід — одразу, інакше на початку вашого ходу).
# Найм — ворожа істота переходить до вас до кінця ходу і може одразу атакувати.
def _debt(n, pred=lambda m: True):
    return lambda g, p, m=None: g.add_debt(p, biggest_enemy(g, p, pred), n)


def _debtors(g, p):
    return [m for m in enemies(g, p) if m.debt > 0]


def _rand_debt(g, p, n=1):
    es = enemies(g, p)
    if es:
        g.add_debt(p, g.rng.choice(es), n)


def _hire(maxatk=99, bonus=0, draw=0):
    """Найм ворожої істоти з Атакою ≤ maxatk (ШІ бере найсильнішу підхожу)."""
    def f(g, p, m=None):
        t = g.hire(p, biggest_enemy(g, p, lambda x: x.atk(g) <= maxatk))
        if t is not None and bonus:
            t.temp_atk += bonus
        if draw:
            g.draw(p, draw)
    return f


def _can_hire(maxatk=99):
    return lambda g, p: len(p.board) < BOARD_MAX and any(0 < e.atk(g) <= maxatk for e in enemies(g, p))


def _seal(g, p):
    t = best_friend(g, p, pred=lambda m: m.hired)
    if t is not None and t.hired:
        t.hired = False
        g.log(f"  ⚖ {t.name} лишається назавжди")


def _bankrupt(g, p, m):
    """Банкрутство: дати стільки Боргу, скільки бракує до переходу."""
    if m is not None:
        g.add_debt(p, m, max(1, g.debt_need(m) - m.debt))


def _swap(g, p, pred=lambda m: True, exclude=None):
    """Ворожа істота (pred) переходить до вас, ваша найслабша (крім exclude) — до суперника. Без вашої істоти обміну немає."""
    t = biggest_enemy(g, p, pred)
    w = worst_friend(g, p, exclude)
    if t is None or w is None or g.warded(t):
        return
    if g.take_control(t, p, force=True) is not None:          # обидва переходи разом: працює й при повному полі
        g.take_control(w, p.opp, ward=False, force=True)


def _betray(g, p):
    t = biggest_enemy(g, p)
    others = [m for m in enemies(g, p) if m is not t]
    if t is not None and others:
        g.damage(p.opp, g.rng.choice(others), t.atk(g), src=t)


def _interest(g, p, m):
    for e in _debtors(g, p):
        g.damage(p, e, 1, src=m)


def _collector(g, p, m):
    t = biggest_enemy(g, p, lambda x: x.debt > 0)
    if t is not None and t.debt > 0:
        g.damage(p, t, 2 * t.debt, src=m)


# ---------------- КАЛІКСАР 1: Золоті Векселі ----------------
card('К1', 2, 'Писар векселів', 'creature', 1, 1, 2, [], 'Клич: дайте ворожій істоті Борг 1.', 'Людина', bc=_debt(1))
card('К1', 2, 'Збирач відсотків', 'creature', 2, 2, 2, [],
     'Наприкінці вашого ходу: кожна ворожа істота з Боргом отримує 1 пошкодження.', 'Людина', eot=_interest)
card('К1', 2, 'Лихвар Мідного ряду', 'creature', 3, 2, 4, [], 'Клич: дайте ворожій істоті Борг 2.', 'Людина', bc=_debt(2))
card('К1', 1, 'Стягувач боргів', 'creature', 3, 4, 3, [],
     'Клич: завдайте 2 пошкодження ворожій істоті з Боргом за кожну мітку Боргу на ній.', 'Людина', bc=_collector)
card('К1', 1, 'Скарбник Каліксара', 'creature', 5, 4, 6, ['Охоронець'],
     'Охоронець. Клич: дайте Борг 1 усім ворожим істотам.', 'Людина',
     bc=lambda g, p, m: [g.add_debt(p, e, 1) for e in enemies(g, p)])
card('К1', 1, 'Великий кредитор', 'creature', 7, 5, 7, [],
     'Клич: дайте Борг 2 двом випадковим ворожим істотам.', 'Людина',
     bc=lambda g, p, m: [g.add_debt(p, e, 2) for e in g.rng.sample(enemies(g, p), min(2, len(enemies(g, p))))])
card('К1', 2, 'Вексель', 'spell', 1, text='Дайте ворожій істоті Борг 1. Візьміть 1 карту.',
     spell=lambda g, p: (g.add_debt(p, biggest_enemy(g, p), 1), g.draw(p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('К1', 1, 'Позика під серце', 'spell', 2, text='Ваш бог отримує 2 пошкодження. Дайте ворожій істоті Борг 2.',
     spell=lambda g, p: (g.hit_hero(p, 2), g.add_debt(p, biggest_enemy(g, p), 2)),
     can=lambda g, p: p.hp > 8 and biggest_enemy(g, p) is not None)
card('К1', 1, 'Банкрутство', 'spell', 5, text='Ворожа істота з Атакою 4 або менше переходить до вас.',
     spell=lambda g, p: _bankrupt(g, p, biggest_enemy(g, p, lambda m: m.atk(g) <= 4)),
     can=lambda g, p: len(p.board) < BOARD_MAX and biggest_enemy(g, p, lambda m: m.atk(g) <= 4) is not None
     and biggest_enemy(g, p, lambda m: m.atk(g) <= 4).value(g) >= 5)
card('К1', 1, 'Застава', 'spell', 1, text='Приспати ворожу істоту і дати їй Борг 1.',
     spell=lambda g, p: (lambda t: (g.freeze(t), g.add_debt(p, t, 1)) if t else None)(biggest_enemy(g, p)),
     can=lambda g, p: biggest_enemy(g, p) is not None)
card('К1', 1, 'Пастка-вексель', 'trap', 2, text='Пастка. Коли суперник розігрує істоту: дайте їй Борг 2.',
     trap_on='enemy_plays_creature', trap_cond=lambda g, o, m: m is not None and m.card['cost'] >= 2,
     trap=lambda g, o, m: g.add_debt(o, m, 2))
card('К1', 1, 'Монетний двір', 'relic', 2, 0, 3, [],
     'Не атакує. На початку вашого ходу: дайте Борг 1 випадковій ворожій істоті, Міцність −1.', no_attack=True,
     sot=lambda g, p: (_rand_debt(g, p, 1), p.relic.__setitem__('dur', p.relic['dur'] - 1)))

# ---------------- КАЛІКСАР 2: Найманий Легіон ----------------
card('К2', 2, 'Найманий арбалетник', 'creature', 1, 2, 1, ['Наскок'], 'Наскок. Пара: якщо у вас уже є така сама істота — обидві отримують Зростання 1.', 'Людина', pair=True)
card('К2', 2, 'Золотий щитоносець', 'creature', 2, 2, 4, ['Охоронець'], 'Охоронець', 'Людина')
card('К2', 2, 'Вербувальник у таверні', 'creature', 2, 2, 2, [],
     'Клич: найміть ворожу істоту з Атакою 2 або менше.', 'Людина', bc=_hire(2))
card('К2', 2, 'Ватажок за гроші', 'creature', 3, 3, 4, [],
     'Клич: найміть ворожу істоту з Атакою 3 або менше. Цього ходу вона має +1 Атаки.', 'Людина', bc=_hire(3, 1))
card('К2', 1, 'Перекупник', 'creature', 4, 3, 4, [], 'Клич: найміть ворожу істоту з Атакою 4 або менше.', 'Людина', bc=_hire(4))
card('К2', 1, 'Капітан найманців', 'creature', 5, 5, 4, ['Ривок'], 'Ривок', 'Людина')
card('К2', 1, 'Командир Золотої роти', 'creature', 7, 6, 7, [],
     'Клич: найміть усі ворожі істоти з Атакою 2 або менше.', 'Людина',
     bc=lambda g, p, m: [g.hire(p, e) for e in list(enemies(g, p)) if e.atk(g) <= 2])
card('К2', 2, 'Печатка вірності', 'spell', 2, text='Ваша найнята істота лишається у вас назавжди.',
     spell=_seal, can=lambda g, p: any(m.hired for m in friends(g, p)))
card('К2', 1, 'Розрахунок', 'spell', 1, text='Знищте вашу найняту істоту. Візьміть 2 карти.',
     spell=lambda g, p: (lambda t: (g.destroy(t), g.draw(p, 2)) if t is not None and t.hired else None)(
         best_friend(g, p, pred=lambda m: m.hired)),
     can=lambda g, p: any(m.hired and m.attacked for m in friends(g, p)))
card('К2', 1, 'Подвійна платня', 'spell', 2, text='Найміть ворожу істоту з Атакою 3 або менше. Візьміть 1 карту.',
     spell=_hire(3, 0, 1), can=_can_hire(3))
card('К2', 1, 'Легіон за золото', 'spell', 3, text='Покличте двох Найманців (2/1, Наскок).',
     spell=summon_n('Найманець', 2), can=lambda g, p: len(p.board) <= 4)

# ---------------- КАЛІКСАР 3: Маски й Змови ----------------
card('К3', 2, 'Шпигун у масці', 'creature', 2, 2, 2, ['Тінь'], 'Тінь. Клич: дайте ворожій істоті Борг 1.', 'Людина',
     bc=_debt(1))
card('К3', 2, 'Отруйний радник', 'creature', 2, 2, 2, ['Смертоносність'], 'Смертоносність', 'Людина')
card('К3', 2, 'Подвійний агент', 'creature', 3, 3, 3, [],
     'Передсмертний хрип: дайте випадковій ворожій істоті Борг 2.', 'Людина', dr=lambda g, p, m: _rand_debt(g, p, 2))
card('К3', 2, 'Інтриганка двору', 'creature', 4, 3, 4, [], 'Клич: Приспати ворожу істоту і дати їй Борг 1.', 'Людина',
     bc=lambda g, p, m: (lambda t: (g.freeze(t), g.add_debt(p, t, 1)) if t is not None else None)(biggest_enemy(g, p)))
card('К3', 1, 'Тіньовий скарбник', 'creature', 5, 5, 5, ['Тінь'],
     'Тінь. Наприкінці вашого ходу: дайте Борг 1 випадковій ворожій істоті.', 'Людина',
     eot=lambda g, p, m: _rand_debt(g, p, 1))
card('К3', 1, 'Лялькар', 'creature', 6, 5, 6, [],
     'Клич: найміть ворожу істоту. Цього ходу вона має +2 Атаки.', 'Людина', bc=_hire(99, 2))
card('К3', 1, 'Зрадницький поцілунок', 'spell', 1, text='Найміть ворожу істоту з Атакою 1 або менше. Візьміть 1 карту.',
     spell=_hire(1, 0, 1), can=_can_hire(1))
card('К3', 1, 'Зламана присяга', 'spell', 2,
     text='Ворожа істота завдає пошкоджень, рівних своїй Атаці, іншій випадковій ворожій істоті.',
     spell=_betray, can=lambda g, p: len(enemies(g, p)) >= 2 and biggest_enemy(g, p).atk(g) >= 2)
card('К3', 1, 'Отруєний кубок', 'spell', 2, text='Знищте ворожу істоту з Боргом.',
     spell=lambda g, p: (lambda t: g.destroy(t) if t is not None and t.debt > 0 else None)(
         biggest_enemy(g, p, lambda m: m.debt > 0)),
     can=lambda g, p: bool(_debtors(g, p)))
card('К3', 1, 'Обмін заручниками', 'spell', 3,
     text='Ворожа істота з Атакою 4 або менше переходить до вас, а ваша найслабша — до суперника.',
     spell=lambda g, p: _swap(g, p, lambda m: m.atk(g) <= 4),
     can=lambda g, p: biggest_enemy(g, p, lambda m: m.atk(g) <= 4) is not None and worst_friend(g, p) is not None
     and biggest_enemy(g, p, lambda m: m.atk(g) <= 4).value(g) >= worst_friend(g, p).value(g) + 3)
card('К3', 1, 'Хибний контракт', 'trap', 1,
     text='Пастка. Коли ворожа істота атакує вашого бога: атака скасовується, вона отримує Борг 2.',
     trap_on='enemy_attacks_hero', trap_cond=lambda g, o, m: True,
     trap=lambda g, o, m: (g.add_debt(o, m, 2), 'cancel')[1])
card('К3', 1, 'Маска лиходія', 'relic', 2, 2, 3, [], 'Після атаки вашого бога: дайте цілі Борг 1.',
     after_hero_attack=lambda g, p, t: g.add_debt(p, t, 1) if isinstance(t, Minion) and not t.dead and t.hp > 0 else None)

# ======================= ID і колекція =======================
_counters = {}
for c in C:
    _counters[c['pack']] = _counters.get(c['pack'], 0) + 1
    c['id'] = f"{c['pack']}-{_counters[c['pack']]:02d}"
    c['god'] = PACKS[c['pack']][0]

# Баланс 2026-12-12: усі істоти колод мають +1 здоров'я (перевірено тестом 11–12.12: партії довші й цікавіші).
# Жетони (TOKENS) не змінюються — так само, як було в тесті.
HP_PLUS = 1
for c in C:
    if c['type'] == 'creature':
        c['hp'] += HP_PLUS

CARDS = C


def pack_list(pack):
    out = []
    for c in C:
        if c['pack'] == pack:
            out += [c] * c['n']
    return out


if __name__ == '__main__':
    for k in PACKS:
        lst = pack_list(k)
        curve = {}
        for c in lst:
            curve[c['cost']] = curve.get(c['cost'], 0) + 1
        print(k, PACKS[k][1], len(lst), dict(sorted(curve.items())))
    print('Унікальних:', len(C), 'Усього:', sum(c['n'] for c in C))
