# -*- coding: utf-8 -*-
"""Скарбниця богів: рідкісні (Р) та суперрідкісні (Л) карти."""
import cards as _Cmod
from cards import (foresee, TOKENS, friends, enemies, best_friend, worst_friend, biggest_enemy, best_kill, dmg_any, dmg_minion,
                   aoe_enemy, summon_n, useful_kill, heal_hero)

R = []
PNAME = {'Аурелія': 'Скарбниця Аурелії', 'Мортесса': 'Скарбниця Мортесси', 'Ферон': 'Скарбниця Ферона', 'Селестор': 'Скарбниця Селестора', 'Каліксар': 'Скарбниця Каліксара',
         'Нейтральні': 'Скарбниця Мандрівників'}
PFX = {'Аурелія': 'А', 'Мортесса': 'М', 'Ферон': 'Ф', 'Селестор': 'С', 'Каліксар': 'К', 'Нейтральні': 'Н'}


def rc(god, rarity, name, type_, cost, atk=0, hp=0, kws=(), text='', sub='', **fx):
    R.append(dict(god=god, rarity=rarity, name=name, type=type_, cost=cost, atk=atk, hp=hp, kws=tuple(kws), text=text,
                  sub=sub, n=1, **fx))


def beast(m):
    return 'Звір' in m.card.get('sub', '')


# ======================= ЯСНА =======================
rc('Аурелія', 'Р', 'Ветеранка сотні битв', 'creature', 2, 2, 2, ['Охоронець'], 'Охоронець. Клич: покличте Вартового.', 'Людина',
   bc=summon_n('Вартовий', 1))
rc('Аурелія', 'Р', 'Пілігрим світла', 'creature', 3, 3, 2, [],
   'Клич: дайте іншій дружній істоті Щит. Зцілення 2 вашому богові.', 'Людина',
   bc=lambda g, p, m: (g.give_shield(best_friend(g, p, m, lambda x: not x.shield)), g.heal(p, 2)))
rc('Аурелія', 'Р', 'Відплата Ордену', 'spell', 3, text='Завдайте 3 пошкодження істоті. Якщо вона загинула — дайте дружній істоті Щит.',
   spell=lambda g, p: (lambda t: (g.damage(p, t, 3 + p.spellpower(), spell=True),
                                   g.give_shield(best_friend(g, p, pred=lambda x: not x.shield)) if t.dead or t.hp <= 0 else None)
                       if t else None)(best_kill(g, p, 3 + p.spellpower()) or biggest_enemy(g, p)),
   can=lambda g, p: useful_kill(g, p, 3))
rc('Аурелія', 'Р', 'Щит перших лицарів', 'relic', 3, 0, 5, [],
   'Не атакує. На початку вашого ходу: дайте дружній істоті Щит, Міцність −1.', no_attack=True,
   sot=lambda g, p: (g.give_shield(best_friend(g, p, pred=lambda x: not x.shield)), p.relic.__setitem__('dur', p.relic['dur'] - 1))
   if any(not x.shield for x in friends(g, p)) else None)
rc('Аурелія', 'Р', 'Крилата кавалерія', 'creature', 5, 4, 3, ['Наскок', 'Щит'], 'Наскок. Щит. Клич: покличте Вартового.', 'Людина',
   bc=summon_n('Вартовий', 1))
rc('Аурелія', 'Р', 'Гімн Солмару', 'spell', 4, text='Зцілення 3 вашому богові. Усі ваші істоти отримують Зростання 1.',
   spell=lambda g, p: (g.heal(p, 3), [g.grow(x, 1) for x in friends(g, p)]), can=lambda g, p: len(friends(g, p)) >= 2)
rc('Аурелія', 'Л', 'Аурелія, Діва Битви', 'creature', 8, 7, 7, ['Охоронець', 'Щит'],
   'Охоронець. Щит. Клич: Зцілення 6 вашому богові. Усі інші ваші істоти отримують Щит.', 'Богиня',
   bc=lambda g, p, m: (g.heal(p, 6), [g.give_shield(x) for x in friends(g, p, m)]))
rc('Аурелія', 'Л', 'Колос Солмару', 'creature', 6, 5, 6, ['Охоронець'],
   'Охоронець. Щоразу, коли дружня істота втрачає Щит: завдайте 2 пошкодження ворожому богові.', 'Конструкт',
   on_shield_lost=lambda g, p, m, who: g.damage(p, p.opp, 2, src=m))
rc('Аурелія', 'Л', 'Корона Першого світла', 'relic', 5, 3, 3, ['Вампіризм'], 'Вампіризм. Після атаки вашого бога: покличте Вартового.',
   after_hero_attack=lambda g, p, t: g.summon(p, TOKENS['Вартовий'], token=True))

# ======================= МОРАНА =======================
rc('Мортесса', 'Р', 'Пряля кісток', 'creature', 2, 2, 3, [],
   'Щоразу, коли гине інша дружня істота (не жетон): покличте Кістяка.', 'Нежить',
   on_friend_dies=lambda g, p, m, who: g.summon(p, TOKENS['Кістяк'], token=True) if not who.token else None)
rc('Мортесса', 'Р', 'Вампір морозних ночей', 'creature', 3, 3, 3, ['Вампіризм'], 'Вампіризм. Передсмертний хрип: Приспати ворожу істоту.',
   'Нежить', dr=lambda g, p, m: (lambda t: g.freeze(t) if t else None)(biggest_enemy(g, p)))
rc('Мортесса', 'Р', 'Кров за кров', 'spell', 2, text='Ваш бог отримує 3 пошкодження. Знищте ворожу істоту з Атакою 5 або менше.',
   spell=lambda g, p: (g.hit_hero(p, 3), g.destroy(biggest_enemy(g, p, lambda m: m.atk(g) <= 5))),
   can=lambda g, p: p.hp > 10 and biggest_enemy(g, p, lambda m: m.atk(g) <= 5) is not None and
   biggest_enemy(g, p, lambda m: m.atk(g) <= 5).value(g) >= 6)
rc('Мортесса', 'Р', 'Склепова відьма', 'creature', 4, 3, 6, [],
   'Наприкінці вашого ходу: ваш бог отримує 1 пошкодження. Візьміть 1 карту.', 'Людина',
   eot=lambda g, p, m: (g.hit_hero(p, 1), g.draw(p)) if p.hp > 6 else None)
rc('Мортесса', 'Р', 'Вінець мертвих королів', 'relic', 2, 2, 3, [], 'Після атаки вашого бога: покличте Кістяка.',
   after_hero_attack=lambda g, p, t: g.summon(p, TOKENS['Кістяк'], token=True))
rc('Мортесса', 'Р', 'Біла чума', 'spell', 3,
   text='Завдайте 2 пошкодження всім істотам. Зцілення вашому богові: 1 за кожну загиблу ворожу істоту.',
   spell=lambda g, p: (lambda before: ([g.damage(p, x, 2 + p.spellpower(), spell=True) for pl in g.p for x in list(pl.board)],
                                       g.heal(p, sum(1 for x in before if x.dead or x.hp <= 0))))(list(enemies(g, p))),
   can=lambda g, p: sum(1 for m in enemies(g, p) if m.hp <= 2) >= 2 and sum(1 for m in friends(g, p) if m.hp <= 2) <= 1)
rc('Мортесса', 'Л', 'Мортесса Безсмертна', 'creature', 8, 7, 8, ['Вампіризм'],
   'Вампіризм. Клич: покличте з вашого Склепу до двох істот вартістю 4 або менше.', 'Богиня',
   bc=lambda g, p, m: [(p.grave.remove(c), g.summon(p, c)) for c in sorted(
       [c for c in p.grave if c['type'] == 'creature' and c['cost'] <= 4], key=lambda c: -c['cost'])[:2]])
rc('Мортесса', 'Л', 'Король під кригою', 'creature', 6, 5, 6, [], 'Клич: покличте трьох Кістяків.', 'Нежить',
   bc=summon_n('Кістяк', 3))
rc('Мортесса', 'Л', 'Вічний голод', 'spell', 5,
   text='Знищте всіх ворожих істот з Атакою 3 або менше. Ваш бог отримує 3 пошкодження.',
   spell=lambda g, p: ([g.destroy(m) for m in enemies(g, p) if m.atk(g) <= 3], g.hit_hero(p, 3)),
   can=lambda g, p: p.hp > 10 and sum(1 for m in enemies(g, p) if m.atk(g) <= 3) >= 3)

# ======================= ВОВКУН =======================
rc('Ферон', 'Р', 'Вовчиця-мати', 'creature', 4, 3, 4, [], 'Наприкінці вашого ходу: покличте Вовченя.', 'Звір',
   eot=summon_n('Вовченя', 1))
rc('Ферон', 'Р', 'Сивогривий вовк', 'creature', 2, 3, 2, ['Наскок'], 'Наскок. Зграя: також має Ривок.', 'Звір',
   bc=lambda g, p, m: m.kws.add('Ривок') if any(beast(x) for x in friends(g, p, m)) else None)
rc('Ферон', 'Р', 'Кров Лісу', 'spell', 2, text='Дружній Звір отримує Зростання 2. Візьміть 1 карту.',
   spell=lambda g, p: (g.grow(best_friend(g, p, pred=beast), 2), g.draw(p)),
   can=lambda g, p: best_friend(g, p, pred=beast) is not None)
rc('Ферон', 'Р', 'Плащ із вовчої шкури', 'relic', 3, 3, 3, [], 'Після атаки вашого бога: дружній Звір отримує Зростання 1.',
   after_hero_attack=lambda g, p, t: g.grow(best_friend(g, p, pred=beast), 1))
rc('Ферон', 'Р', 'Тур-велетень', 'creature', 5, 5, 6, ['Наскок'], 'Наскок. Зграя: +2 Атаки.', 'Звір', pack_bonus=2)
rc('Ферон', 'Р', 'Дикий гін', 'spell', 5,
   text='Покличте трьох Вовченят. Вони мають Наскок. Ваші Звірі отримують +1 Атаки до кінця ходу.',
   spell=lambda g, p: (summon_n('Вовченя', 3, ('Наскок',))(g, p),
                       [setattr(x, 'temp_atk', x.temp_atk + 1) for x in friends(g, p) if beast(x)]),
   can=lambda g, p: len(p.board) <= 3)
rc('Ферон', 'Л', 'Ферон, Владика Звірів', 'creature', 8, 7, 7, ['Ривок'], 'Ривок. Клич: усі інші ваші Звірі отримують Зростання 2.',
   'Бог', bc=lambda g, p, m: [g.grow(x, 2) for x in friends(g, p, m) if beast(x)])
rc('Ферон', 'Л', 'Дуб-праотець', 'creature', 7, 5, 10, ['Охоронець'],
   'Охоронець. Наприкінці вашого ходу: усі інші ваші істоти отримують Зростання 1.', 'Дух',
   eot=lambda g, p, m: [g.grow(x, 1) for x in friends(g, p, m)])
rc('Ферон', 'Л', 'Ікло Першого Вовка', 'relic', 3, 3, 3, [],
   'Щоразу, коли ви розігруєте Звіра: він отримує Наскок і Зростання 1.',
   on_beast_play=lambda g, p, m: (m.kws.add('Наскок'), g.grow(m, 1)))

# ======================= ЗОРЯН =======================
rc('Селестор', 'Р', 'Сова звіздаря', 'creature', 2, 2, 2, [], 'Чари +1. Передсмертний хрип: візьміть 1 карту.', 'Звір',
   chars=1, dr=lambda g, p, m: g.draw(p))
rc('Селестор', 'Р', 'Пастка часу', 'trap', 2, text='Пастка. Коли ворожа істота атакує: Приспати всіх ворожих істот.',
   trap_on='enemy_attacks', trap_cond=lambda g, o, m: True,
   trap=lambda g, o, m: [g.freeze(x) for x in o.opp.board])
rc('Селестор', 'Р', 'Чародійний вибух', 'spell', 3,
   text='Завдайте 2 пошкодження всім ворожим істотам. Якщо у вас є Чари — візьміть 1 карту.',
   spell=lambda g, p: (aoe_enemy(g, p, 2), g.draw(p) if p.spellpower() > 0 else None),
   can=lambda g, p: len(enemies(g, p)) >= 2)
rc('Селестор', 'Р', 'Астральний колос', 'creature', 5, 4, 6, ['Охоронець'], 'Охоронець. Ваші закляття коштують на 1 менше.',
   'Конструкт', spell_discount_minion=1)
rc('Селестор', 'Р', 'Плащ сузір\'їв', 'relic', 2, 0, 3, [],
   'Не атакує. Чари +2. Щоразу, коли ви розігруєте закляття: Міцність −1.', chars=2, on_spell_dur=True, no_attack=True)
rc('Селестор', 'Р', 'Лучник падучих зір', 'creature', 3, 3, 3, [], 'Клич: завдайте 2 пошкодження ворожій істоті.', 'Людина',
   bc=lambda g, p, m: dmg_minion(g, p, 2, spell=False))
rc('Селестор', 'Л', 'Селестор Всевидющий', 'creature', 8, 6, 7, [], 'Чари +2. Клич: візьміть 3 карти.', 'Бог',
   chars=2, bc=lambda g, p, m: g.draw(p, 3))
rc('Селестор', 'Л', 'Комета Кінця', 'spell', 8,
   text='Завдайте 6 пошкоджень ворожому богові та 3 — усім ворожим істотам.',
   spell=lambda g, p: (g.damage(p, p.opp, 6 + p.spellpower(), spell=True), aoe_enemy(g, p, 3)))
rc('Селестор', 'Л', 'Астральна вежа', 'relic', 4, 0, 4, [],
   'Не атакує. На початку вашого ходу: завдайте 2 пошкодження будь-якій цілі (з Чарами), Міцність −1.', no_attack=True,
   sot=lambda g, p: (dmg_any(g, p, 2), p.relic.__setitem__('dur', p.relic['dur'] - 1)))

# ======================= ЗВИЧАЙНІ (З) =======================
def _bc_dmg_any(n):
    return lambda g, p, m: dmg_any(g, p, n, spell=False)
def _freeze_big(g, p, m=None):
    t = biggest_enemy(g, p)
    if t: g.freeze(t)
def _has_enemy(g, p): return len(enemies(g, p)) > 0

# Аурелія
rc('Аурелія', 'З', 'Сестра ранкової служби', 'creature', 1, 1, 2, [], 'Клич: Зцілення 1 вашому богові.', 'Людина', bc=heal_hero(1))
rc('Аурелія', 'З', 'Вартова Золотих воріт', 'creature', 2, 1, 3, ['Охоронець'], 'Охоронець', 'Людина')
rc('Аурелія', 'З', 'Світлоносець Ордену', 'creature', 2, 2, 1, ['Щит'], 'Щит', 'Людина')
rc('Аурелія', 'З', 'Лучниця Сяйної стіни', 'creature', 3, 3, 2, [], 'Клич: завдайте 1 пошкодження будь-якій цілі.', 'Людина', bc=_bc_dmg_any(1))
rc('Аурелія', 'З', 'Лев храму Солмару', 'creature', 4, 3, 4, ['Охоронець'], 'Охоронець', 'Звір')
rc('Аурелія', 'З', 'Паладинка присяги', 'creature', 4, 3, 3, ['Щит'], 'Щит. Клич: Зцілення 3 вашому богові.', 'Людина', bc=heal_hero(3))
rc('Аурелія', 'З', 'Вершник полудня', 'creature', 5, 4, 4, ['Наскок', 'Щит'], 'Наскок. Щит.', 'Людина')
rc('Аурелія', 'З', 'Стіна щитів', 'spell', 2, text='Покличте двох Вартових.', spell=lambda g, p: summon_n('Вартовий', 2)(g, p),
   can=lambda g, p: len(p.board) <= 4)
rc('Аурелія', 'З', 'Удар Зорі', 'spell', 2, text='Завдайте 2 пошкодження істоті. Зцілення 2 вашому богові.',
   spell=lambda g, p: (dmg_minion(g, p, 2), g.heal(p, 2)), can=_has_enemy)
rc('Аурелія', 'З', 'Дар варти', 'spell', 1, text='Дружня істота отримує Щит. Візьміть 1 карту.',
   spell=lambda g, p: (g.give_shield(best_friend(g, p, pred=lambda x: not x.shield)), g.draw(p)),
   can=lambda g, p: any(not x.shield for x in friends(g, p)))
rc('Аурелія', 'З', 'Страж Небесних сходів', 'creature', 6, 5, 5, ['Охоронець'], 'Охоронець. Клич: дайте іншій дружній істоті Щит.', 'Небожитель',
   bc=lambda g, p, m: g.give_shield(best_friend(g, p, m, lambda x: not x.shield)))
rc('Аурелія', 'З', 'Ангел полуденного сонця', 'creature', 7, 6, 6, ['Щит', 'Вампіризм'], 'Щит. Вампіризм.', 'Небожитель')

# Мортесса
rc('Мортесса', 'З', 'Кістяк-мандрівець', 'creature', 1, 2, 2, [], '', 'Нежить')
rc('Мортесса', 'З', 'Могильник Морвену', 'creature', 2, 2, 2, [], 'Передсмертний хрип: покличте Кістяка.', 'Людина', dr=summon_n('Кістяк', 1))
rc('Мортесса', 'З', 'Примара хуртовини', 'creature', 2, 2, 3, [], 'Клич: накладіть Гниль на ворожу істоту.', 'Дух',
   bc=lambda g, p, m: (lambda t: g.add_rot(t) if t else None)(biggest_enemy(g, p, lambda x: not x.rot_on)))
rc('Мортесса', 'З', 'Ворон Морвену', 'creature', 3, 3, 3, [], 'Передсмертний хрип: візьміть 1 карту.', 'Звір', dr=lambda g, p, m: g.draw(p))
rc('Мортесса', 'З', 'Графиня опівночі', 'creature', 3, 3, 3, ['Вампіризм'], 'Вампіризм', 'Нежить')
rc('Мортесса', 'З', 'Лицар Вічної зими', 'creature', 4, 4, 4, ['Охоронець'], 'Охоронець', 'Нежить')
rc('Мортесса', 'З', 'Велет розритих могил', 'creature', 5, 5, 6, [], 'Передсмертний хрип: покличте двох Кістяків.', 'Нежить',
   dr=summon_n('Кістяк', 2))
rc('Мортесса', 'З', 'Подих інею', 'spell', 1, text='Завдайте 1 пошкодження ворожій істоті й Приспіть її.',
   spell=lambda g, p: (lambda t: (g.damage(p, t, 1 + p.spellpower(), spell=True), g.freeze(t)) if t else None)(biggest_enemy(g, p)),
   can=_has_enemy)
rc('Мортесса', 'З', 'Покіс душ', 'spell', 2, text='Завдайте 2 пошкодження ворожій істоті. Якщо вона загинула — покличте Кістяка.',
   spell=lambda g, p: (lambda t: (g.damage(p, t, 2 + p.spellpower(), spell=True),
                                   g.summon(p, TOKENS['Кістяк'], token=True) if t.dead or t.hp <= 0 else None) if t else None)
                      (best_kill(g, p, 2 + p.spellpower()) or biggest_enemy(g, p)),
   can=lambda g, p: useful_kill(g, p, 2))
rc('Мортесса', 'З', 'Договір мовчання', 'spell', 1, text='Ваш бог отримує 2 пошкодження. Візьміть 2 карти.',
   spell=lambda g, p: (g.hit_hero(p, 2), g.draw(p, 2)), can=lambda g, p: p.hp > 12 and len(p.hand) <= 6)
rc('Мортесса', 'З', 'Привид Сніжного склепу', 'creature', 6, 5, 5, ['Вампіризм'], 'Вампіризм. Клич: Приспати ворожу істоту.', 'Дух', bc=_freeze_big)
rc('Мортесса', 'З', 'Дракон хуртовини', 'creature', 7, 6, 6, [], 'Клич: завдайте 2 пошкодження всім ворожим істотам.', 'Нежить',
   bc=lambda g, p, m: aoe_enemy(g, p, 2, spell=False))

# Ферон
rc('Ферон', 'З', 'Вовк праліса', 'creature', 1, 2, 2, [], '', 'Звір')
rc('Ферон', 'З', 'Рись-тінь', 'creature', 2, 3, 1, ['Наскок'], 'Наскок', 'Звір')
rc('Ферон', 'З', 'Кабан-іклань', 'creature', 2, 3, 3, [], '', 'Звір')
rc('Ферон', 'З', 'Бура ведмедиця гаю', 'creature', 3, 2, 5, ['Охоронець'], 'Охоронець', 'Звір')
rc('Ферон', 'З', 'Ловчий Дикого гону', 'creature', 3, 3, 3, [], 'Клич: дружній Звір отримує Зростання 1.', 'Людина',
   bc=lambda g, p, m: (lambda t: g.grow(t, 1) if t else None)(best_friend(g, p, m, beast)))
rc('Ферон', 'З', 'Вовк нічної зграї', 'creature', 4, 3, 3, [], 'Клич: покличте двох Вовченят.', 'Звір', bc=summon_n('Вовченя', 2))
rc('Ферон', 'З', 'Лось туманних боліт', 'creature', 5, 5, 5, ['Наскок'], 'Наскок', 'Звір')
rc('Ферон', 'З', 'Сурма зграї', 'spell', 2, text='Покличте двох Вовченят.', spell=lambda g, p: summon_n('Вовченя', 2)(g, p),
   can=lambda g, p: len(p.board) <= 4)
rc('Ферон', 'З', 'Сила ікла', 'spell', 1, text='Дружня істота отримує Зростання 2.',
   spell=lambda g, p: (lambda t: g.grow(t, 2) if t else None)(best_friend(g, p)), can=lambda g, p: len(friends(g, p)) > 0)
rc('Ферон', 'З', 'Розтерзати', 'spell', 2, text='Завдайте 2 пошкодження ворожій істоті й накладіть Кровотечу.',
   spell=lambda g, p: (lambda t: (g.damage(p, t, 2 + p.spellpower(), spell=True), g.add_bleed(t)) if t else None)(
       best_kill(g, p, 2 + p.spellpower()) or biggest_enemy(g, p)),
   can=lambda g, p: biggest_enemy(g, p) is not None)
rc('Ферон', 'З', 'Ведмідь глибоких печер', 'creature', 6, 6, 6, ['Охоронець'], 'Охоронець', 'Звір')
rc('Ферон', 'З', 'Великий альфа', 'creature', 7, 6, 6, ['Ривок'], 'Ривок. Клич: покличте Вовченя.', 'Звір', bc=summon_n('Вовченя', 1))

# Селестор
rc('Селестор', 'З', 'Підмайстер зоряра', 'creature', 1, 1, 2, [], 'Чари +1', 'Людина', chars=1)
rc('Селестор', 'З', 'Астролог Срібної вежі', 'creature', 2, 2, 1, [], 'Клич: візьміть 1 карту.', 'Людина', bc=lambda g, p, m: g.draw(p))
rc('Селестор', 'З', 'Рунний голем', 'creature', 2, 1, 4, ['Охоронець'], 'Охоронець', 'Конструкт')
rc('Селестор', 'З', "Стріла сузір'я", 'spell', 1, text='Завдайте 2 пошкодження будь-якій цілі.', spell=lambda g, p: dmg_any(g, p, 2))
rc('Селестор', 'З', 'Чародійка грози', 'creature', 3, 2, 3, [], 'Щоразу, коли ви розігруєте закляття: ця істота отримує Зростання 1.',
   'Людина', on_spell=lambda g, p, m: g.grow(m, 1))
rc('Селестор', 'З', 'Маг Місячного серпа', 'creature', 4, 3, 4, [], 'Чари +1. Клич: завдайте 1 пошкодження всім ворожим істотам.', 'Людина',
   chars=1, bc=lambda g, p, m: aoe_enemy(g, p, 1, spell=False))
rc('Селестор', 'З', 'Вир ефіру', 'spell', 2, text='Візьміть 2 карти.', spell=lambda g, p: g.draw(p, 2), can=lambda g, p: len(p.hand) <= 6)
rc('Селестор', 'З', 'Зоряний вогонь', 'spell', 4, text='Завдайте 5 пошкоджень істоті й накладіть Опік 2.',
   spell=lambda g, p: (lambda t: (g.damage(p, t, 5 + p.spellpower(), spell=True), g.add_burn(t, 2)) if t else None)(
       best_kill(g, p, 5 + p.spellpower()) or biggest_enemy(g, p)),
   can=lambda g, p: biggest_enemy(g, p) is not None)
rc('Селестор', 'З', 'Дощ метеорів', 'spell', 5, text='Завдайте 3 пошкодження всім ворожим істотам.',
   spell=lambda g, p: aoe_enemy(g, p, 3), can=lambda g, p: len(enemies(g, p)) >= 2)
rc('Селестор', 'З', 'Голем небосхилу', 'creature', 5, 4, 5, ['Охоронець'], 'Охоронець. Чари +1', 'Конструкт', chars=1)
rc('Селестор', 'З', 'Архімаг півночі', 'creature', 6, 4, 6, [], 'Чари +2. Клич: візьміть 1 карту.', 'Людина', chars=2, bc=lambda g, p, m: g.draw(p))
rc('Селестор', 'З', "Дракон сузір'їв", 'creature', 7, 6, 6, [], 'Клич: завдайте 3 пошкодження будь-якій цілі.', 'Дракон',
   bc=_bc_dmg_any(3))


# =====================================================================
# СКАРБНИЦЯ 2 (2026-12-04): нові механіки — Надмір, Посилення N, Сум'яття, Перетворення.
# Додано В КІНЕЦЬ кожної рідкості, тож старі ID (АЗ-01…) не змінились.
# =====================================================================
import cards as _C

CONF = "Сум'яття"


def evolve(g, p, m, up, god=None):
    """Перетворити дружню істоту на випадкову істоту свого бога (або god), що коштує на `up` більше (або найближчу дешевшу)."""
    if m is None:
        return
    base = m.card.get('cost', 0)
    pool = [c for c in _C.CARDS if c['type'] == 'creature' and _C.PACKS[c['pack']][0] == (god or p.god)]
    for d in range(up, 0, -1):
        opts = [c for c in pool if c['cost'] == base + d]
        if opts:
            return g.transform(m, g.rng.choice(opts), token=False)


def hex_to(tok):
    """Перетворити ворожу істоту на жетон (ціль — найцінніша або обрана гравцем)."""
    return lambda g, p: g.transform(biggest_enemy(g, p), TOKENS[tok])


def emp(n, base, extra=None):
    """Клич із Посиленням: base(g,p,m) завжди, extra(g,p,m) — якщо Посилення спрацювало."""
    def f(g, p, m):
        if base:
            base(g, p, m)
        if extra and g.empowered:
            extra(g, p, m)
    return f


def confuse(m):
    if m is not None and not m.dead:
        m.kws.add(CONF)


def _big_enemy(n):
    return lambda g, p: biggest_enemy(g, p) is not None and biggest_enemy(g, p).value(g) >= n


def _dmg_pick(n):
    """Пошкодження ворожій істоті: вбити, якщо можна, інакше найбільшу."""
    return lambda g, p: (lambda t: g.damage(p, t, n + p.spellpower(), spell=True) if t else None)(
        best_kill(g, p, n + p.spellpower()) or biggest_enemy(g, p))


# ----------------------------- АУРЕЛІЯ -----------------------------
rc('Аурелія', 'З', 'Новобранка світанку', 'creature', 1, 1, 2, [], 'Посилення 2: отримує Щит.', 'Людина', emp=2,
   bc=emp(2, None, lambda g, p, m: g.give_shield(m)))
rc('Аурелія', 'З', 'Кара полудня', 'spell', 2, text='Завдайте 2 пошкодження ворожій істоті. Посилення 3: натомість 4.', emp=3,
   spell=lambda g, p: _dmg_pick(4 if g.empowered else 2)(g, p), can=_has_enemy)
rc('Аурелія', 'З', 'Лицар-таран', 'creature', 3, 3, 3, ['Надмір'], 'Надмір', 'Людина')
rc('Аурелія', 'З', 'Сяйний вершник', 'creature', 4, 4, 3, ['Наскок', 'Надмір'], 'Наскок. Надмір.', 'Людина')
rc('Аурелія', 'З', 'Сповідниця Зорі', 'creature', 3, 2, 4, [],
   'Клич: Зцілення 2 вашому богові. Посилення 3: ще й дайте іншій дружній істоті Щит.', 'Людина', emp=3,
   bc=emp(3, lambda g, p, m: g.heal(p, 2), lambda g, p, m: g.give_shield(best_friend(g, p, m, lambda x: not x.shield))))
rc('Аурелія', 'З', 'Покаяння', 'spell', 3, text='Перетворіть ворожу істоту на Вартового (1/3, Охоронець).',
   spell=hex_to('Вартовий'), can=_big_enemy(7))
rc('Аурелія', 'З', 'Ангел-збивач', 'creature', 5, 5, 5, ['Надмір'], 'Надмір. Посилення 3: отримує Щит.', 'Небожитель', emp=3,
   bc=emp(3, None, lambda g, p, m: g.give_shield(m)))
rc('Аурелія', 'Р', 'Палаючий хрестоносець', 'creature', 4, 4, 4, ['Надмір', 'Вампіризм'], 'Надмір. Вампіризм.', 'Людина')
rc('Аурелія', 'Р', 'Вирок світла', 'spell', 3, text='Знищте ворожу істоту з Атакою 3 або менше. Посилення 4: будь-яку ворожу істоту.',
   emp=4, spell=lambda g, p: g.destroy(biggest_enemy(g, p, (lambda m: True) if g.empowered else (lambda m: m.atk(g) <= 3))),
   can=lambda g, p: biggest_enemy(g, p, lambda m: m.atk(g) <= 3 or g.spent(p) >= 4) is not None)
rc('Аурелія', 'Р', 'Сліпий фанатик', 'creature', 3, 4, 5, [CONF], "Сум'яття. Клич: Зцілення 2 вашому богові.", 'Людина',
   bc=heal_hero(2))
rc('Аурелія', 'Р', 'Світле переродження', 'spell', 2, text='Перетворіть дружню істоту на випадкову істоту Аурелії, що коштує на 2 більше.',
   spell=lambda g, p: evolve(g, p, worst_friend(g, p), 2), can=lambda g, p: len(friends(g, p)) > 0)
rc('Аурелія', 'Л', 'Аурелія, Меч Світанку', 'creature', 6, 5, 6, ['Щит', 'Надмір'],
   'Щит. Надмір. Посилення 3: усі ваші інші істоти отримують Щит і Надмір.', 'Богиня', emp=3,
   bc=emp(3, None, lambda g, p, m: [(g.give_shield(x), x.kws.add('Надмір')) for x in friends(g, p, m)]))

# ----------------------------- МОРТЕССА -----------------------------
rc('Мортесса', 'З', 'Збожеволілий гуль', 'creature', 2, 4, 3, [CONF], "Сум'яття", 'Нежить')
rc('Мортесса', 'З', 'Кістяний таран', 'creature', 3, 3, 3, ['Надмір'], 'Надмір. Передсмертний хрип: покличте Кістяка.', 'Нежить',
   dr=summon_n('Кістяк', 1))
rc('Мортесса', 'З', 'Шепіт могили', 'spell', 1, text='Ваш бог отримує 1 пошкодження. Візьміть 1 карту. Посилення 2: візьміть 2.', emp=2,
   spell=lambda g, p: (g.hit_hero(p, 1), g.draw(p, 2 if g.empowered else 1)), can=lambda g, p: p.hp > 8 and len(p.hand) <= 7)
rc('Мортесса', 'З', 'Прокляття кісток', 'spell', 3, text='Перетворіть ворожу істоту на Кістяка (1/1).',
   spell=hex_to('Кістяк'), can=_big_enemy(6))
rc('Мортесса', 'З', 'Пожирач трупів', 'creature', 4, 4, 5, [], 'Посилення 3: Зростання 2.', 'Нежить', emp=3,
   bc=emp(3, None, lambda g, p, m: g.grow(m, 2)))
rc('Мортесса', 'З', 'Чумна маячня', 'spell', 1, text="Ворожа істота отримує Сум'яття й Гниль.",
   spell=lambda g, p: (lambda t: (confuse(t), g.add_rot(t)) if t and not g.warded(t) else None)(biggest_enemy(g, p)),
   can=_big_enemy(6))
rc('Мортесса', 'З', 'Морозний безумець', 'creature', 5, 6, 6, [CONF, 'Вампіризм'], "Сум'яття. Вампіризм.", 'Нежить')
rc('Мортесса', 'З', 'Кістяна ватага', 'spell', 2, text='Покличте двох Кістяків. Посилення 2: трьох.', emp=2,
   spell=lambda g, p: summon_n('Кістяк', 3 if g.empowered else 2)(g, p), can=lambda g, p: len(p.board) <= 4)
rc('Мортесса', 'Р', 'Жнець надміру', 'creature', 4, 5, 3, ['Надмір'],
   'Надмір. Щоразу, коли Надмір цієї істоти влучає у ворожого бога: покличте Кістяка.', 'Нежить',
   on_overkill=lambda g, p, m, ex: g.summon(p, TOKENS['Кістяк'], token=True))
rc('Мортесса', 'Р', 'Кривава жертва', 'spell', 2,
   text='Ваш бог отримує 2 пошкодження. Перетворіть дружню істоту на випадкову істоту Мортесси, що коштує на 3 більше.',
   spell=lambda g, p: (g.hit_hero(p, 2), evolve(g, p, worst_friend(g, p), 3)), can=lambda g, p: p.hp > 8 and len(friends(g, p)) > 0)
rc('Мортесса', 'Р', 'Навіжений ліч', 'creature', 4, 3, 5, [], 'Посилення 3: перетворіть ворожу істоту на Кістяка.', 'Нежить', emp=3,
   bc=emp(3, None, lambda g, p, m: g.transform(biggest_enemy(g, p), TOKENS['Кістяк'])))
rc('Мортесса', 'Л', 'Мортесса, Пані Безумства', 'creature', 7, 6, 7, [], "Клич: усі ворожі істоти отримують Сум'яття й Гниль.", 'Богиня',
   bc=lambda g, p, m: [(confuse(x), g.add_rot(x)) for x in enemies(g, p) if not g.warded(x)])

# ----------------------------- ФЕРОН -----------------------------
rc('Ферон', 'З', 'Скажений борсук', 'creature', 1, 3, 2, [CONF], "Сум'яття", 'Звір')
rc('Ферон', 'З', 'Ікласта рись', 'creature', 2, 3, 2, ['Наскок', 'Надмір'], 'Наскок. Надмір.', 'Звір')
rc('Ферон', 'З', 'Вепр-проломник', 'creature', 3, 4, 3, ['Надмір'], 'Надмір', 'Звір')
rc('Ферон', 'З', 'Поклик хижака', 'spell', 1, text='Дружня істота отримує +2 Атаки на цей хід і Надмір.',
   spell=lambda g, p: (lambda t: (setattr(t, 'temp_atk', t.temp_atk + 2), t.kws.add('Надмір')) if t else None)(best_friend(g, p)),
   can=lambda g, p: any(m.can_attack() for m in friends(g, p)))
rc('Ферон', 'З', 'Вовк-ватажок', 'creature', 4, 3, 4, [], 'Клич: покличте Вовченя. Посилення 3: двох.', 'Звір', emp=3,
   bc=lambda g, p, m: summon_n('Вовченя', 2 if g.empowered else 1)(g, p))
rc('Ферон', 'З', 'Дика еволюція', 'spell', 1, text='Перетворіть дружню істоту на випадкову істоту Ферона, що коштує на 2 більше.',
   spell=lambda g, p: evolve(g, p, worst_friend(g, p), 2), can=lambda g, p: len(friends(g, p)) > 0)
rc('Ферон', 'З', 'Шалений ведмідь', 'creature', 5, 7, 6, [CONF], "Сум'яття", 'Звір')
rc('Ферон', 'Р', 'Носоріг-руйнівник', 'creature', 5, 6, 4, ['Ривок', 'Надмір'], 'Ривок. Надмір.', 'Звір')
rc('Ферон', 'Р', 'Вовчий гнів', 'spell', 2, text='Ваші Звірі отримують +2 Атаки на цей хід. Посилення 3: ще й Надмір.', emp=3,
   spell=lambda g, p: [(setattr(x, 'temp_atk', x.temp_atk + 2), x.kws.add('Надмір') if g.empowered else None)
                       for x in friends(g, p) if beast(x)],
   can=lambda g, p: sum(1 for x in friends(g, p) if beast(x) and x.can_attack()) >= 2)
rc('Ферон', 'Р', 'Перевертень повного місяця', 'creature', 3, 3, 4, [], 'Посилення 3: Зростання 3.', 'Звір', emp=3,
   bc=emp(3, None, lambda g, p, m: g.grow(m, 3)))
rc('Ферон', 'Р', 'Чари звіролова', 'spell', 3, text='Перетворіть ворожу істоту на Вовченя (1/1).',
   spell=hex_to('Вовченя'), can=_big_enemy(6))
rc('Ферон', 'Л', 'Ферон, Батько Ікла', 'creature', 6, 6, 6, ['Ривок', 'Надмір'], 'Ривок. Надмір. Ваші інші Звірі мають Надмір.', 'Бог',
   aura_overkill=True)

# ----------------------------- СЕЛЕСТОР -----------------------------
rc('Селестор', 'З', 'Учень хаосу', 'creature', 1, 2, 3, [CONF], "Сум'яття", 'Людина')
rc('Селестор', 'З', 'Іскра підсилення', 'spell', 1, text='Завдайте 1 пошкодження будь-якій цілі. Посилення 2: натомість 3.', emp=2,
   spell=lambda g, p: dmg_any(g, p, 3 if g.empowered else 1))
rc('Селестор', 'З', 'Зоряний шукач', 'creature', 2, 2, 2, [], 'Посилення 2: візьміть 1 карту.', 'Людина', emp=2,
   bc=emp(2, None, lambda g, p, m: g.draw(p)))
rc('Селестор', 'З', "Жаб'яче прокляття", 'spell', 3, text='Перетворіть ворожу істоту на Зачаровану жабу (1/1).',
   spell=hex_to('Жаба'), can=_big_enemy(6))
rc('Селестор', 'З', 'Нестабільний елементаль', 'creature', 3, 5, 4, [CONF], "Сум'яття", 'Елементаль')
rc('Селестор', 'З', 'Ланцюгова блискавка', 'spell', 4, text='Завдайте 2 пошкодження всім ворожим істотам. Посилення 4: натомість 3.',
   emp=4, spell=lambda g, p: aoe_enemy(g, p, 3 if g.empowered else 2), can=lambda g, p: len(enemies(g, p)) >= 2)
rc('Селестор', 'З', 'Вогняний голем', 'creature', 5, 5, 5, ['Надмір'], 'Надмір. Чари +1', 'Елементаль', chars=1)
rc('Селестор', 'З', 'Вихор безладу', 'spell', 2, text="Усі ворожі істоти отримують Сум'яття. Візьміть 1 карту.",
   spell=lambda g, p: ([confuse(x) for x in enemies(g, p) if not g.warded(x)], g.draw(p)),
   can=lambda g, p: sum(1 for x in enemies(g, p) if x.has('Охоронець')) > 0 or len(enemies(g, p)) >= 3)
rc('Селестор', 'Р', 'Чарівник-перетворювач', 'creature', 4, 4, 4, [], 'Посилення 2: перетворіть ворожу істоту на Зачаровану жабу.',
   'Людина', emp=2, bc=emp(2, None, lambda g, p, m: g.transform(biggest_enemy(g, p), TOKENS['Жаба'])))
rc('Селестор', 'Р', 'Перекручення', 'spell', 2, text='Перетворіть дружню істоту на випадкову істоту Селестора, що коштує на 3 більше.',
   spell=lambda g, p: evolve(g, p, worst_friend(g, p), 3), can=lambda g, p: len(friends(g, p)) > 0)
rc('Селестор', 'Р', 'Архімаг підсилення', 'creature', 5, 4, 5, [], 'Чари +1. Посилення 3: візьміть 2 карти.', 'Людина', chars=1,
   emp=3, bc=emp(3, None, lambda g, p, m: g.draw(p, 2)))
rc('Селестор', 'Л', 'Селестор, Майстер Метаморфоз', 'creature', 7, 5, 5, [], 'Клич: перетворіть усі ворожі істоти на Зачарованих жаб.',
   'Бог', bc=lambda g, p, m: [g.transform(x, TOKENS['Жаба']) for x in list(enemies(g, p))])


# =====================================================================
# СКАРБНИЦЯ 3 (2026-12-04): ідеї з концепту expansion.py, переведені на чинні правила,
# + нейтральна «Скарбниця Мандрівників» (випадає за будь-якого бога).
# =====================================================================
NEU = 'Нейтральні'
W3_START = len(R)        # з цього індексу — карти Скарбниці 3


def _orig_best_friend(*a, **k):
    return best_friend(*a, **k)


def _hurt_friend(g, p, m=None):
    return best_friend(g, p, m, lambda x: x.dmg > 0)


def _plus(m, a, h):
    """+a Атаки / +h здоров'я назавжди (через базові значення)."""
    if m is not None and not m.dead:
        m.base_atk += a
        m.base_hp += h


def _freeze_target(g, p, a, t):
    if isinstance(t, Minion) and not t.dead and t.hp > 0:
        g.freeze(t)


from engine import Minion  # noqa: E402

# ----------------------------- АУРЕЛІЯ -----------------------------
rc('Аурелія', 'З', 'Ранкова послушниця', 'creature', 1, 1, 2, [], 'Клич: Зцілення 2 дружній істоті.', 'Людина',
   bc=lambda g, p, m: (lambda t: g.heal(t, 2) if t else None)(_hurt_friend(g, p, m)))
rc('Аурелія', 'З', 'Вартова портику', 'creature', 2, 1, 4, ['Охоронець', 'Броня'], 'Охоронець. Броня 1.', 'Людина', armor=1)
rc('Аурелія', 'З', 'Ангел-посланець', 'creature', 2, 2, 1, ['Щит'], 'Щит. Передсмертний хрип: візьміть 1 карту.', 'Небожитель',
   dr=lambda g, p, m: g.draw(p))
rc('Аурелія', 'З', 'Світлий мечник', 'creature', 3, 3, 2, ['Щит', 'Лють'], 'Щит. Лють.', 'Людина')
rc('Аурелія', 'З', 'Монах-цілитель', 'creature', 3, 2, 3, [], 'Наприкінці вашого ходу: Зцілення 2 пошкодженій дружній істоті.', 'Людина',
   eot=lambda g, p, m: (lambda t: g.heal(t, 2) if t else None)(_orig_best_friend(g, p, None, lambda x: x.dmg > 0)))
rc('Аурелія', 'З', 'Світло зорі', 'spell', 1, text="Дружня істота отримує +1 Атаки і +2 здоров'я.",
   spell=lambda g, p: _plus(best_friend(g, p), 1, 2), can=lambda g, p: len(friends(g, p)) > 0)
rc('Аурелія', 'З', 'Святе слово', 'spell', 2, text='Прокляти ворожу істоту. Зцілення 2 вашому богові. Візьміть 1 карту.',
   spell=lambda g, p: (g.silence(biggest_enemy(g, p)) if biggest_enemy(g, p) else None, g.heal(p, 2), g.draw(p)), can=_big_enemy(5))
rc('Аурелія', 'Р', 'Світлий вирок', 'spell', 3, text='Знищте ворожу істоту. Її власник бере 1 карту.',
   spell=lambda g, p: (lambda t: (g.destroy(t), g.draw(p.opp)) if t else None)(biggest_enemy(g, p)), can=_big_enemy(7))
rc('Аурелія', 'Р', 'Освячення', 'spell', 2, text='Дружня істота отримує Зростання 2. Якщо в неї є Щит — Зростання 3.',
   spell=lambda g, p: (lambda t: g.grow(t, 3 if t.shield else 2) if t else None)(best_friend(g, p)),
   can=lambda g, p: len(friends(g, p)) > 0)
rc('Аурелія', 'Р', 'Небесний суддя', 'creature', 7, 6, 6, [], 'Клич: знищте всіх ворожих істот з Атакою 6 або більше.', 'Небожитель',
   bc=lambda g, p, m: [g.destroy(x) for x in enemies(g, p) if x.atk(g) >= 6])
rc('Аурелія', 'Р', 'Божественний щит', 'spell', 2, text='Усі ваші істоти отримують Щит.',
   spell=lambda g, p: [g.give_shield(x) for x in friends(g, p)], can=lambda g, p: sum(1 for x in friends(g, p) if not x.shield) >= 3)
rc('Аурелія', 'Л', 'Перша Паладинка', 'creature', 6, 5, 5, ['Щит', 'Ривок'],
   'Щит. Ривок. Щоразу, коли атакує: дайте Щит усім іншим вашим істотам.', 'Людина',
   on_attack=lambda g, p, a, t: [g.give_shield(x) for x in friends(g, p, a)])

# ----------------------------- МОРТЕССА -----------------------------
rc('Мортесса', 'З', 'Склепний сторож', 'creature', 1, 1, 2, [], 'Передсмертний хрип: покличте Кістяка.', 'Нежить', dr=summon_n('Кістяк', 1))
rc('Мортесса', 'З', 'Тіньовий кіт', 'creature', 2, 3, 1, ['Тінь'], 'Тінь', 'Звір')
rc('Мортесса', 'З', 'Кістяний лучник', 'creature', 2, 2, 2, [], 'Клич: завдайте 1 пошкодження ворожій істоті.', 'Нежить',
   bc=lambda g, p, m: (lambda t: g.damage(p, t, 1) if t else None)(best_kill(g, p, 1) or biggest_enemy(g, p)))
rc('Мортесса', 'З', 'Упир-трупоїд', 'creature', 3, 3, 3, [], 'Щоразу, коли гине інша дружня істота: Зростання 1.', 'Нежить',
   on_friend_dies=lambda g, p, m, who: g.grow(m, 1))
rc('Мортесса', 'З', 'Зимова кобра', 'creature', 3, 2, 3, ['Смертоносність'], 'Смертоносність', 'Звір')
rc('Мортесса', 'З', 'Мерзлий велетень', 'creature', 5, 4, 6, [], 'Після атаки: Приспати ціль.', 'Нежить', after_attack=_freeze_target)
rc('Мортесса', 'З', 'Похоронний дзвін', 'spell', 2, text="Знищте ворожу істоту зі здоров'ям 2 або менше.",
   spell=lambda g, p: g.destroy(biggest_enemy(g, p, lambda x: x.hp <= 2)),
   can=lambda g, p: biggest_enemy(g, p, lambda x: x.hp <= 2 and not x.shield) is not None)
rc('Мортесса', 'Р', 'Банші-плакальниця', 'creature', 4, 3, 3, [], 'Передсмертний хрип: завдайте 2 пошкодження всім ворожим істотам.', 'Дух',
   dr=lambda g, p, m: aoe_enemy(g, p, 2, spell=False))
rc('Мортесса', 'Р', 'Тіньова вбивця', 'creature', 3, 4, 2, ['Тінь', 'Смертоносність'], 'Тінь. Смертоносність.', 'Людина')
rc('Мортесса', 'Р', 'Чумний бочонок', 'creature', 2, 0, 3, ['Охоронець'], 'Охоронець. Передсмертний хрип: накладіть Гниль на всіх ворожих істот.', 'Конструкт',
   dr=lambda g, p, m: [g.add_rot(x) for x in enemies(g, p)])
rc('Мортесса', 'Р', 'Вічний спокій', 'spell', 3, text='Ваш бог отримує 2 пошкодження. Знищте ворожу істоту.',
   spell=lambda g, p: (g.hit_hero(p, 2), g.destroy(biggest_enemy(g, p))), can=lambda g, p: p.hp > 8 and _big_enemy(7)(g, p))
rc('Мортесса', 'Л', 'Вершник Чуми', 'creature', 6, 5, 5, ['Наскок'], 'Наскок. На початку вашого ходу: накладіть Гниль на всіх ворожих істот.',
   'Нежить', sot=lambda g, p, m: [g.add_rot(x) for x in enemies(g, p)])

# ----------------------------- ФЕРОН -----------------------------
rc('Ферон', 'З', 'Лисиця-хитрунка', 'creature', 1, 2, 1, ['Тінь'], 'Тінь', 'Звір')
rc('Ферон', 'З', 'Дикий кіт', 'creature', 2, 2, 2, ['Наскок'], 'Наскок. Зграя: +1 Атаки.', 'Звір', pack_bonus=1)
rc('Ферон', 'З', 'Яструб', 'creature', 2, 2, 1, ['Ривок'], 'Ривок', 'Звір')
rc('Ферон', 'З', 'Дріада', 'creature', 3, 3, 4, [], 'Наприкінці вашого ходу: Зцілення 2 пошкодженому дружньому Звірові.', 'Дух',
   eot=lambda g, p, m: (lambda t: g.heal(t, 2) if t else None)(_orig_best_friend(g, p, None, lambda x: x.dmg > 0 and beast(x))))
rc('Ферон', 'З', 'Вовк-одинак', 'creature', 3, 4, 3, ['Лють'], 'Лють', 'Звір')
rc('Ферон', 'З', 'Заплутати', 'spell', 2, text='Приспати ворожу істоту. Дружня істота отримує Зростання 1.',
   spell=lambda g, p: (g.freeze(biggest_enemy(g, p)) if biggest_enemy(g, p) else None, g.grow(_orig_best_friend(g, p), 1)),
   can=lambda g, p: _has_enemy(g, p) and len(friends(g, p)) > 0)
rc('Ферон', 'З', 'Бурий ведмідь', 'creature', 4, 4, 5, [], '', 'Звір')
rc('Ферон', 'Р', 'Зубр-тараноголов', 'creature', 5, 5, 5, ['Наскок', 'Лють'], 'Наскок. Лють.', 'Звір')
rc('Ферон', 'Р', 'Сова-нічниця', 'creature', 2, 1, 2, ['Тінь'], 'Тінь. Передсмертний хрип: візьміть 1 карту.', 'Звір',
   dr=lambda g, p, m: g.draw(p))
rc('Ферон', 'Р', 'Вітер у кронах', 'spell', 2, text='Поверніть ворожу істоту вартістю 3 або менше до руки власника.',
   spell=lambda g, p: (lambda t: g.bounce(t) if t else None)(biggest_enemy(g, p, lambda x: x.card.get('cost', 0) <= 3)),
   can=lambda g, p: biggest_enemy(g, p, lambda x: x.card.get('cost', 0) <= 3 and x.value(g) >= 5) is not None)
rc('Ферон', 'Р', 'Древній мамонт', 'creature', 7, 7, 8, ['Наскок'], 'Наскок. Клич: завдайте 2 пошкодження всім іншим істотам.', 'Звір',
   bc=lambda g, p, m: [g.damage(p, x, 2) for pl in (p, p.opp) for x in list(pl.board) if x is not m and not x.dead])
rc('Ферон', 'Л', 'Лісовий Змій', 'creature', 8, 9, 9, ['Тінь', 'Смертоносність'], 'Тінь. Смертоносність.', 'Звір')

# ----------------------------- СЕЛЕСТОР -----------------------------
rc('Селестор', 'З', 'Чарівна сова', 'creature', 2, 2, 3, ['Тінь'], 'Тінь. Чари +1', 'Звір', chars=1)
rc('Селестор', 'З', 'Учень вежі', 'creature', 2, 2, 3, [], 'Клич: Приспати ворожу істоту з Атакою 2 або менше.', 'Людина',
   bc=lambda g, p, m: (lambda t: g.freeze(t) if t else None)(biggest_enemy(g, p, lambda x: x.atk(g) <= 2)))
rc('Селестор', 'З', 'Вітряний дух', 'creature', 3, 3, 3, ['Наскок'], 'Наскок', 'Дух')
rc('Селестор', 'З', 'Арканний голем', 'creature', 5, 4, 6, [], 'Чари +1', 'Конструкт', chars=1)
rc('Селестор', 'З', 'Магічна ракета', 'spell', 2, text='Завдайте 1 пошкодження будь-якій цілі. Візьміть 1 карту.',
   spell=lambda g, p: (dmg_any(g, p, 1), g.draw(p)))
rc('Селестор', 'З', "Чародійний бар'єр", 'spell', 2, text="Дружня істота отримує Щит і +2 здоров'я.",
   spell=lambda g, p: (lambda t: (g.give_shield(t), _plus(t, 0, 2)) if t else None)(best_friend(g, p)),
   can=lambda g, p: len(friends(g, p)) > 0)
rc('Селестор', 'З', 'Ясновидіння', 'spell', 2, text='Передбачення 2, потім ще раз Передбачення 2.',
   spell=lambda g, p: (foresee(2)(g, p), foresee(2)(g, p)), can=lambda g, p: len(p.hand) <= 7)
rc('Селестор', 'Р', 'Морозний маг', 'creature', 4, 3, 5, [], 'Чари +1. Після атаки: Приспати ціль.', 'Людина', chars=1,
   after_attack=_freeze_target)
rc('Селестор', 'Р', 'Палаюча сфера', 'spell', 4, text='Завдайте 6 пошкоджень ворожій істоті.',
   spell=_dmg_pick(6), can=_big_enemy(6))
rc('Селестор', 'Р', 'Шторм-титан', 'creature', 7, 6, 6, [], 'Клич: завдайте 2 пошкодження всім ворожим істотам.', 'Елементаль',
   bc=lambda g, p, m: aoe_enemy(g, p, 2, spell=False))
rc('Селестор', 'Р', 'Кристальна вежа', 'creature', 3, 1, 6, ['Охоронець'], 'Охоронець. Чари +1.', 'Конструкт', chars=1)
rc('Селестор', 'Л', 'Повелитель льоду', 'creature', 6, 5, 6, [], 'Клич: Приспати всіх ворожих істот.', 'Елементаль',
   bc=lambda g, p, m: [g.freeze(x) for x in enemies(g, p)])

# ----------------------------- НЕЙТРАЛЬНІ (Скарбниця Мандрівників) -----------------------------
rc(NEU, 'З', 'Мандрівна найманка', 'creature', 1, 2, 1, ['Наскок'], 'Наскок', 'Людина')
rc(NEU, 'З', 'Шукач скарбів', 'creature', 2, 2, 2, [], 'Передсмертний хрип: візьміть 1 карту.', 'Людина', dr=lambda g, p, m: g.draw(p))
rc(NEU, 'З', 'Ярмарковий жонглер', 'creature', 2, 3, 3, [CONF], "Сум'яття", 'Людина')
rc(NEU, 'З', 'Найманий арбалетник', 'creature', 3, 2, 2, [], 'Клич: завдайте 2 пошкодження ворожій істоті.', 'Людина',
   bc=lambda g, p, m: (lambda t: g.damage(p, t, 2) if t else None)(best_kill(g, p, 2) or biggest_enemy(g, p)))
rc(NEU, 'З', "Кам'яний троль", 'creature', 4, 4, 5, [], 'Регенерація 2', 'Велетень', regen=2)
rc(NEU, 'З', 'Таранний голем', 'creature', 4, 5, 3, ['Надмір'], 'Надмір', 'Конструкт')
rc(NEU, 'З', 'Мандрівний бард', 'creature', 3, 3, 3, [], 'Посилення 2: візьміть 1 карту.', 'Людина', emp=2,
   bc=emp(2, None, lambda g, p, m: g.draw(p)))
rc(NEU, 'З', 'Пустельний скорпіон', 'creature', 2, 1, 3, ['Смертоносність'], 'Смертоносність', 'Звір')
rc(NEU, 'З', 'Болотяний велет', 'creature', 6, 7, 8, [CONF], "Сум'яття", 'Велетень')
rc(NEU, 'З', 'Зілля сили', 'spell', 1, text='Дружня істота отримує Зростання 1. Посилення 2: Зростання 2.', emp=2,
   spell=lambda g, p: g.grow(best_friend(g, p), 2 if g.empowered else 1), can=lambda g, p: len(friends(g, p)) > 0)
rc(NEU, 'З', 'Сітка ловця', 'trap', 1, text='Пастка. Коли ворожа істота атакує: Приспати її, атака скасовується.',
   trap_on='enemy_attacks', trap_cond=lambda g, o, m: True, trap=lambda g, o, m: (g.freeze(m), 'cancel')[1])
rc(NEU, 'З', 'Зачарований перстень', 'relic', 1, 1, 3, [], 'Чари +1', chars=1)
rc(NEU, 'Р', 'Найманий капітан', 'creature', 4, 4, 4, [], 'Клич: інша дружня істота отримує +1 Атаки і Надмір.', 'Людина',
   bc=lambda g, p, m: (lambda t: (_plus(t, 1, 0), t.kws.add('Надмір')) if t else None)(best_friend(g, p, m)))
rc(NEU, 'Р', 'Алхімік-перетворювач', 'creature', 3, 2, 3, [],
   'Клич: перетворіть ворожу істоту вартістю 2 або менше на Зачаровану жабу.', 'Людина',
   bc=lambda g, p, m: (lambda t: g.transform(t, TOKENS['Жаба']) if t else None)(biggest_enemy(g, p, lambda x: x.card.get('cost', 0) <= 2)))
rc(NEU, 'Р', 'Залізний голем', 'creature', 6, 5, 6, ['Охоронець', 'Броня'], 'Охоронець. Броня 1.', 'Конструкт', armor=1)
rc(NEU, 'Р', 'Дракончик', 'creature', 3, 3, 3, ['Наскок'], 'Наскок. Посилення 3: Ривок.', 'Дракон', emp=3,
   bc=emp(3, None, lambda g, p, m: m.kws.add('Ривок')))
rc(NEU, 'Р', 'Шалений мінотавр', 'creature', 5, 7, 6, [CONF, 'Надмір'], "Сум'яття. Надмір.", 'Велетень')
rc(NEU, 'Р', 'Чарівна скринька', 'spell', 1,
   text='Перетворіть дружню істоту на випадкову нейтральну істоту, що коштує на 2 більше.',
   spell=lambda g, p: evolve(g, p, worst_friend(g, p), 2, god=NEU), can=lambda g, p: len(friends(g, p)) > 0)
rc(NEU, 'Л', 'Дракон-мандрівник', 'creature', 8, 7, 7, ['Наскок', 'Надмір'],
   'Наскок. Надмір. Клич: завдайте 3 пошкодження ворожій істоті.', 'Дракон',
   bc=lambda g, p, m: (lambda t: g.damage(p, t, 3) if t else None)(best_kill(g, p, 3) or biggest_enemy(g, p)))
rc(NEU, 'Л', 'Чародійка Перехресть', 'creature', 6, 4, 5, [],
   'Клич: перетворіть ворожу істоту на Зачаровану жабу, а іншу дружню — на випадкову нейтральну істоту, дорожчу на 2.', 'Людина',
   bc=lambda g, p, m: (g.transform(biggest_enemy(g, p), TOKENS['Жаба']), evolve(g, p, worst_friend(g, p, m), 2, god=NEU)))


# ======================= 9 МАНИ: фінальні легендарні (по одній на бога) =======================
def _reaper(g, p, m):
    """Мортесса, Жниця Світів: знищує всіх інших істот; за кожну знищену ворожу — Кістяк."""
    k = len(enemies(g, p))
    for pl in g.p:
        for x in list(pl.board):
            if x is not m:
                g.destroy(x)
    g.cleanup()
    summon_n('Кістяк', k)(g, p)


def _reaper_ok(g, p):
    ev = sum(x.value(g) for x in enemies(g, p)); fv = sum(x.value(g) for x in friends(g, p))
    return len(enemies(g, p)) >= 2 and ev >= fv + 4


rc('Аурелія', 'Л', 'Сонце в зеніті', 'creature', 9, 8, 8, ['Охоронець', 'Щит', 'Вампіризм'],
   'Охоронець. Щит. Вампіризм. Клич: Зцілення 8 вашому богові.', 'Небожитель', bc=heal_hero(8))
rc('Мортесса', 'Л', 'Мортесса, Жниця Світів', 'creature', 9, 7, 7, [],
   'Клич: знищте всіх інших істот. За кожну знищену ворожу покличте Кістяка.', 'Богиня', bc=_reaper, can=_reaper_ok)
rc('Ферон', 'Л', 'Прадавній Звір', 'creature', 9, 9, 9, ['Ривок', 'Надмір'],
   'Ривок. Надмір. Клич: покличте двох Вовченят.', 'Звір', bc=summon_n('Вовченя', 2))
rc('Селестор', 'Л', 'Зорепад', 'spell', 9,
   text='Завдайте 4 пошкодження всім ворожим істотам і 4 — ворожому богові. Візьміть 2 карти.',
   spell=lambda g, p: (aoe_enemy(g, p, 4), g.damage(p, p.opp, 4 + p.spellpower(), spell=True), g.draw(p, 2)))

for _c in R[W3_START:]:
    _c['wave'] = 3

# 2026-12-04: окремо від хвиль — нова нейтральна нагорода
rc(NEU, 'Р', 'Вежа-самостріл', 'creature', 3, 1, 4, [],
   'Наприкінці вашого ходу: завдайте 1 пошкодження випадковій ворожій істоті.', 'Конструкт',
   eot=lambda g, p, m: (lambda es: g.damage(p, g.rng.choice(es), 1, src=m) if es else None)(enemies(g, p)))

# 2026-12-04: Каліксар, Пан Угод — легендарні нагороди
def _last_deal(g, p, m):
    for e in [x for x in _Cmod.enemies(g, p) if x.debt > 0]:
        g.take_control(e, p, ward=False)
    for e in list(_Cmod.enemies(g, p)):
        g.add_debt(p, e, 1)


rc('Каліксар', 'Л', 'Каліксар, Остання Угода', 'creature', 9, 6, 8, [],
   'Клич: усі ворожі істоти з Боргом переходять до вас. Решта ворожих істот отримує Борг 1.', 'Бог', bc=_last_deal)
rc('Каліксар', 'Л', 'Посол у масці', 'creature', 8, 6, 6, [],
   'Клич: ворожа істота переходить до вас, а ваша найслабша — до суперника.', 'Людина',
   bc=lambda g, p, m: _Cmod._swap(g, p, exclude=m))

# 2026-12-09: Ферон — нагороди з Регенерацією
rc('Ферон', 'З', 'Лісовий їжак', 'creature', 2, 1, 3, ['Шипи', 'Регенерація'], 'Шипи 1. Регенерація 1.', 'Звір', thorns=1, regen=1)
rc('Ферон', 'З', 'Мохова черепаха', 'creature', 3, 2, 5, ['Охоронець', 'Регенерація'], 'Охоронець. Регенерація 2.', 'Звір', regen=2)
rc('Ферон', 'Р', 'Ведмідь живого кореня', 'creature', 5, 5, 6, ['Регенерація'],
   'Регенерація 2. Клич: Зцілення 2 усім іншим дружнім істотам.', 'Звір', regen=2,
   bc=lambda g, p, m: [g.heal(x, 2) for x in friends(g, p, m)])
rc('Ферон', 'Л', 'Гідра праліса', 'creature', 7, 6, 8, ['Охоронець', 'Регенерація'],
   'Охоронець. Регенерація 4. Клич: усі інші ваші істоти отримують Зростання 1.', 'Звір', regen=4,
   bc=lambda g, p, m: [g.grow(x, 1) for x in friends(g, p, m)])

# 2026-12-09: очищення — знімає Прокляття та негативні стани з дружньої істоти
def _hurt_state(m):
    return m.silenced or m.burn or m.rot_on or m.bleed


def _purify(g, p):
    t = best_friend(g, p, pred=_hurt_state)
    if t is None:
        return
    g.cleanse(t)
    t.silenced = False                      # вміння з самої карти повертаються
    g.heal(t, 2)
    g.log(f"  {t.name}: Очищення — стани знято")


rc(NEU, 'Р', 'Очисне світло', 'spell', 2, text='Дружня істота: зніміть Прокляття, Опік, Гниль і Кровотечу. Зцілення 2.',
   spell=_purify, can=lambda g, p: any(_hurt_state(m) for m in friends(g, p)))

# ======================= 10 МАНИ: вершинні легендарні (по одній на бога), 2026-12-11 =======================
def _dawn_eternal(g, p, m):
    """Світанок Вічності: інші дружні істоти — Щит і +2 здоров'я; Зцілення 10 богові."""
    for x in friends(g, p, m):
        g.give_shield(x)
        x.base_hp += 2
    g.heal(p, 10)


def _crypt_lord(g, p, m):
    """Повелителька Склепу: 3 найсильніші дружні істоти зі Склепу повертаються на поле з 1 здоров'ям."""
    dead = [c for c in p.grave if c.get('type') == 'creature']
    dead.sort(key=lambda c: (c.get('cost', 0), c.get('atk', 0) + c.get('hp', 0)), reverse=True)
    for c in dead[:3]:
        x = g.summon(p, c)
        if x is None:
            break
        p.grave.remove(c)
        x.dmg = max(0, x.maxhp - 1)
        g.log(f"  ✦ {x.name} повертається зі Склепу")


def _wild_heart(g, p, m):
    """Серце Дикої Пущі: інші дружні Звірі +3/+3 і Наскок."""
    for x in friends(g, p, m):
        if beast(x):
            g.grow(x, 3)
            x.kws.add('Наскок')
            x.exhausted = False


def _stopped_sky(g, p):
    """Зупинене Небо: після цього ходу — ще один ваш хід; Передбачення 3."""
    p.extra_turns = getattr(p, 'extra_turns', 0) + 1
    g.log(f"  ✧ {p.name} отримує додатковий хід")
    foresee(3)(g, p)


def _world_price(g, p, m):
    """Ціна Цілого Світу: найсильніша ворожа істота переходить до вас, решта ворожих — Борг 2."""
    t = biggest_enemy(g, p)
    if t is not None:
        g.take_control(t, p)
    for e in list(enemies(g, p)):
        g.add_debt(p, e, 2)


rc('Аурелія', 'Л', 'Світанок Вічності', 'creature', 10, 8, 10, ['Охоронець', 'Щит'],
   "Охоронець. Щит. Клич: усі інші дружні істоти отримують Щит і +2 здоров'я. Зцілення 10 вашому богові.", 'Небожитель',
   bc=_dawn_eternal)
rc('Мортесса', 'Л', 'Мортесса, Повелителька Склепу', 'creature', 10, 8, 8, ['Охоронець'],
   "Охоронець. Клич: поверніть на поле 3 найсильніші дружні істоти, що загинули в цьому бою (з 1 здоров'ям). "
   'Передсмертний хрип: покличте 3 Кістяки.', 'Богиня', bc=_crypt_lord, dr=summon_n('Кістяк', 3))
rc('Ферон', 'Л', 'Серце Дикої Пущі', 'creature', 10, 10, 10, ['Ривок', 'Оберіг'],
   'Ривок. Оберіг. Клич: інші дружні Звірі отримують +3/+3 і Наскок.', 'Звір', bc=_wild_heart)
rc('Селестор', 'Л', 'Зупинене Небо', 'spell', 10,
   text='Після цього ходу ви робите ще один хід. Передбачення 3.', spell=_stopped_sky)
rc('Каліксар', 'Л', 'Ціна Цілого Світу', 'creature', 10, 7, 9, [],
   'Клич: найсильніша ворожа істота переходить до вас. Решта ворожих істот отримує Борг 2.', 'Дух', bc=_world_price)

# Унікальна карта за 3 запрошених друзів: не випадає зі скринь (ref_only), видається лише за друзів.
rc(NEU, 'Л', 'Знаменосець Союзу', 'creature', 4, 3, 5, ['Охоронець'],
   'Охоронець. Клич: усі інші дружні істоти отримують +1/+1.', 'Людина', ref_only=True,
   bc=lambda g, p, m: [g.grow(x, 1) for x in friends(g, p, m)])

# ======================= КАЛІКСАР: звичайні й рідкісні нагороди (2026-12-12) =======================
def _weakest_debt(g, p, m=None):
    es = enemies(g, p)
    if es:
        g.add_debt(p, min(es, key=lambda e: (e.atk(g), e.hp)), 1)


def _rand_enemy_debt(g, p, m=None):
    es = enemies(g, p)
    if es:
        g.add_debt(p, g.rng.choice(es), 1)


rc('Каліксар', 'З', 'Дрібний позикодавець', 'creature', 1, 2, 1, [],
   'Передсмертний хрип: дайте випадковій ворожій істоті Борг 1.', 'Людина', dr=_rand_enemy_debt)
rc('Каліксар', 'З', 'Охоронець скарбниці', 'creature', 3, 2, 5, ['Охоронець', 'Броня'],
   'Охоронець. Броня 1.', 'Людина', armor=1)
rc('Каліксар', 'З', 'Нотаріус гільдії', 'creature', 2, 2, 3, [],
   'Клич: якщо у суперника є істота з Боргом, візьміть 1 карту.', 'Людина',
   bc=lambda g, p, m: g.draw(p) if _C._debtors(g, p) else None)
rc('Каліксар', 'З', 'Найманий мечник', 'creature', 4, 3, 3, ['Наскок'],
   'Наскок. Клич: покличте Найманця.', 'Людина', bc=summon_n('Найманець', 1))
rc('Каліксар', 'З', 'Розписка', 'spell', 2,
   text='Дайте Борг 1 усім ворожим істотам з Атакою 3 або менше. Візьміть 1 карту.',
   spell=lambda g, p: ([g.add_debt(p, e, 1) for e in list(enemies(g, p)) if e.atk(g) <= 3], g.draw(p)),
   can=lambda g, p: any(e.atk(g) <= 3 for e in enemies(g, p)))
rc('Каліксар', 'Р', 'Казначей угод', 'creature', 4, 3, 5, [],
   'Наприкінці вашого ходу: дайте Борг 1 найслабшій ворожій істоті.', 'Людина', eot=_weakest_debt)
rc('Каліксар', 'Р', 'Аукціоніст', 'creature', 6, 4, 4, [],
   'Клич: ворожа істота з Атакою 3 або менше переходить до вас.', 'Людина',
   bc=lambda g, p, m: g.take_control(biggest_enemy(g, p, lambda x: x.atk(g) <= 3), p))
rc('Каліксар', 'Р', 'Боргова яма', 'spell', 3,
   text='Знищте ворожу істоту з Боргом 2 або більше. Візьміть 1 карту.',
   spell=lambda g, p: (lambda t: (g.destroy(t), g.draw(p)) if t is not None and t.debt >= 2 else None)(
       biggest_enemy(g, p, lambda x: x.debt >= 2)),
   can=lambda g, p: any(e.debt >= 2 for e in enemies(g, p)))

# 2026-12-12: надана Регенерація — не лише Ферон
rc('Аурелія', 'Р', 'Хранителька джерел', 'creature', 3, 2, 3, [],
   'Клич: дайте іншій дружній істоті Регенерацію 2.', 'Людина',
   bc=lambda g, p, m: g.give_regen(best_friend(g, p, m), 2))
rc('Мортесса', 'Р', 'Плетільниця плоті', 'creature', 4, 4, 4, [],
   'Клич: усі інші ваші істоти отримують Регенерацію 1.', 'Нежить',
   bc=lambda g, p, m: [g.give_regen(x, 1) for x in friends(g, p, m)])

_cnt = {}
for c in R:
    k = PFX[c['god']] + c['rarity']
    _cnt[k] = _cnt.get(k, 0) + 1
    c['id'] = f"{k}-{_cnt[k]:02d}"
    c['pack'] = k
    c['pack_name'] = PNAME[c['god']]

ORDER = {'З': 0, 'Р': 1, 'Л': 2}
R.sort(key=lambda c: (['Аурелія', 'Мортесса', 'Ферон', 'Селестор', 'Каліксар', 'Нейтральні'].index(c['god']), ORDER[c['rarity']], c['id']))
for c in R:                     # +1 здоров'я істотам, як і в cards.py (HP_PLUS)
    if c['type'] == 'creature':
        c['hp'] += _C.HP_PLUS
RARES = R

if __name__ == '__main__':
    for c in R:
        print(c['id'], c['name'], c['cost'], c['type'])
    print(len(R))
