# -*- coding: utf-8 -*-
"""Сценарії з рев'ю 14.12.2026 (docs/REVIEW_2026-12-14.md): повтор команди, реванш із ботом, атомарний запис партії,
Вирок Зорі, Обмін заручниками, частковий вибір відкладених карт.
Запуск: PYTHONUTF8=1 python tests/test_review_fixes.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, importlib, asyncio, sqlite3
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
sys.path.insert(0, ROOT)
os.chdir(os.path.join(ROOT, 'online'))
os.environ['VB_DB'] = os.path.join(tempfile.mkdtemp(), 't.sqlite')
os.environ['VB_GUESTS'] = '1'
import server as S
S = importlib.reload(S)
import game_core as GC
import cards as C

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


class WS:
    """Фальшивий сокет: збирає надіслані повідомлення."""
    def __init__(self):
        self.out = []
        self.state = type('st', (), {'lang': 'uk'})()

    async def send_text(self, s):
        import json
        self.out.append(json.loads(s))


def room2(u0='tgA', u1='tgB'):
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    for u in (u0, u1):
        r.seats.append({'uid': u, 'name': u, 'deck': None})
    return r


def deck_msg(god, packs):
    return {'t': 'deck', 'god': god, 'packs': packs}


async def h(r, uid, msg, ws=None):
    ws = ws or WS()
    async with r.lock:
        await S.handle(r, uid, msg, ws)
    await S.drain(ws)
    return ws


# ---------------------------------------------------------------- 1.1 повтор команди
async def t_duplicate():
    r = room2()
    await h(r, 'tgA', deck_msg('Аурелія', ['А1', 'А2', 'А3']))
    await h(r, 'tgB', deck_msg('Ферон', ['Ф1', 'Ф2', 'Ф3']))
    m = r.match
    await h(r, 'tgA', {'t': 'act', 'a': 'mulligan', 'idx': [], 'v': r.ver})
    await h(r, 'tgB', {'t': 'act', 'a': 'mulligan', 'idx': [], 'v': r.ver - 1})   # обмін руки не залежить від суперника
    check('обмін руки з версією до ходу суперника приймається', m.mull_done == [True, True], m.mull_done)
    s = m.active_seat(); uid = r.seats[s]['uid']; p = m.P(s)
    p.mana = p.turn_mana = 10
    i = next(k for k, c in enumerate(p.hand) if m.playable(p, c) and c['type'] == 'creature')
    v = r.ver
    hand0, mana0 = len(p.hand), p.mana
    await h(r, uid, {'t': 'act', 'a': 'play', 'i': i, 'v': v})
    hand1, mana1 = len(p.hand), p.mana
    ws = WS(); r.socks.setdefault(uid, set()).add(ws)
    await h(r, uid, {'t': 'act', 'a': 'play', 'i': i, 'v': v}, ws)     # той самий запит ще раз
    check('повтор команди з тією ж версією не грає іншу карту', len(p.hand) == hand1 and p.mana == mana1 and hand1 == hand0 - 1,
          (hand0, hand1, len(p.hand), mana0, mana1, p.mana))
    check('на застарілу команду сервер надсилає актуальний стан', any(x.get('t') == 'state' and x.get('ver') == r.ver for x in ws.out))
    await h(r, uid, {'t': 'act', 'a': 'play', 'i': 0, 'v': r.ver}) if p.hand and m.playable(p, p.hand[0]) else None
    # стара партія → реванш → команда з версією старої партії відхиляється
    await h(r, uid, {'t': 'act', 'a': 'concede'})
    old_v = r.ver
    await h(r, 'tgA', {'t': 'rematch'}); await h(r, 'tgB', {'t': 'rematch'})
    m2 = r.match
    check('реванш: нова партія', m2 is not m and m2.phase == 'mulligan')
    await h(r, 'tgA', {'t': 'act', 'a': 'mulligan', 'idx': [0, 1], 'v': old_v - 3})
    check('обмін руки з попередньої партії не застосовується', not m2.mull_done[0])


# ---------------------------------------------------------------- 1.2 реванш із ботом
async def t_bot_rematch():
    S.ROOMS.clear()
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    r.seats.append({'uid': 'tgC', 'name': 'C', 'deck': None})
    await h(r, 'tgC', deck_msg('Аурелія', ['А1', 'А2', 'А3']))
    await h(r, 'tgC', {'t': 'bot'})
    S.bot_drive(r)
    hs = r.seat_of('tgC')
    await h(r, 'tgC', {'t': 'act', 'a': 'mulligan', 'idx': []})
    await asyncio.sleep(1.0)                      # бот теж обмінює руку
    # гравець здається, поки бот «думає», і одразу бере реванш
    await h(r, 'tgC', {'t': 'act', 'a': 'concede'})
    await h(r, 'tgC', {'t': 'rematch'})
    m2 = r.match
    await h(r, 'tgC', {'t': 'act', 'a': 'mulligan', 'idx': []})
    for _ in range(40):
        await asyncio.sleep(0.1)
        if m2.phase == 'play':
            break
    check('швидкий реванш із ботом: нова партія починається', m2.phase == 'play', m2.phase)
    check('бот працює саме для нової партії', getattr(r, 'bot_for', None) is m2)
    for t in asyncio.all_tasks():
        if t is not asyncio.current_task():
            t.cancel()


# ---------------------------------------------------------------- 1.3 атомарний запис
def t_atomic():
    S.ROOMS.clear()
    r = room2('tgD', 'tgE')
    r.seats[0]['deck'] = {'god': 'Аурелія', 'packs': ['А1', 'А2', 'А3'], 'cards': GC.deck_cards(['А1', 'А2', 'А3'])[:GC.DECK_SIZE]}
    r.seats[1]['deck'] = {'god': 'Ферон', 'packs': ['Ф1', 'Ф2', 'Ф3'], 'cards': GC.deck_cards(['Ф1', 'Ф2', 'Ф3'])[:GC.DECK_SIZE]}
    S.start_match(r)
    m = r.match
    m.mulligan(0, []); m.mulligan(1, [])
    con = sqlite3.connect(os.environ['VB_DB'])
    con.execute("CREATE TRIGGER block_games BEFORE INSERT ON games BEGIN SELECT RAISE(ABORT, 'test block'); END")
    con.commit()
    m.concede(1)
    S.after_action(r)
    wins = con.execute("SELECT wins FROM profile WHERE uid='tgD'").fetchone()
    games = con.execute("SELECT COUNT(*) FROM games WHERE p0='tgD'").fetchone()[0]
    check('збій запису історії не змінює профіль', wins is None and games == 0 and not r.recorded, (wins, games))
    con.execute('DROP TRIGGER block_games'); con.commit()
    S.after_action(r); S.after_action(r)               # повтор після відновлення (і ще раз)
    wins = con.execute("SELECT wins FROM profile WHERE uid='tgD'").fetchone()
    games = con.execute("SELECT COUNT(*) FROM games WHERE p0='tgD'").fetchone()[0]
    check('після відновлення — рівно одна партія й одна перемога', games == 1 and wins and wins[0] == 1 and r.recorded, (wins, games))
    r.recorded = False                                 # навіть якщо позначку втрачено — gid не дає задвоїти
    S.after_action(r)
    games = con.execute("SELECT COUNT(*) FROM games WHERE p0='tgD'").fetchone()[0]
    wins = con.execute("SELECT wins FROM profile WHERE uid='tgD'").fetchone()[0]
    check('gid захищає від повторного запису партії', games == 1 and wins == 1, (games, wins))
    con.close()


# ---------------------------------------------------------------- 2. карти
def vanilla(a, hp, name='X'):
    return {'id': 'T-' + name, 'name': name, 'type': 'creature', 'cost': 1, 'atk': a, 'hp': hp, 'god': 'Нейтральні', 'kw': [], 'text': ''}


def fresh():
    m = GC.Match(['A', 'B'], ['Аурелія', 'Каліксар'], [GC.deck_cards(['А1', 'А2', 'А3'])[:30], GC.deck_cards(['К1', 'К2', 'К3'])[:30]], seed=3)
    m.mulligan(0, []); m.mulligan(1, [])
    s = m.active_seat()
    return m, m.P(s), m.P(1 - s)


def t_cards():
    B = {c['id']: c for c in list(C.CARDS) + list(GC.REWARDS)}
    verdict = next(c for c in C.CARDS if c['name'] == 'Вирок Зорі')
    swap = next(c for c in C.CARDS if c['name'] == 'Обмін заручниками')
    m, p, o = fresh()
    a3, a4, a5 = (m.g.summon(o, vanilla(k, 6, name=f'A{k}')) for k in (3, 4, 5))
    check('Вирок Зорі: цілі з атакою 4 і 5, без 3', m.targets_for_card(p, verdict) == [a4, a5], [x.name for x in m.targets_for_card(p, verdict)])
    m, p, o = fresh()
    m.g.summon(o, vanilla(4, 4, name='T4'))
    p.mana = 10
    check('Вирок Зорі доступний з єдиною ціллю з атакою 4', m.playable(p, verdict))
    # Обмін заручниками
    m, p, o = fresh(); p.mana = 10
    m.g.summon(o, vanilla(2, 2, name='E'))
    check('Обмін заручниками без своєї істоти недоступний', not m.playable(p, swap))
    m, p, o = fresh(); p.mana = 10
    e = m.g.summon(o, vanilla(2, 2, name='E'))
    mine = [m.g.summon(p, vanilla(1, 1, name=f'M{k}')) for k in range(6)]
    check('повне поле: обмін доступний', m.playable(p, swap))
    swap['spell'](m.g, p)
    check('повне поле: обидві істоти перейшли (6 і 1)', e.owner is p and len(p.board) == 6 and len(o.board) == 1,
          (e.owner is p, len(p.board), len(o.board)))


# ---------------------------------------------------------------- 2. частковий вибір відкладених карт
async def t_aside():
    S.ROOMS.clear()
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    r.seats.append({'uid': 'tgF', 'name': 'F', 'deck': None})
    have = [c['id'] for c in GC.REWARDS if c['god'] in ('Аурелія', GC.NEU) and c['rarity'] != 'Л' and not c.get('ref_only')][:2]
    con = sqlite3.connect(os.environ['VB_DB'])
    for cid in have:
        con.execute("INSERT INTO coll(uid, card, why, ts, opened) VALUES ('tgF', ?, 't', 0, 1)", (cid,))
    con.commit(); con.close()
    base = GC.deck_cards(['А1', 'А2', 'А3'])
    need = len(base) + len(have) - GC.DECK_SIZE
    ok = True
    for _ in range(15):
        await h(r, 'tgF', {'t': 'deck', 'god': 'Аурелія', 'packs': ['А1', 'А2', 'А3'], 'rewards': have, 'aside': [0]})
        cards = r.seats[0]['deck']['cards']
        left = [c for i, c in enumerate(base) if i == 0]
        ok = ok and len(cards) == GC.DECK_SIZE and cards.count(base[0]) <= base.count(base[0]) - 1
    check(f'вибрана для відкладання карта відкладається, решту ({need - 1}) добрано навмання', ok)


async def main():
    await t_duplicate()
    await t_bot_rematch()
    t_atomic()
    t_cards()
    await t_aside()


asyncio.run(main())
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{d}]'))
print(f'{len(RES) - len(bad)}/{len(RES)}')
sys.exit(1 if bad else 0)
