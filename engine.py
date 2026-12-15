# -*- coding: utf-8 -*-
"""Знамена Богів — рушій правил для симуляцій."""
import random

HERO_HP = 25
BOARD_MAX = 6
HAND_MAX = 9
DEBT_MAX = 3        # Каліксар: стільки міток Боргу — і істота переходить до кредитора
DEBT_ATK_MAX = 2    # сильніша істота (Атака 3+) потребує на 1 мітку Боргу більше
TRAP_MAX = 2
MANA_MAX = 10
FATIGUE_DMG = 2


class GameOver(Exception):
    pass


class Minion:
    _uid = 0

    def __init__(self, card, owner, token=False):
        Minion._uid += 1
        self.uid = Minion._uid
        self.card = card
        self.owner = owner
        self.token = token
        self.base_atk = card['atk']
        self.base_hp = card['hp']
        self.kws = set(card.get('kws', ()))
        self.counters = 0
        self.temp_atk = 0
        self.dmg = 0
        self.exhausted = True          # хвороба виклику
        self.attacked = False
        self.frozen = False
        self.frozen_turn = -1
        self.silenced = False
        self.dead = False
        self.shield = 'Щит' in self.kws
        self.burn = 0          # Опік: ходів, що лишилось
        self.rot_on = False    # Гниль
        self.rot = 0           # втрачена Атака від Гнилі
        self.bleed = False     # Кровотеча
        self.armor_bonus = 0   # фішки «+1 Броня»
        self.stealth = 'Тінь' in self.kws      # Тінь: не можна атакувати, доки сама не вдарить
        self.ward = 'Оберіг' in self.kws       # Оберіг: перше вороже закляття не діє
        self.reborn = False                     # Відродження вже використано
        self.ds_used = False                    # Подвійний удар: друга атака цього ходу
        self.debt = 0          # Борг (Каліксар): на 3 мітках (Атака 4+ — на 4) істота переходить до кредитора
        self.hired = False     # Найм: наприкінці ходу повертається до власника
        self.fresh = True      # Наказ: істоту щойно зіграно — у цей хід наказу ще не віддати
        self.order_cd = 0      # Наказ: скільки ходів власника лишилось до перезарядки
        self.orig = None       # справжній власник, якщо істоту забрали (туди ж іде карта після смерті)
        self.regen_bonus = 0   # Регенерація, надана іншою картою (додається до власної)

    @property
    def name(self):
        return self.card['name']

    def fx(self, key):
        if self.silenced:
            return None
        return self.card.get(key)

    @property
    def regen(self):
        return 0 if self.silenced else self.card.get('regen', 0) + self.regen_bonus

    @property
    def armor(self):
        return 0 if self.silenced else self.card.get('armor', 0) + self.armor_bonus

    def has(self, kw):
        if kw == 'Щит':
            return self.shield
        if kw == 'Тінь':
            return self.stealth
        if kw == 'Оберіг':
            return self.ward
        return (not self.silenced) and kw in self.kws

    @property
    def maxhp(self):
        return self.base_hp + self.counters

    @property
    def hp(self):
        return self.maxhp - self.dmg

    def atk(self, g):
        a = self.base_atk + self.counters + self.temp_atk - self.rot
        if not self.silenced and 'Лють' in self.kws and self.dmg > 0:
            a += 2
        if not self.silenced and self.card.get('pack_bonus') and g.pack_active(self):
            a += self.card['pack_bonus']
        for m in self.owner.board:
            if m is not self and m.fx('aura_beast_atk') and 'Звір' in self.card.get('sub', ''):
                a += m.card['aura_beast_atk']
        b = self.owner.board          # Сусідство: аура від сусідів зліва й справа
        if self in b:
            i = b.index(self)
            for j in (i - 1, i + 1):
                if 0 <= j < len(b) and not b[j].dead and b[j].fx('aura_adj_atk'):
                    a += b[j].card['aura_adj_atk']
        return max(0, a)

    def can_attack(self):
        if self.dead or self.attacked or self.frozen:
            return False
        if self.exhausted and not (self.has('Ривок') or self.has('Наскок')):
            return False
        return True

    def value(self, g):
        v = self.atk(g) + self.hp
        for k in ('Охоронець', 'Смертоносність', 'Вампіризм', 'Ривок', 'Надмір'):
            if self.has(k):
                v += 1
        if self.shield:
            v += 2
        v += self.armor
        if self.fx('eot') or self.fx('aura_beast_atk') or self.fx('chars') or self.fx('aura_adj_atk') or self.fx('order'):
            v += 2
        return v


class Player:
    def __init__(self, name, god, deck, seat):
        self.name = name
        self.god = god
        self.deck = deck
        self.seat = seat
        self.hp = HERO_HP
        self.hand = []
        self.grave = []
        self.echo_zone = []
        self.board = []
        self.max_mana = 0
        self.mana = 0
        self.relic = None   # dict: card, atk, dur
        self.traps = []
        self.power_used = False
        self.iskra = False
        self.hero_attacked = False
        self.hero_frozen = False
        self.hero_temp_atk = 0
        self.awakened = False
        self.fatigue_hits = 0
        self.opp = None
        self.turn_mana = 0      # мана на початку ходу (+Іскра) — для Посилення
        self.stats = {'cards_played': 0, 'damage_dealt_face': 0}

    def spellpower(self):
        sp = sum(m.card.get('chars', 0) for m in self.board if not m.silenced and not m.dead) + getattr(self, 'bonus_chars', 0)
        if self.relic and self.relic['card'].get('chars'):
            sp += self.relic['card']['chars']
        return sp


class Game:
    def __init__(self, p1, p2, log=False, rng=None, awakening=False):
        self.p = [p1, p2]
        p1.opp, p2.opp = p2, p1
        self.turn = 0
        self.active = p1
        self.log_on = log
        self.lines = []
        self.rng = rng or random.Random()
        self.winner = None
        self.awakening = awakening
        self.events = {'shield_pops': 0, 'traps': 0, 'fatigue': 0, 'max_face_burst': 0,
                       'deaths': 0, 'loops_guard': 0, 'hand_discards': 0, 'board_full_blocks': 0}
        self.card_play_log = []
        self.secret = {}        # № рядка журналу → (місце гравця, текст для суперника): пастку суперник не бачить
        self.casting = None     # гравець, чиє закляття/пастка зараз діє (для Оберегу)
        self.empowered = False  # Посилення спрацювало для карти, що зараз розігрується
        self.last_target = None # ціль останньої атаки істоти (Сум'яття може її змінити)

    # ---------------- лог ----------------
    def log(self, s):
        if self.log_on:
            self.lines.append(s)

    def pack_active(self, m):
        # Зграя: є інший дружній Звір
        return any(o is not m and not o.dead and 'Звір' in o.card.get('sub', '') for o in m.owner.board)

    # ---------------- базові дії ----------------
    def draw(self, p, n=1):
        for _ in range(n):
            if not p.deck:
                p.fatigue_hits += 1
                self.events['fatigue'] += 1
                d = FATIGUE_DMG + p.fatigue_hits - 1
                self.log(f"  {p.name}: колода порожня — Виснаження {d}")
                self.hit_hero(p, d)
                continue
            c = p.deck.pop()
            p.hand.append(c)

    def hit_hero(self, p, n):
        if n <= 0:
            return 0
        p.hp -= n
        if p is not self.active:
            p.opp.stats['damage_dealt_face'] += n
        if self.awakening and not p.awakened and p.hp <= 10:
            p.awakened = True
            self.log(f"  {p.name}: ПРОБУДЖЕННЯ")
        return n

    def heal(self, target, n):
        if isinstance(target, Player):
            before = target.hp
            target.hp = min(HERO_HP, target.hp + n)
            healed = target.hp - before
            if healed > 0:
                for m in list(target.board):
                    f = m.fx('on_hero_heal')
                    if f:
                        f(self, target, m)
            return healed
        else:
            healed = min(n, target.dmg)
            target.dmg -= healed
            self.cleanse(target)
            return healed

    def warded(self, m):
        """Оберіг: перше вороже закляття не діє на істоту. True — ефект скасовано."""
        if isinstance(m, Minion) and self.casting is not None and m.owner is not self.casting and m.ward and not m.silenced:
            m.ward = False
            self.events['ward_pops'] = self.events.get('ward_pops', 0) + 1
            self.log(f"  Оберіг {m.name} відбив закляття")
            return True
        return False

    def damage(self, src_owner, target, n, src=None, spell=False):
        """src: Minion або 'relic' або None. Повертає фактично завдане."""
        if n <= 0:
            return 0
        if self.warded(target):
            return 0
        if isinstance(target, Player):
            dealt = self.hit_hero(target, min(n, max(0, target.hp))) if False else self.hit_hero(target, n)
        else:
            if target.dead:
                return 0
            if target.shield:
                target.shield = False
                self.events['shield_pops'] += 1
                self.log(f"  Щит {target.name} поглинув {n}")
                for m in list(target.owner.board):
                    f = m.fx('on_shield_lost')
                    if f:
                        f(self, target.owner, m, target)
                return 0
            dealt = min(n, max(0, target.hp))   # Вампіризм рахує лише реально втрачене здоров'я
            target.dmg += n
            # Смертоносність
            poison = False
            if isinstance(src, Minion) and src.has('Смертоносність'):
                poison = True
            if src == 'relic' and src_owner.relic and 'Смертоносність' in src_owner.relic['card'].get('kws', ()):
                poison = True
            if poison:
                target.dead = True
            if isinstance(src, Minion):
                f = src.fx('on_damage_minion')
                if f:
                    f(self, src_owner, src, target)
        # Вампіризм
        ls = False
        if isinstance(src, Minion) and src.has('Вампіризм'):
            ls = True
        if src == 'relic' and src_owner.relic and 'Вампіризм' in src_owner.relic['card'].get('kws', ()):
            ls = True
        if ls and dealt > 0:
            self.heal(src_owner, dealt)
        return dealt

    def summon(self, p, card, token=False, extra_kws=(), pos=None):
        """pos — місце на полі (0 = крайня ліва); None або забагато = у кінець. Сусідство залежить від місця."""
        if len(p.board) >= BOARD_MAX:
            self.events['board_full_blocks'] += 1
            return None
        m = Minion(card, p, token=token)
        for k in extra_kws:
            m.kws.add(k)
            if k == 'Щит':
                m.shield = True
        if pos is None or pos >= len(p.board):
            p.board.append(m)
        else:
            p.board.insert(max(0, int(pos)), m)
        return m

    def neighbors(self, m):
        """Сусідство: живі істоти поруч (зліва й справа) на полі власника."""
        b = m.owner.board
        if m not in b:
            return []
        i = b.index(m)
        return [b[j] for j in (i - 1, i + 1) if 0 <= j < len(b) and not b[j].dead]

    def absorb(self, m, v):
        """Поглинання: v (дружня) гине — її Хрип спрацює, — а m отримує її Атаку і здоров'я назавжди."""
        if m is None or v is None or v is m or v.dead or m.dead or v.owner is not m.owner:
            return False
        a, h = v.atk(self), max(1, v.hp)
        v.dead = True
        m.base_atk += a
        m.base_hp += h
        self.events['absorbs'] = self.events.get('absorbs', 0) + 1
        self.log(f"  ☣ {m.name} поглинає {v.name}: +{a}/+{h}")
        return True

    # ---------------- Наказ ----------------
    def order_ok(self, m):
        """Наказ: свій хід, не в хід розіграшу, перезарядка минула, є що наказувати."""
        if m.dead or m.silenced or not m.card.get('order') or m.fresh or m.order_cd > 0:
            return False
        if self.active is not m.owner or m not in m.owner.board:
            return False
        k = m.card.get('order_kind')
        o = m.owner.opp
        if k == 'enemy':
            return any(not x.dead for x in o.board)
        return True

    def use_order(self, p, m):
        m.order_cd = m.card.get('order_n', 2)
        self.events['orders'] = self.events.get('orders', 0) + 1
        self.log(f"  ⚑ Наказ: {m.name}")
        m.card['order'](self, p, m)
        self.cleanup()

    def destroy(self, m):
        if m is None or self.warded(m):
            return
        m.dead = True

    def freeze(self, m):
        if self.warded(m):
            return
        if isinstance(m, Player):
            m.hero_frozen = True
            return
        m.frozen = True
        m.frozen_turn = self.turn

    def cleanse(self, m):
        m.burn = 0; m.rot_on = False; m.rot = 0; m.bleed = False

    def add_burn(self, m, n=2):
        if isinstance(m, Minion) and not m.dead:
            m.burn = max(m.burn, n)

    def add_rot(self, m):
        if isinstance(m, Minion) and not m.dead:
            m.rot_on = True

    def add_bleed(self, m):
        if isinstance(m, Minion) and not m.dead:
            m.bleed = True

    def add_armor(self, m, n=1):
        if m is not None and not m.dead and not m.silenced:
            m.armor_bonus += n

    def silence(self, m):
        if self.warded(m):
            return
        self.cleanse(m)
        m.armor_bonus = 0
        m.regen_bonus = 0
        m.debt = 0
        m.silenced = True
        m.shield = False
        m.frozen = False
        m.temp_atk = 0
        m.stealth = False
        m.ward = False

    def bounce(self, m):
        if self.warded(m):
            return
        if m in m.owner.board:
            m.owner.board.remove(m)
        if not m.token:
            (m.orig or m.owner).hand.append(m.card)

    def grow(self, m, n=1):
        if m and not m.dead:
            m.counters += n

    def give_shield(self, m):
        if m and not m.dead:
            m.shield = True

    def give_regen(self, m, n):
        if m and not m.dead:
            m.regen_bonus += n

    def spent(self, p):
        """Скільки мани гравець уже витратив цього ходу (для Посилення)."""
        return max(0, p.turn_mana - p.mana)

    def transform(self, m, card, token=True):
        """Перетворення: істота стає іншою. Без Передсмертного хрипу, без Цвинтаря, усі зміни зникають."""
        if m is None or m.dead or m not in m.owner.board or self.warded(m):
            return None
        idx = m.owner.board.index(m)
        nm = Minion(card, m.owner, token=token)
        nm.exhausted, nm.attacked = m.exhausted, m.attacked
        nm.orig, nm.hired = m.orig, m.hired
        m.owner.board[idx] = nm
        m.dead = True
        self.events['transforms'] = self.events.get('transforms', 0) + 1
        self.log(f"  ✧ {m.name} перетворюється на «{card['name']}»")
        return nm

    def has_overkill(self, m):
        if m.has('Надмір'):
            return True
        return 'Звір' in m.card.get('sub', '') and any(o is not m and not o.dead and o.fx('aura_overkill') for o in m.owner.board)

    # ---------------- Каліксар: Борг і Найм ----------------
    def take_control(self, m, newp, hire=False, ward=True, force=False):
        """Істота переходить до newp. hire=True — Найм: готова атакувати, наприкінці ходу повертається."""
        if m is None or m.dead or m.hp <= 0 or m.owner is newp or m not in m.owner.board:
            return None
        if ward and self.warded(m):
            return None
        if len(newp.board) >= BOARD_MAX and not force:        # force — обмін 1 на 1, кількість істот не зростає
            self.events['board_full_blocks'] += 1
            return None
        old = m.owner
        old.board.remove(m)
        newp.board.append(m)
        if m.orig is None:
            m.orig = old
        if m.orig is newp:
            m.orig = None
        m.owner = newp
        m.debt = 0
        m.hired = bool(hire and m.orig is not None)
        m.exhausted = not m.hired
        m.attacked = False
        m.ds_used = False
        self.events['steals'] = self.events.get('steals', 0) + 1
        self.log(f"  ⚖ {m.name} переходить до {newp.name}" + (' (Найм)' if m.hired else ''))
        return m

    def hire(self, p, m):
        return self.take_control(m, p, hire=True)

    def add_debt(self, p, m, n=1):
        """p — кредитор. На DEBT_MAX мітках істота переходить до нього: одразу у його хід, інакше на початку його ходу."""
        if m is None or not isinstance(m, Minion) or m.dead or m.owner is p or self.warded(m):
            return
        m.debt += n
        self.log(f"  ⚖ {m.name}: Борг {m.debt}")
        if self.debt_due(m) and self.active is p:
            self.take_control(m, p, ward=False)

    def debt_need(self, m):
        """Скільки міток Боргу треба, щоб істота перейшла: 3, а з Атакою 3+ — 4 (Атака поточна, з посиленнями)."""
        return DEBT_MAX + (1 if m.atk(self) > DEBT_ATK_MAX else 0)

    def debt_due(self, m):
        return m.debt >= self.debt_need(m)

    def collect_debts(self, p):
        for m in list(p.opp.board):
            if not m.dead and self.debt_due(m):
                self.take_control(m, p, ward=False)

    def return_hired(self, p):
        for m in list(p.board):
            if m.hired and not m.dead:
                back = m.orig
                if self.take_control(m, back, ward=False) is None:
                    m.dead = True      # повертатись нікуди (поле власника повне) — гине
                else:
                    m.exhausted = True

    # ---------------- смерть ----------------
    def cleanup(self):
        guard = 0
        while True:
            guard += 1
            if guard > 60:
                self.events['loops_guard'] += 1
                break
            dead = [m for pl in self.p for m in pl.board if m.dead or m.hp <= 0]
            if not dead:
                break
            for m in dead:
                m.dead = True
                idx = m.owner.board.index(m)
                m.owner.board.remove(m)
                if 'Відродження' in m.kws and not m.silenced and not m.reborn:
                    nm = Minion(m.card, m.owner, token=m.token)
                    nm.reborn = True
                    nm.dmg = nm.maxhp - 1
                    m.owner.board.insert(idx, nm)
                    self.events['rebirths'] = self.events.get('rebirths', 0) + 1
                    self.log(f"  ✦ {m.name} відроджується з 1 здоров'ям")
                elif not m.token:
                    (m.orig or m.owner).grave.append(m.card)      # забрана істота — у Склеп справжнього власника
                self.events['deaths'] += 1
                self.log(f"  † {m.owner.name}: {m.name} гине")
            # тригери: активний гравець першим
            order = sorted(dead, key=lambda m: 0 if m.owner is self.active else 1)
            for m in order:
                f = m.fx('dr')
                if f:
                    f(self, m.owner, m)
                for o in list(m.owner.board):
                    if o is not m:
                        f2 = o.fx('on_friend_dies')
                        if f2:
                            f2(self, m.owner, o, m)
                self.trigger_traps(m.owner, 'friend_dies', m)
                # Коса Останньої зими: обробляється в атаці героя
        for pl in self.p:
            if pl.relic and pl.relic['dur'] <= 0:
                pl.grave.append(pl.relic['card'])
                pl.relic = None
        a, b = self.p
        if a.hp <= 0 or b.hp <= 0:
            if a.hp <= 0 and b.hp <= 0:
                self.winner = 'draw'
            else:
                self.winner = b if a.hp <= 0 else a
            raise GameOver()

    # ---------------- пастки ----------------
    def trigger_traps(self, owner, event, subject):
        """owner — власник пасток; спрацьовують лише в хід суперника."""
        if owner is self.active:
            return False
        cancelled = False
        for t in list(owner.traps):
            if t['trap_on'] == event and t['trap_cond'](self, owner, subject):
                owner.traps.remove(t)
                owner.grave.append(t)
                self.events['traps'] += 1
                self.log(f"  ⚑ Пастка {owner.name}: {t['name']}")
                prev = self.casting; self.casting = owner
                r = t['trap'](self, owner, subject)
                self.casting = prev
                if r == 'cancel':
                    cancelled = True
                for m in list(owner.board):
                    f = m.fx('on_trap')
                    if f:
                        f(self, owner, m)
                if cancelled:
                    break
        return cancelled

    # ---------------- розіграш ----------------
    def cost(self, p, c):
        cost = c['cost']
        if c['type'] in ('spell', 'trap') and p.relic and p.relic['card'].get('spell_discount'):
            cost = max(0, cost - p.relic['card']['spell_discount'])
        if c['type'] in ('spell', 'trap') and getattr(p, 'spell_disc', 0) and c['cost'] >= 2:
            cost = max(1, cost - p.spell_disc)
        if c['type'] in ('spell', 'trap'):
            disc = sum(m.card.get('spell_discount_minion', 0) for m in p.board if not m.silenced and not m.dead)
            cost = max(0, cost - disc)
        return cost

    def play(self, p, c, ai, from_echo=False, pos=None):
        cost = self.cost(p, c)
        self.empowered = bool(c.get('emp')) and self.spent(p) >= c['emp']
        if self.empowered:
            self.log(f"  ✦ Посилення {c['emp']}: «{c['name']}»")
        p.mana -= cost
        if from_echo:
            p.echo_zone.remove(c)
        else:
            p.hand.remove(c)
        p.stats['cards_played'] += 1
        self.card_play_log.append((p.seat, c['id']))
        if c['type'] == 'trap' and self.log_on:
            self.secret[len(self.lines)] = (p.seat, f"  {p.name} ставить пастку ({cost})")
        self.log(f"  {p.name} грає «{c['name']}» ({cost})")
        t = c['type']
        if t == 'creature':
            m = self.summon(p, c, pos=pos)
            if m is not None and c.get('pair'):
                mate = next((o for o in p.board if o is not m and not o.dead and not o.token
                             and o.card['name'] == c['name']), None)
                if mate is not None:      # Пара: така сама істота вже на полі — обидві зростають
                    self.grow(m, 1); self.grow(mate, 1)
                    self.events['pairs'] = self.events.get('pairs', 0) + 1
                    self.log(f"  ⚭ Пара: {m.name} + {mate.name} отримують Зростання 1")
            if c.get('bc'):
                c['bc'](self, p, m)
                self.cleanup()
            if 'Звір' in c.get('sub', '') and p.relic and p.relic['card'].get('on_beast_play'):
                p.relic['card']['on_beast_play'](self, p, m)
            self.trigger_traps(p.opp, 'enemy_plays_creature', m)
        elif t == 'spell':
            self.casting = p
            c['spell'](self, p)
            self.casting = None
            if c.get('echo') and not from_echo:
                p.echo_zone.append(c)      # Відлуння: лежить боком у Склепі, можна зіграти ще раз
            else:
                p.grave.append(c)
            for m in list(p.board):
                f = m.fx('on_spell')
                if f:
                    f(self, p, m)
            if p.relic and p.relic['card'].get('on_spell_dur'):
                p.relic['dur'] -= 1
        elif t == 'trap':
            p.traps.append(c)
            for m in list(p.board):
                f = m.fx('on_spell')
                if f:
                    f(self, p, m)
            if p.relic and p.relic['card'].get('on_spell_dur'):
                p.relic['dur'] -= 1
        elif t == 'relic':
            if p.relic:
                p.grave.append(p.relic['card'])
            p.relic = {'card': c, 'atk': c['atk'], 'dur': c['hp']}
        self.cleanup()

    # ---------------- бій ----------------
    def legal_targets(self, attacker_owner, attacker_is_minion_rushing=False):
        o = attacker_owner.opp
        taunts = [m for m in o.board if m.has('Охоронець') and not m.dead and not m.stealth]
        if taunts:
            return taunts
        tg = [m for m in o.board if not m.dead and not m.stealth]
        if not attacker_is_minion_rushing:
            tg = tg + [o]
        return tg

    def minion_attack(self, p, a, target):
        if a.has("Сум'яття"):
            opts = self.legal_targets(p, a.exhausted and not a.has('Ривок'))
            if opts:
                target = self.rng.choice(opts)
                self.log(f"  🌀 Сум'яття: {a.name} б'є навмання")
        self.last_target = target
        f = a.fx('on_attack')
        if f:
            f(self, p, a, target)
        a.attacked = True
        a.stealth = False
        if a.has('Подвійний удар') and not a.ds_used:
            a.attacked = False
            a.ds_used = True
        self.log(f"  ⚔ {a.name} ({a.atk(self)}/{a.hp}) → "
                 f"{'ГЕРОЙ' if isinstance(target, Player) else target.name}")
        if isinstance(target, Player):
            if self.trigger_traps(p.opp, 'enemy_attacks_hero', a):
                self.cleanup()
                return
        if self.trigger_traps(p.opp, 'enemy_attacks', a):
            self.cleanup()
            return
        self.cleanup()
        if a.dead or a not in p.board:
            return
        if isinstance(target, Minion) and (target.dead or target not in p.opp.board):
            return
        aa = a.atk(self)
        if isinstance(target, Player):
            self.damage(p, target, aa, src=a)
        else:
            ta = target.atk(self)
            hp0, sh0 = target.hp, target.shield
            cut = self.armor_cut(target, aa)
            self.damage(p, target, cut, src=a)
            if cut > hp0 and not sh0 and self.has_overkill(a):
                ex = cut - hp0
                self.log(f"  ➹ Надмір {a.name}: {ex} у ворожого бога")
                self.damage(p, p.opp, ex, src=a)
                f = a.fx('on_overkill')
                if f:
                    f(self, p, a, ex)
            self.damage(p.opp, a, self.armor_cut(a, ta), src=target)
            th = 0 if target.silenced else target.card.get('thorns', 0)
            if th and not a.dead:
                self.log(f"  Шипи {target.name}: {a.name} отримує {th}")
                self.damage(p.opp, a, th)
        if a.bleed and not a.dead:
            self.damage(p.opp, a, 1)
        f = a.fx('after_attack')
        if f and not a.dead and a.hp > 0:
            f(self, p, a, target)
        self.cleanup()

    def armor_cut(self, target, n):
        # Броня N: кожен удар істоти чи бога слабшає на N (удар 5 по Броні 2 завдає 3); закляття Броню ігнорують
        if isinstance(target, Minion) and target.armor and n > 0:
            cut = max(0, n - target.armor)
            if cut == 0:
                self.events['armor_blocks'] = self.events.get('armor_blocks', 0) + 1
                self.log(f"  Броня {target.name} відбила удар {n}")
            else:
                self.log(f"  Броня {target.name}: удар {n} → {cut}")
            return cut
        return n

    def hero_attack(self, p, target):
        r = p.relic
        p.hero_attacked = True
        atk = r['atk'] + p.hero_temp_atk
        self.log(f"  ⚔ Герой {p.name} ({atk}) → {'ГЕРОЙ' if isinstance(target, Player) else target.name}")
        if isinstance(target, Player):
            self.damage(p, target, atk, src='relic')
        else:
            ta = target.atk(self)
            self.damage(p, target, self.armor_cut(target, atk), src='relic')
            self.hit_hero(p, ta + (0 if target.silenced else target.card.get('thorns', 0)))
            if (target.dead or target.hp <= 0) and r['card'].get('on_kill'):
                r['card']['on_kill'](self, p)
        r['dur'] -= 1
        ah = r['card'].get('after_hero_attack')
        if ah:
            ah(self, p, target)
        self.cleanup()

    # ---------------- хід ----------------
    def start_turn(self, p):
        self.active = p
        self.turn += 1
        p.max_mana = min(MANA_MAX, p.max_mana + 1)
        p.mana = p.max_mana
        p.turn_mana = p.mana
        p.power_used = False
        p.hero_attacked = False
        p.hero_temp_atk = 0
        for m in p.board:
            m.exhausted = False
            m.attacked = False
            m.ds_used = False
            m.fresh = False
            if m.order_cd > 0:
                m.order_cd -= 1
        self.log(f"— Хід {self.turn}: {p.name} [{p.god}] ♥{p.hp} мана {p.mana} | суперник ♥{p.opp.hp}")
        for m in list(p.board):
            if m.burn > 0:
                m.burn -= 1
                self.damage(p.opp, m, 1)
            if m.rot_on:
                m.rot += 1
        self.cleanup()
        self.collect_debts(p)
        for m in list(p.board):
            f = m.fx('sot')
            if f:
                f(self, p, m)
        if p.relic and p.relic['card'].get('sot'):
            p.relic['card']['sot'](self, p)
        self.cleanup()
        if not (self.turn == 1 and getattr(self, 'skip_first_draw', False)):
            self.draw(p, 1)
        self.cleanup()

    def end_turn(self, p):
        for m in list(p.board):
            rg = m.regen
            if rg and m.dmg > 0:
                self.heal(m, rg)
        for m in list(p.board):
            f = m.fx('eot')
            if f:
                f(self, p, m)
                self.cleanup()
        for m in p.board:
            m.temp_atk = 0
            if m.frozen and m.frozen_turn < self.turn:
                m.frozen = False
        if p.hero_frozen:
            p.hero_frozen = False
        self.return_hired(p)
        while len(p.hand) > HAND_MAX:
            c = min(p.hand, key=lambda c: c['cost'])
            p.hand.remove(c)
            p.grave.append(c)
            self.events['hand_discards'] += 1
        self.cleanup()
