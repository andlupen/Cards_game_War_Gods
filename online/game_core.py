# -*- coding: utf-8 -*-
"""Онлайн-партія «Знамена Богів»: рушій з рішеннями живих гравців.

Рушій (engine.py, cards.py) спершу писався для симулятора, де цілі заклять і Кличів вибирає ШІ.
Тут ми підміняємо функції вибору цілі: якщо гравець вказав ціль (g.pick), ефект б'є саме її.
Який тип цілі потрібен кожній карті — визначаємо автоматично «пробним запуском» у пісочниці.
"""
import os
import sys
import random
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
for p in (HERE, ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import engine as E            # noqa: E402
import cards as C             # noqa: E402
import sim as S               # noqa: E402
import ai_smart as AI         # noqa: E402  сильний ШІ комп'ютера: перебір дій з поглядом на кілька ходів
from engine import Game, Player, Minion, GameOver, BOARD_MAX, TRAP_MAX, HAND_MAX  # noqa: E402

NEU = 'Нейтральні'
# Режим колоди. 'duo' — тимчасовий, поки грають лише двоє: 3 знамена (усі 3 свого бога або 2 свого + 1 нейтральне) = 48 карт,
# до 2 легендарних і 8 інших нагород. 'classic' — 2 знамена (2 свого або 1 свого + 1 нейтральне) → 30 карт, 1 + 3 нагороди.
DECK_MODES = {'duo': {'packs': 3, 'size': 48, 'leg': 2, 'other': 8, 'hp': 30},   # нагород: 8 + 2 легендарні = 10
              'classic': {'packs': 2, 'size': 30, 'leg': 1, 'other': 3, 'hp': 25}}
DECK_MODE = 'duo'
DECK = DECK_MODES[DECK_MODE]
DECK_SIZE = DECK['size']
E.HERO_HP = DECK['hp']        # здоров'я бога залежить від режиму (duo — 30)
BYID = {c['id']: c for c in C.CARDS}

# ---------------------------------------------------------------- підміна вибору цілі
_orig = {k: getattr(C, k) for k in ('best_kill', 'biggest_enemy', 'best_friend', 'worst_friend', 'dmg_any')}
_probe = None      # під час пробного запуску сюди пишемо, які функції викликались


def _alive(m):
    return isinstance(m, Minion) and not m.dead


def best_kill(g, p, n, pred=lambda m: True):
    if _probe is not None:
        _probe.append('enemy')
    t = getattr(g, 'pick', None)
    if _alive(t) and t.owner is p.opp:          # pred — лише підказка для ШІ; правила з тексту фільтрують цілі заздалегідь
        g.pick_used = True
        return t
    return _orig['best_kill'](g, p, n, pred)


def biggest_enemy(g, p, pred=lambda m: True):
    if _probe is not None:
        _probe.append('enemy')
    t = getattr(g, 'pick', None)
    if _alive(t) and t.owner is p.opp:
        g.pick_used = True
        return t
    return _orig['biggest_enemy'](g, p, pred)


def best_friend(g, p, exclude=None, pred=lambda m: True):
    if _probe is not None:
        _probe.append('friend')
    t = getattr(g, 'pick', None)
    if _alive(t) and t.owner is p and t is not exclude:
        g.pick_used = True
        return t
    return _orig['best_friend'](g, p, exclude, pred)


def worst_friend(g, p, exclude=None):
    if _probe is not None:
        _probe.append('friend')
    t = getattr(g, 'pick', None)
    if _alive(t) and t.owner is p and t is not exclude:
        g.pick_used = True
        return t
    return _orig['worst_friend'](g, p, exclude)


def dmg_any(g, p, n, spell=True):
    if _probe is not None:
        _probe.append('any')
    t = getattr(g, 'pick', None)
    if t is not None and (isinstance(t, Player) or _alive(t)):
        g.pick_used = True
        g.damage(p, t, n + (p.spellpower() if spell else 0), spell=spell)
        return
    return _orig['dmg_any'](g, p, n, spell)


import rares as R            # noqa: E402  — нагороди (Скарбниці богів); імпорт ПІСЛЯ C, але підміну робимо і в ньому

for _k, _f in (('best_kill', best_kill), ('biggest_enemy', biggest_enemy), ('best_friend', best_friend),
               ('worst_friend', worst_friend), ('dmg_any', dmg_any)):
    for _mod in (C, S, R):
        if hasattr(_mod, _k):
            setattr(_mod, _k, _f)

REWARDS = R.RARES
AI.share(C.CARDS, REWARDS, list(C.TOKENS.values()))   # картки не копіюються при переборі ходів ШІ — швидко
for _c in REWARDS:
    BYID[_c['id']] = _c
ALL_CARDS = list(C.CARDS) + list(REWARDS)


def _sandbox():
    """Партія-пісочниця: у кожного по 3 істоти, щоб ефекти мали з чим працювати."""
    rng = random.Random(1)
    filler = [c for c in C.CARDS if c['type'] == 'creature' and not c.get('bc') and c['cost'] <= 3][:6]
    p1 = Player('A', 'Аурелія', [dict(BYID['А1-01']) for _ in range(10)], 0)
    p2 = Player('B', 'Мортесса', [dict(BYID['М1-01']) for _ in range(10)], 1)
    g = Game(p1, p2, rng=rng)
    for p in (p1, p2):
        p.max_mana = p.mana = 10
        for c in filler[:3]:
            m = g.summon(p, c)
            m.exhausted = False
        p.hand = [dict(BYID['А1-01']) for _ in range(3)]
    return g, p1


TARGET = {}   # id карти → 'enemy' | 'friend' | 'any' | None


EMP_ONLY = set()     # карти, яким ціль потрібна лише з Посиленням


def classify_targets():
    for c in ALL_CARDS:
        TARGET[c['id']] = _classify(c, False)
        if c.get('emp') and not TARGET[c['id']]:
            TARGET[c['id']] = _classify(c, True)
            if TARGET[c['id']]:
                EMP_ONLY.add(c['id'])


def _classify(c, empowered):
    global _probe
    if True:
        fn = c.get('bc') if c['type'] == 'creature' else c.get('spell') if c['type'] == 'spell' else None
        if not fn:
            return None
        g, p = _sandbox()
        g.empowered = empowered
        _probe = []
        try:
            if c['type'] == 'creature':
                m = g.summon(p, c)
                fn(g, p, m)
            else:
                fn(g, p)
        except GameOver:
            pass
        except Exception:
            pass
        kinds = _probe
        _probe = None
        return kinds[0] if kinds else None


classify_targets()

# ручні виправлення: карти, що вибирають ціль усередині власного коду
_bid = {c['id']: c for c in C.CARDS}
for c in C.CARDS:
    if c['name'] == 'Свята обітниця':
        TARGET[c['id']] = 'any'
        c['spell'] = lambda g, p: (g.heal(g.pick if getattr(g, 'pick', None) is not None else p, 2), g.draw(p))

# ---------------------------------------------------------------- колоди


def packs_of(god):
    return [k for k, v in C.PACKS.items() if v[0] == god]


def neutral_packs():
    return [k for k, v in C.PACKS.items() if v[0] == NEU]


def deck_ok(god, packs):
    n = DECK['packs']
    if god not in C.GODS or len(packs) != n or len(set(packs)) != n:
        return False
    own = set(packs_of(god))
    neu = set(neutral_packs())
    k_own, k_neu = sum(p in own for p in packs), sum(p in neu for p in packs)
    # спільне правило обох режимів: хоча б одне знамено свого бога, не більше 1 нейтрального
    return k_own + k_neu == n and k_own >= 1 and k_neu <= 1


def deck_cards(packs):
    return [c['id'] for k in packs for c in C.pack_list(k)]


# ---------------------------------------------------------------- партія


class Match:
    """Одна партія двох живих гравців. seat 0 і 1."""

    def __init__(self, names, gods, decks, seed=None, classic=(False, False), hp_bonus=0, foils=(frozenset(), frozenset())):
        self.foils = [set(foils[0] or ()), set(foils[1] or ())]   # сяйливі карти кожного гравця: лише вигляд, на гру не впливають
        import variants as V           # класичні значення Броні для окремих гравців (див. variants.py)
        self.rng = random.Random(seed)
        ps = []
        for i in range(2):
            deck = [V.card(x, classic[i]) for x in decks[i]]
            if hp_bonus:                # тест «більше здоров'я» (variants.hp_bonus)
                deck = [dict(c, hp=c['hp'] + hp_bonus) if c['type'] == 'creature' else c for c in deck]
            self.rng.shuffle(deck)
            ps.append(Player(names[i], gods[i], deck, i))
            ps[-1].classic = bool(classic[i])
        first = self.rng.randrange(2)
        self.first = first
        order = [ps[first], ps[1 - first]]
        self.g = Game(order[0], order[1], log=True, rng=self.rng)
        self.players = ps            # за місцем (seat)
        self.phase = 'mulligan'
        self.mull_done = [False, False]
        for k, p in enumerate(order):
            n = 3 if k == 0 else 4
            for _ in range(n):
                if p.deck:
                    p.hand.append(p.deck.pop())
        order[1].iskra = True
        self.winner = None
        self.fx, self.fx_n = [], 0   # події для анімацій (удари): {'n','a','t'}
        self.updated = time.time()
        self.g.log(f"Першим ходить {order[0].name} ({order[0].god}). {order[1].name} отримує Іскру.")

    # ---- допоміжне
    def P(self, seat):
        return self.players[seat]

    def active_seat(self):
        return self.g.active.seat if self.phase == 'play' else None

    def find_minion(self, uid):
        for p in self.players:
            for m in p.board:
                if m.uid == uid and not m.dead:
                    return m
        return None

    def resolve_target(self, seat, t):
        """t: {'kind':'minion','uid':..} або {'kind':'hero','seat':..} або None."""
        if not t:
            return None
        if t.get('kind') == 'hero':
            return self.P(int(t['seat']))
        if t.get('kind') == 'minion':
            return self.find_minion(int(t['uid']))
        return None

    def _finish(self, e=None):
        g = self.g
        w = g.winner
        if isinstance(w, Player):
            self.winner = w.seat
        else:
            self.winner = -1
        self.phase = 'over'
        g.log('Партію завершено: ' + (f'перемога {self.P(self.winner).name}!' if self.winner >= 0 else 'нічия'))

    def _guard(self, fn):
        try:
            fn()
            self.g.cleanup()
        except GameOver:
            self._finish()
        for p in self.players:
            self._open_foresee(p)
        self.updated = time.time()

    # ---- Передбачення N: гравець бачить N верхніх карт і сам обирає одну в руку, решта — під низ колоди
    def _open_foresee(self, p):
        while not getattr(p, 'foresee_cur', None) and getattr(p, 'foresee_q', None) and self.phase == 'play':
            n = p.foresee_q.pop(0)
            top = p.deck[-n:]
            if top:
                del p.deck[-len(top):]
                p.foresee_cur = top[::-1]          # перша — верхня карта колоди
        if self.phase != 'play':
            p.foresee_q, p.foresee_cur = [], getattr(p, 'foresee_cur', None)

    def foresee_pick(self, seat, i):
        p = self.P(seat)
        cur = getattr(p, 'foresee_cur', None)
        if not cur:
            raise ValueError('Немає вибору Передбачення')
        i = int(i)
        if not 0 <= i < len(cur):
            raise ValueError('Немає такої карти')
        pick = cur.pop(i)
        p.hand.append(pick)
        for x in cur:
            p.deck.insert(0, x)
        p.foresee_cur = None
        self.g.log(f"{p.name} обирає карту Передбачення.")
        self._guard(lambda: None)

    def _foresee_auto(self, p):
        """Якщо гравець не обрав (кінець ходу, здача) — обираємо за нього, як ШІ."""
        while getattr(p, 'foresee_cur', None):
            cur = p.foresee_cur
            ok = [k for k, x in enumerate(cur) if x['cost'] <= p.max_mana + 1]
            k = max(ok, key=lambda k: cur[k]['cost']) if ok else min(range(len(cur)), key=lambda k: cur[k]['cost'])
            self.foresee_pick(p.seat, k)

    # ---- дії
    def mulligan(self, seat, idxs):
        if self.phase != 'mulligan' or self.mull_done[seat]:
            raise ValueError('Перездачу вже зроблено')
        p = self.P(seat)
        idxs = sorted({int(i) for i in idxs if 0 <= int(i) < len(p.hand)}, reverse=True)
        back = [p.hand.pop(i) for i in idxs]
        for c in back:
            p.deck.insert(0, c)
        for _ in back:
            p.hand.append(p.deck.pop())
        self.mull_done[seat] = True
        if back:
            self.g.log(f"{p.name} перездає {len(back)} карт.")
        if all(self.mull_done):
            self.phase = 'play'
            self._guard(lambda: self.g.start_turn(self.g.p[0]))

    def _need_turn(self, seat):
        if self.phase != 'play':
            raise ValueError('Зараз не фаза гри')
        if self.g.active.seat != seat:
            raise ValueError('Зараз хід суперника')
        if getattr(self.P(seat), 'foresee_cur', None):
            raise ValueError('Спершу оберіть карту Передбачення')

    def iskra(self, seat):
        self._need_turn(seat)
        p = self.P(seat)
        if not p.iskra:
            raise ValueError('Іскри немає')
        p.iskra = False
        p.mana += 1
        p.turn_mana += 1
        self.g.log(f"{p.name} використовує Іскру (+1 мана)")

    # Карти, чия умова `can` у cards.py — справжнє правило гри (а не порада ШІ симулятора)
    RULE_CAN = set()          # обмеження цілей тепер у ENEMY_PRED/FRIEND_PRED (targets_for_card)
    # Власні правила-умови, яких немає в cards.py у «чистому» вигляді
    RULE_EXTRA = {
        'Загінне полювання': lambda g, p: any(not m.dead and 'Звір' in m.card.get('sub', '') for m in p.board)
        and any(not m.dead for m in p.opp.board),
        'Обмін заручниками': lambda g, p: any(not m.dead for m in p.board),   # без своєї істоти обміну немає
    }
    # Карти, де дружня ціль мусить бути певного виду
    FRIEND_PRED = {'Загінне полювання': lambda m: 'Звір' in m.card.get('sub', ''),
                   'Печатка вірності': lambda m: m.hired, 'Розрахунок': lambda m: m.hired}
    # обмеження ворожих цілей, записані в тексті карти (g, p, m)
    ENEMY_PRED = {'Кров за кров': lambda g, p, m: m.atk(g) <= 5,
                  'Вирок Зорі': lambda g, p, m: m.atk(g) >= 4,
                  'Терновий полон': lambda g, p, m: m.atk(g) <= 3,
                  'Вирок світла': lambda g, p, m: m.atk(g) <= 3 or g.spent(p) >= 4,
                  'Похоронний дзвін': lambda g, p, m: m.hp <= 2,
                  'Вітер у кронах': lambda g, p, m: m.card.get('cost', 0) <= 3,
                  'Учень вежі': lambda g, p, m: m.atk(g) <= 2,
                  'Алхімік-перетворювач': lambda g, p, m: m.card.get('cost', 0) <= 2,
                  # Каліксар
                  'Банкрутство': lambda g, p, m: m.atk(g) <= 4,
                  'Обмін заручниками': lambda g, p, m: m.atk(g) <= 4,
                  'Вербувальник у таверні': lambda g, p, m: m.atk(g) <= 2,
                  'Ватажок за гроші': lambda g, p, m: m.atk(g) <= 3,
                  'Перекупник': lambda g, p, m: m.atk(g) <= 4,
                  'Подвійна платня': lambda g, p, m: m.atk(g) <= 3,
                  'Зрадницький поцілунок': lambda g, p, m: m.atk(g) <= 1,
                  'Отруєний кубок': lambda g, p, m: m.debt > 0,
                  'Стягувач боргів': lambda g, p, m: m.debt > 0,
                  'Аукціоніст': lambda g, p, m: m.atk(g) <= 3,
                  'Боргова яма': lambda g, p, m: m.debt >= 2,
                  }

    def playable(self, p, c):
        """Лише правила гри: мана, місце на полі/для пасток, наявність цілі.
        Евристики ШІ з cards.py (`can` — «чи варто») тут НЕ застосовуються: живий гравець вирішує сам."""
        g = self.g
        if g.cost(p, c) > p.mana:
            return False
        t = c['type']
        if t == 'creature':
            return len(p.board) < BOARD_MAX
        if t == 'trap':
            return len(p.traps) < TRAP_MAX
        if t == 'spell':
            if c['name'] in self.RULE_CAN and c.get('can'):
                return bool(c['can'](g, p))
            if c['name'] in self.RULE_EXTRA and not self.RULE_EXTRA[c['name']](g, p):
                return False
            if TARGET.get(c['id']) in ('enemy', 'friend') and not self.targets_for_card(p, c):
                return False
        return True

    def targets_for_card(self, p, c):
        kind = TARGET.get(c['id'])
        o = p.opp
        if kind == 'enemy':
            pe = self.ENEMY_PRED.get(c['name'], lambda g, p, m: True)
            return [m for m in o.board if not m.dead and pe(self.g, p, m)]
        if kind == 'friend':
            beast = 'Звір' in c.get('text', '')          # «дружній Звір» у тексті — лише Звірі
            pred = self.FRIEND_PRED.get(c['name'], (lambda m: 'Звір' in m.card.get('sub', '')) if beast else (lambda m: True))
            return [m for m in p.board if not m.dead and pred(m)]
        if kind == 'any':
            return [m for pl in (p, o) for m in pl.board if not m.dead] + [o, p]
        return []

    def play(self, seat, idx, target=None, echo=False, pos=None):
        self._need_turn(seat)
        p = self.P(seat)
        zone = p.echo_zone if echo else p.hand
        if not (0 <= idx < len(zone)):
            raise ValueError('Немає такої карти')
        c = zone[idx]
        if not self.playable(p, c):
            raise ValueError('Цю карту зараз не можна зіграти')
        t = self.resolve_target(seat, target)
        allowed = self.targets_for_card(p, c)
        if t is not None and t not in allowed:
            raise ValueError('Невірна ціль')
        g = self.g
        g.pick = t
        g.pick_used = False
        g.human = True          # рішення за людину: ШІ-евристики (напр. Поглинання) не втручаються
        try:                    # pos — місце на полі (Сусідство); None = у кінець
            pos = None if pos is None or c['type'] != 'creature' else max(0, min(int(pos), len(p.board)))
        except (TypeError, ValueError):
            pos = None

        def go():
            g.play(p, c, None, from_echo=echo, pos=pos)
        try:
            self._guard(go)
        finally:
            g.pick = None
            g.human = False

    def order_targets(self, p, m):
        k = m.card.get('order_kind')
        o = p.opp
        if k == 'friend':
            return [x for x in p.board if not x.dead]
        if k == 'enemy':
            return [x for x in o.board if not x.dead]
        if k == 'any':
            return [x for pl in (p, o) for x in pl.board if not x.dead] + [o, p]
        return []

    def order(self, seat, uid, target=None):
        """Наказ: істота виконує свій наказ (не витрачає атаку)."""
        self._need_turn(seat)
        p = self.P(seat)
        m = self.find_minion(int(uid))
        if m is None or m.owner is not p:
            raise ValueError('Немає такої істоти')
        g = self.g
        if not g.order_ok(m):
            raise ValueError('Наказ зараз недоступний')
        t = self.resolve_target(seat, target)
        allowed = self.order_targets(p, m)
        if m.card.get('order_kind') and (t is None or t not in allowed):
            raise ValueError('Оберіть ціль наказу')
        g.pick = t
        g.pick_used = False
        g.human = True
        g.casting = None
        try:
            self._guard(lambda: g.use_order(p, m))
        finally:
            g.pick = None
            g.human = False

    def attack(self, seat, uid, target):
        self._need_turn(seat)
        p = self.P(seat)
        a = self.find_minion(int(uid))
        if a is None or a.owner is not p:
            raise ValueError('Немає такої істоти')
        if not a.can_attack() or a.atk(self.g) <= 0:
            raise ValueError('Ця істота зараз не може атакувати')
        rushing = a.exhausted and not a.has('Ривок')
        legal = self.g.legal_targets(p, rushing)
        t = self.resolve_target(seat, target)
        if t not in legal:
            raise ValueError('Цю ціль зараз не можна атакувати')
        auid = a.uid
        self.g.last_target = t
        try:
            self._guard(lambda: self.g.minion_attack(p, a, t))
        finally:
            self._fx({'kind': 'minion', 'uid': auid}, self._tref(self.g.last_target))   # Сум'яття могло змінити ціль

    def hero_attack(self, seat, target):
        self._need_turn(seat)
        p = self.P(seat)
        r = p.relic
        if not r or r['card'].get('no_attack') or p.hero_attacked or p.hero_frozen or r['atk'] + p.hero_temp_atk <= 0:
            raise ValueError('Бог зараз не може атакувати')
        legal = self.g.legal_targets(p, False)
        t = self.resolve_target(seat, target)
        if t not in legal:
            raise ValueError('Цю ціль зараз не можна атакувати')
        self._fx({'kind': 'hero', 'seat': seat}, self._tref(t))
        self._guard(lambda: self.g.hero_attack(p, t))

    def _fx(self, a, t):
        self.fx_n += 1
        self.fx = (self.fx + [{'n': self.fx_n, 'a': a, 't': t}])[-6:]

    def power_info(self, p):
        god = C.GODS[p.god]
        cost = S.power_cost(p)
        kind = {'Ферон': 'friend', 'Селестор': 'any', 'Каліксар': 'enemy'}.get(p.god)
        ok = (not p.power_used) and p.mana >= cost
        if p.god == 'Аурелія' and len(p.board) >= BOARD_MAX:
            ok = False
        if p.god == 'Ферон' and not any(not m.dead for m in p.board):
            ok = False
        if p.god == 'Мортесса' and not p.deck:
            ok = False
        if p.god == 'Каліксар' and not any(not m.dead for m in p.opp.board):
            ok = False
        return {'name': god['power'], 'cost': cost, 'text': god.get('power_text', ''), 'target': kind, 'ok': ok}

    def power(self, seat, target=None):
        self._need_turn(seat)
        p = self.P(seat)
        info = self.power_info(p)
        if not info['ok']:
            raise ValueError('Силу бога зараз не можна використати')
        g = self.g
        t = self.resolve_target(seat, target)

        def go():
            p.mana -= info['cost']
            p.power_used = True
            g.log(f"  {p.name}: сила «{info['name']}»")
            if p.god == 'Аурелія':
                g.summon(p, C.TOKENS['Вартовий'], token=True)
            elif p.god == 'Мортесса':
                g.hit_hero(p, 1)
                g.draw(p)
            elif p.god == 'Ферон':
                f = [m for m in p.board if not m.dead]
                tt = t if (_alive(t) and t.owner is p) else max(f, key=lambda m: m.value(g))
                g.grow(tt, 1)
            elif p.god == 'Селестор':
                tt = t if (isinstance(t, Player) or _alive(t)) else p.opp
                g.damage(p, tt, 1)
            elif p.god == 'Каліксар':
                es = [m for m in p.opp.board if not m.dead]
                tt = t if (_alive(t) and t.owner is p.opp) else max(es, key=lambda m: (m.debt, m.value(g)))
                g.add_debt(p, tt, 1)
        self._guard(go)

    def end_turn(self, seat):
        if self.phase == 'play' and self.g.active.seat == seat:
            self._foresee_auto(self.P(seat))
        self._need_turn(seat)
        g = self.g
        p = self.P(seat)

        def go():
            g.end_turn(p)
            g.cleanup()
            if g.turn >= 160:
                g.winner = 'timeout'
                raise GameOver()
            nxt = p.opp
            if getattr(p, 'extra_turns', 0) > 0:      # Зупинене Небо: ще один хід того самого гравця
                p.extra_turns -= 1
                nxt = p
            g.start_turn(nxt)
        self._guard(go)

    # ---- комп'ютерний суперник: хід по етапах (сервер робить паузи між ними, щоб людина бачила дії)
    BOT_STAGES = 7

    def bot_mulligan(self, seat):
        p = self.P(seat)
        self.mulligan(seat, [i for i, c in enumerate(p.hand) if c['cost'] >= 5])

    def bot_step(self, seat, stage):
        """0 карти · 1 сила (Ферон) · 2 атаки · 3 карти · 4 сила · 5 атаки · 6 кінець ходу. Логіка — ШІ симулятора (sim.py)."""
        self._need_turn(seat)
        g, p = self.g, self.P(seat)
        if stage >= 6:
            self.end_turn(seat)
            return
        orig_ma, orig_ha = g.minion_attack, g.hero_attack

        def ma(pp, a, t):           # удари ШІ теж показуємо анімацією
            g.last_target = t
            auid = a.uid
            try:
                orig_ma(pp, a, t)
            finally:
                self._fx({'kind': 'minion', 'uid': auid}, self._tref(g.last_target))

        def ha(pp, t):
            self._fx({'kind': 'hero', 'seat': seat}, self._tref(t))
            orig_ha(pp, t)

        def go():
            if stage in (0, 3):
                S.play_phase(g, p)
            elif stage == 1 and p.god == 'Ферон' or stage == 4:
                S.use_power(g, p)
            elif stage in (2, 5):
                S.attack_phase(g, p)
        g.minion_attack, g.hero_attack = ma, ha
        try:
            self._guard(go)
        finally:
            del g.minion_attack, g.hero_attack

    BOT_LEVEL = 2                 # 0 легкий (новачки) · 1 простий ШІ симулятора по етапах (bot_step) · 2 сильний (ai_smart)
    BOT_MAX_ACTS = 25
    EASY_PLAYS = 2                # легкий бот: не більше карт за хід

    @property
    def BOT_SMART(self):          # сервер: True — бот ходить по одній дії (bot_smart_step), False — по етапах (bot_step)
        return self.BOT_LEVEL != 1

    def _easy_choose(self, g, p):
        """Легкий бот: до EASY_PLAYS випадкових карт за хід, атаки у випадкові цілі, без сили бога й без Іскри."""
        acts = [a for a in AI.actions(g, p) if a[0] != 'power']
        plays = [a for a in acts if a[0] == 'play']
        atks = [a for a in acts if a[0] in ('atk', 'hero')]
        if plays and getattr(p, 'bot_plays', 0) < self.EASY_PLAYS and self.rng.random() < .85:
            p.bot_plays = getattr(p, 'bot_plays', 0) + 1
            return self.rng.choice(plays)
        if atks and self.rng.random() < .8:
            return self.rng.choice(atks)
        return ('end',)

    def bot_smart_step(self, seat):
        """Одна дія сильного ШІ (ai_smart.choose). Повертає назву дії: 'play' / 'atk' / 'hero' / 'power' / 'end'.
        На 'end' хід уже завершено. Перша дія ходу — Іскра й Накази, як у симуляціях."""
        self._need_turn(seat)
        g, p = self.g, self.P(seat)
        self._foresee_auto(p)
        if getattr(p, 'bot_turn', None) != g.turn:      # перша дія цього ходу
            p.bot_turn = g.turn; p.bot_acts = 0; p.bot_plays = 0
            if self.BOT_LEVEL >= 2 and p.iskra and any(g.cost(p, c) == p.mana + 1 for c in p.hand if c['type'] != 'trap'):
                self.iskra(seat)
            if self.BOT_LEVEL >= 2:
                self._guard(lambda: S.use_orders(g, p))
            if self.phase != 'play':
                return 'end'
        p.bot_acts += 1
        pick = AI.choose if self.BOT_LEVEL >= 2 else self._easy_choose
        a = pick(g, p) if p.bot_acts <= self.BOT_MAX_ACTS else ('end',)
        if a[0] == 'end':
            self.end_turn(seat)
            return 'end'
        orig_ma, orig_ha = g.minion_attack, g.hero_attack

        def ma(pp, m, t):
            g.last_target = t
            auid = m.uid
            try:
                orig_ma(pp, m, t)
            finally:
                self._fx({'kind': 'minion', 'uid': auid}, self._tref(g.last_target))

        def ha(pp, t):
            self._fx({'kind': 'hero', 'seat': seat}, self._tref(t))
            orig_ha(pp, t)
        res = []
        g.minion_attack, g.hero_attack = ma, ha
        try:
            self._guard(lambda: res.append(AI.apply(g, p, a)))
        finally:
            del g.minion_attack, g.hero_attack
        if res and res[0] == 'noop' and self.phase == 'play':     # дія нічого не змінила — завершуємо хід, щоб не зациклитись
            self.end_turn(seat)
            return 'end'
        return a[0]

    def concede(self, seat):
        if self.phase == 'over':
            return
        self.conceded = seat
        self.g.winner = self.P(1 - seat)
        self.g.log(f"{self.P(seat).name} здається.")
        self._finish()

    # ---- подання стану для конкретного гравця
    def minion_view(self, m, viewer_seat):
        g = self.g
        st = []
        if m.has('Охоронець'):
            st.append('Охоронець')
        if m.shield:
            st.append('Щит')
        if m.armor:
            st.append(f'Броня {m.armor}')
        if m.stealth:
            st.append('Тінь')
        if m.ward:
            st.append('Оберіг')
        if m.frozen:
            st.append('Сон')
        if m.silenced:
            st.append('Прокляття')
        if m.burn:
            st.append(f'Опік {m.burn}')
        if m.rot_on:
            st.append('Гниль')
        if m.bleed:
            st.append('Кровотеча')
        if m.reborn:
            st.append('Відроджено')
        if m.counters:
            st.append(f'+{m.counters}/+{m.counters}')
        if m.debt:
            st.append(f'Борг {m.debt}/{g.debt_need(m)}')
        if m.hired:
            st.append('Найнятий')
        elif m.orig is not None:
            st.append('Перекуплений')
        # постійні вміння (для значків на міні-карті); Щит/Тінь/Оберіг/Броня — у status, бо їх можна втратити
        kw = []
        for k in ('Охоронець', 'Ривок', 'Наскок', 'Смертоносність', 'Вампіризм', 'Лють', 'Подвійний удар', 'Надмір', "Сум'яття"):
            if m.has(k):
                kw.append(k)
        if not m.silenced:
            if m.card.get('thorns'):
                kw.append(f"Шипи {m.card['thorns']}")
            if m.regen:
                kw.append(f"Регенерація {m.regen}")
            if 'Відродження' in m.kws and not m.reborn:
                kw.append('Відродження')
            if m.card.get('aura_adj_atk'):
                kw.append('Сусідство')
        mine = m.owner.seat == viewer_seat
        order = None
        if m.card.get('order') and not m.silenced:
            ok = bool(mine and self.phase == 'play' and g.order_ok(m))
            order = {'ok': ok, 'cd': m.order_cd, 'n': m.card.get('order_n', 2), 'kind': m.card.get('order_kind'),
                     'fresh': m.fresh,
                     'targets': [self._tref(t) for t in self.order_targets(m.owner, m)] if ok else []}
        can = mine and g.active is m.owner and self.phase == 'play' and m.can_attack() and m.atk(g) > 0
        fo = self.foils[(m.orig or m.owner).seat] if hasattr(self, 'foils') else ()
        return {'uid': m.uid, 'id': m.card.get('id') or ('Т:' + m.card['name']), 'classic': bool(m.card.get('classic')), 'name': m.name,
                'foil': (not m.token) and m.card.get('id') in fo,
                'atk': m.atk(g), 'hp': m.hp, 'maxhp': m.maxhp, 'base_atk': m.card['atk'], 'base_hp': m.card['hp'],
                'dmg': m.dmg, 'token': m.token, 'status': st, 'kw': kw, 'can_attack': can, 'order': order,
                'rushing': bool(can and m.exhausted and not m.has('Ривок')),
                'targets': self._attack_targets(m) if can else []}

    def _attack_targets(self, m):
        rushing = m.exhausted and not m.has('Ривок')
        out = []
        for t in self.g.legal_targets(m.owner, rushing):
            out.append({'kind': 'hero', 'seat': t.seat} if isinstance(t, Player) else {'kind': 'minion', 'uid': t.uid})
        return out

    def _tref(self, t):
        return {'kind': 'hero', 'seat': t.seat} if isinstance(t, Player) else {'kind': 'minion', 'uid': t.uid}

    def card_view(self, p, c, i, echo=False):
        g = self.g
        mine_turn = self.phase == 'play' and g.active is p
        kind = TARGET.get(c['id'])
        if c['id'] in EMP_ONLY and not (mine_turn and g.spent(p) >= c['emp']):
            kind = None
        return {'i': i, 'id': c['id'], 'name': c['name'], 'type': c['type'], 'cost': g.cost(p, c), 'base_cost': c['cost'],
                'atk': c.get('atk'), 'hp': c.get('hp'), 'base_hp': BYID[c['id']].get('hp') if c['id'] in BYID else c.get('hp'), 'text': c.get('text', ''), 'echo': echo, 'classic': bool(c.get('classic')), 'foil': c['id'] in self.foils[p.seat] if hasattr(self, 'foils') else False,
                'playable': bool(mine_turn and self.playable(p, c)), 'target': kind,
                'emp': bool(c.get('emp')) and mine_turn and g.spent(p) >= c['emp'],
                'targets': [self._tref(t) for t in self.targets_for_card(p, c)] if kind else []}

    def view(self, seat):
        g = self.g
        me, op = self.P(seat), self.P(1 - seat)

        def side(p, own):
            d = {'seat': p.seat, 'classic': getattr(p, 'classic', False), 'name': p.name, 'god': p.god, 'hp': p.hp, 'mana': p.mana, 'max_mana': p.max_mana,
                 'deck': len(p.deck), 'hand_n': len(p.hand), 'grave': len(p.grave),
                 'grave_top': p.grave[-1]['id'] if p.grave and p.grave[-1].get('id') else None,
                 'traps': len(p.traps), 'iskra': p.iskra,
                 'board': [self.minion_view(m, seat) for m in p.board if not m.dead],
                 'relic': ({'id': p.relic['card']['id'], 'name': p.relic['card']['name'], 'atk': p.relic['atk'] + p.hero_temp_atk,
                            'dur': p.relic['dur']} if p.relic else None),
                 'power': self.power_info(p)}
            if own:
                d['hand'] = [self.card_view(p, c, i) for i, c in enumerate(p.hand)]
                d['echo'] = [self.card_view(p, c, i, True) for i, c in enumerate(p.echo_zone)]
                d['trap_ids'] = [c['id'] for c in p.traps]
                fc = getattr(p, 'foresee_cur', None)
                d['foresee'] = [{'i': k, 'id': c['id'], 'name': c['name'], 'cost': c['cost'], 'classic': bool(c.get('classic'))}
                                for k, c in enumerate(fc)] if fc else None
                r = p.relic
                d['hero_can_attack'] = bool(self.phase == 'play' and g.active is p and r and not r['card'].get('no_attack')
                                            and not p.hero_attacked and not p.hero_frozen and r['atk'] + p.hero_temp_atk > 0)
                d['hero_targets'] = [self._tref(t) for t in g.legal_targets(p, False)] if d['hero_can_attack'] else []
                pt = d['power']['target']
                d['power_targets'] = ([self._tref(m) for m in p.board if not m.dead] if pt == 'friend' else
                                      [self._tref(m) for m in p.opp.board if not m.dead] if pt == 'enemy' else
                                      [self._tref(t) for pl in (p, p.opp) for t in [m for m in pl.board if not m.dead] + [pl]]
                                      if pt == 'any' else [])
            return d
        return {'phase': self.phase, 'turn': g.turn, 'you': seat, 'active': self.active_seat(),
                'mull_done': self.mull_done[seat], 'opp_mull_done': self.mull_done[1 - seat],
                'winner': self.winner, 'me': side(me, True), 'opp': side(op, False),
                'log': self._log_for(seat), 'log_n': len(g.lines), 'fx': self.fx}

    def _log_for(self, seat):
        """Останні рядки журналу; викладену суперником пастку видно лише як «X ставить пастку»."""
        g = self.g
        n = len(g.lines)
        sec = getattr(g, 'secret', {})
        return [sec[i][1] if i in sec and sec[i][0] != seat else g.lines[i] for i in range(max(0, n - 60), n)]
