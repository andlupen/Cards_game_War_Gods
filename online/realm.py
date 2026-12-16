# -*- coding: utf-8 -*-
"""Спільний край — другий крок «Війни за землі» (TERRITORY.md): кілька гравців на одній карті, яка росте разом із ними.

Тут лише правила й база, без мережі й екрана; усі функції беруть відкрите з'єднання (див. march.py).
Дику землю боронить бот. За чужу землю двоє грають справжню партію: власник має 24 години, щоб прийти.
Не прийшов — нападник грає проти його колоди, якою керує бот. Карта рахується з зерна краю, у базі — лише захоплене.
"""
import json
import random
import time

import march
from march import CENTER, TRIBUTE_CHEST, TRIBUTE_FROM, _days, around, dist

DAY = 24 * 3600
ORDERS_DAY, ORDERS_MAX = 4, 8            # для першої проби; після неї переглянути
REBIRTH = 10                             # менше ділянок — на наказ більше щодня
REALM_SIZE = 50
GAP = 5                                  # між столицями: рідні землі плюс дві дикі ділянки
RESERVE = 7 * DAY                        # стільки 12 ділянок навколо рідних земель бере лише сам новачок
ANSWER = DAY                             # стільки власник має, щоб прийти на бій
SIEGE_TTL = {'wild': DAY, 'land': ANSWER + DAY}
LOSSES_MAX = 2
DEFENDER_MAX = 2                         # втрат і облог на одного власника за добу
PAIR_MAX = 3                             # облог на добу від того самого гравця
GOD_LANDS = 16                           # більше ділянок бог сам не бере
GOD_START = 3                            # стільки диких ділянок бог має одразу, щоб сусідам було за що битися
GOD_RING = 9                             # так далеко від центру стоять столиці богів
GOD_REST = 6 * 3600                      # перерва між діями бога
GOD_PREY = 10                            # на гравця з меншою землею боги не нападають
VIEW = 4                                 # на скільки ділянок видно навколо своїх земель

COLS = ('id', 'realm', 'q', 'r', 'attacker', 'defender', 'need', 'wins', 'losses', 'garrison', 'started', 'answer_by', 'ends')
SEL = f"SELECT {', '.join(COLS)} FROM r_siege WHERE state='on' AND "


def init_db(con):
    con.execute('CREATE TABLE IF NOT EXISTS r_realm(id INTEGER PRIMARY KEY AUTOINCREMENT, seed TEXT NOT NULL, started REAL NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS r_player(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT UNIQUE NOT NULL, realm INTEGER NOT NULL, patron TEXT NOT NULL, '
                'cap_q INTEGER NOT NULL, cap_r INTEGER NOT NULL, orders INTEGER NOT NULL, orders_day TEXT NOT NULL, reserve_until REAL NOT NULL, '
                "tribute INTEGER NOT NULL DEFAULT 0, tribute_day TEXT NOT NULL DEFAULT '', joined REAL NOT NULL, UNIQUE(realm, cap_q, cap_r))")
    con.execute('CREATE TABLE IF NOT EXISTS r_hex(realm INTEGER, q INTEGER, r INTEGER, owner TEXT NOT NULL, ts REAL NOT NULL, prev TEXT, PRIMARY KEY(realm, q, r))')
    con.execute('CREATE TABLE IF NOT EXISTS r_siege(id INTEGER PRIMARY KEY AUTOINCREMENT, realm INTEGER NOT NULL, q INTEGER NOT NULL, r INTEGER NOT NULL, '
                'attacker TEXT NOT NULL, defender TEXT, need INTEGER NOT NULL, wins INTEGER NOT NULL DEFAULT 0, losses INTEGER NOT NULL DEFAULT 0, garrison TEXT, '
                "day TEXT NOT NULL, started REAL NOT NULL, answer_by REAL NOT NULL, ends REAL NOT NULL, ended REAL, state TEXT NOT NULL DEFAULT 'on')")      # on | won | lost | left | expired
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS r_siege_hex ON r_siege(realm, q, r) WHERE state='on'")
    con.execute('CREATE INDEX IF NOT EXISTS r_siege_att ON r_siege(attacker, state)')
    con.execute('CREATE INDEX IF NOT EXISTS r_siege_def ON r_siege(defender, state)')
    con.execute('CREATE TABLE IF NOT EXISTS r_battle(gid TEXT PRIMARY KEY, siege INTEGER NOT NULL, live INTEGER NOT NULL, won INTEGER, ts REAL NOT NULL)')
    con.execute('CREATE UNIQUE INDEX IF NOT EXISTS r_battle_open ON r_battle(siege) WHERE won IS NULL')
    con.execute('CREATE TABLE IF NOT EXISTS r_deck(uid TEXT PRIMARY KEY, god TEXT NOT NULL, cards TEXT NOT NULL, ts REAL NOT NULL)')


# ---------------------------------------------------------------- карта
def ring(k, at=CENTER):
    return [(q + at[0], r + at[1]) for q, r in march.ring(k)] if k else [tuple(at)]


def _seed(con, realm):
    return con.execute('SELECT seed FROM r_realm WHERE id=?', (realm,)).fetchone()[0]


def _kind(seed, h):
    """Вид дикої ділянки. Карта без країв: кожна ділянка рахується окремо."""
    if h == CENTER:
        return 'crater'
    return 'treasury' if random.Random(f'{seed}:{h[0]}:{h[1]}').random() < 1 / 12 else 'wild'


def _god(seed, h, gods):
    """Землі богів — плями приблизно по 20 ділянок, а не строкатий килим."""
    return random.Random(f'{seed}:god:{(h[0] + h[1] // 2) // 5}:{h[1] // 4}').choice(list(gods))


def is_god(uid):
    """Бог-суперник: за нього грає комп'ютер. У грі він так і підписаний, за людину не видаємо."""
    return bool(uid) and uid.startswith('god:')


def kind(con, realm, h):
    return _kind(_seed(con, realm), h)


def _land(con, realm):
    """(гравці краю {uid: рядок}, власники {ділянка: uid}, рідні ділянки {ділянка: uid})."""
    pl = {u: {'id': i, 'patron': p, 'cap': (q, r), 'reserve': x} for u, i, p, q, r, x in
          con.execute('SELECT uid, id, patron, cap_q, cap_r, reserve_until FROM r_player WHERE realm=?', (realm,))}
    home = {h: u for u, p in pl.items() for h in [p['cap']] + around(p['cap'])}
    own = {(q, r): u for q, r, u in con.execute('SELECT q, r, owner FROM r_hex WHERE realm=?', (realm,))}
    return pl, {**own, **home}, home


def owner(con, realm, h):
    return _land(con, realm)[1].get(tuple(h))


def _place(con, realm, near):
    """Найближче до near вільне місце для столиці: рідні землі й запас нікому не належать."""
    pl, own, _ = _land(con, realm)
    caps = [p['cap'] for p in pl.values()]
    for k in range(500):
        fit = [h for h in ring(k, near) if dist(h) >= GAP - 1 and all(dist(h, c) >= GAP for c in caps)
               and not any(x in own for j in range(3) for x in ring(j, h))]
        if fit:
            return min(fit, key=dist)          # з однаково близьких — ближче до центру, щоб край не розповзався


def join(con, uid, patron, gods, day, now=None, friend=None):
    """Поселити гравця: біля друга, якщо той уже має землю, інакше в першому краю, де є місце."""
    now = time.time() if now is None else now
    if patron not in gods:
        raise ValueError('Невідомий бог')
    if con.execute('SELECT 1 FROM r_player WHERE uid=?', (uid,)).fetchone():
        raise ValueError('Ти вже маєш землю в цьому краї')
    f = con.execute('SELECT realm, cap_q, cap_r FROM r_player WHERE uid=?', (friend,)).fetchone()
    if f:
        realm, near = f[0], f[1:]
    else:
        row = con.execute('SELECT w.id FROM r_realm w LEFT JOIN r_player p ON p.realm=w.id GROUP BY w.id HAVING COUNT(p.id) < ? ORDER BY w.id LIMIT 1', (REALM_SIZE,)).fetchone()
        realm, near = row[0] if row else con.execute('INSERT INTO r_realm(seed, started) VALUES (?,?)', (f'{random.SystemRandom().getrandbits(64):016x}', now)).lastrowid, CENTER
    q, r = _place(con, realm, near)
    con.execute('INSERT INTO r_player(uid, realm, patron, cap_q, cap_r, orders, orders_day, reserve_until, joined) VALUES (?,?,?,?,?,?,?,?,?)',
                (uid, realm, patron, q, r, ORDERS_DAY, day, now + RESERVE, now))


def save_deck(con, uid, god, cards, now=None):
    """Запам'ятати останню колоду гравця: нею боронитиме землю бот, якщо власник не прийде."""
    con.execute('INSERT INTO r_deck(uid, god, cards, ts) VALUES (?,?,?,?) ON CONFLICT(uid) DO UPDATE SET god=excluded.god, cards=excluded.cards, ts=excluded.ts',
                (uid, god, json.dumps(list(cards), ensure_ascii=False), time.time() if now is None else now))


# ---------------------------------------------------------------- стан
def _load(con, uid, day, now):
    """Рядок гравця з уже нарахованими наказами; None, якщо землі ще немає."""
    row = con.execute('SELECT id, realm, patron, cap_q, cap_r, orders, orders_day, reserve_until, tribute, tribute_day FROM r_player WHERE uid=?', (uid,)).fetchone()
    if not row:
        return None
    m = dict(zip(('id', 'realm', 'patron', 'cap_q', 'cap_r', 'orders', 'orders_day', 'reserve_until', 'tribute', 'tribute_day'), row))
    gone = _days(m['orders_day'], day)
    if gone > 0:
        lands = 7 + con.execute('SELECT COUNT(*) FROM r_hex WHERE realm=? AND owner=?', (m['realm'], uid)).fetchone()[0]
        daily = ORDERS_DAY + (lands < REBIRTH and now >= m['reserve_until'])
        m['orders'], m['orders_day'] = max(m['orders'], min(ORDERS_MAX, m['orders'] + daily * gone)), day
        con.execute('UPDATE r_player SET orders=?, orders_day=? WHERE uid=?', (m['orders'], day, uid))
    return m


def _need(con, uid, day, now):
    m = _load(con, uid, day, now)
    if not m:
        raise ValueError('Спершу обери покровителя й отримай землю')
    return m


def _sweep(con, now):
    """Прострочені облоги згасають. Розпочатий бій ще добу чекаємо."""
    con.execute("UPDATE r_siege SET state='expired', ended=? WHERE state='on' AND ends<=? AND (ends<=? OR NOT EXISTS "
                '(SELECT 1 FROM r_battle b WHERE b.siege=r_siege.id AND b.won IS NULL))', (now, now, now - DAY))


def _sieges(con, where, *a):
    return [dict(zip(COLS, x)) for x in con.execute(SEL + where + ' ORDER BY id', a)]


def _phase(s, now):
    """wild — дика земля; wait — чекаємо власника, бій лише живий; bot — час вийшов, можна битися й проти бота."""
    return 'wild' if not s['defender'] else 'wait' if now < s['answer_by'] else 'bot'


def _level(h, cap):
    """Рівень бота на дикій землі: що далі від столиці нападника, то сильніший."""
    d = dist(h, cap)
    return 0 if d <= 3 else 1 if d <= 5 else 2


def siege(con, sid, now=None):
    """Облога, яка триває, разом із етапом, або відмова."""
    now = time.time() if now is None else now
    _sweep(con, now)
    s = _sieges(con, 'id=?', sid)
    if not s:
        raise ValueError('Облоги немає')
    return {**s[0], 'phase': _phase(s[0], now)}


def state(con, uid, gods, day, now=None):
    """Карта навколо земель гравця. Інших гравців позначено номерами, uid назовні не йде (імена додає сервер через who)."""
    now = time.time() if now is None else now
    _sweep(con, now)
    m = _load(con, uid, day, now)
    if not m:
        return None
    seed, (pl, own, home) = _seed(con, m['realm']), _land(con, m['realm'])
    mine = {h for h, u in own.items() if u == uid}
    sg = _sieges(con, 'realm=?', m['realm'])
    busy = {(s['q'], s['r']) for s in sg}
    area = [(q, r) for q in range(-VIEW, VIEW + 1) for r in range(-VIEW, VIEW + 1) if abs(q + r) <= VIEW]
    see = {(h[0] + a[0], h[1] + a[1]) for h in mine for a in area}
    for u in {own[h] for h in see if h in home and own[h] != uid}:         # столицю сусіда на краю показуємо цілою, з місцевістю довкола
        see |= {(pl[u]['cap'][0] + a[0], pl[u]['cap'][1] + a[1]) for a in area if dist(a, (0, 0)) <= 2}
    near = {x for h in mine for x in around(h)}
    cap, lost = (m['cap_q'], m['cap_r']), _lost(con, uid, now)
    back = set(con.execute('SELECT q, r FROM r_hex WHERE realm=? AND prev=? AND owner<>? AND ts>?', (m['realm'], uid, uid, now - DAY)))      # щойно втрачене: відплата
    hexes = []
    for h in sorted(see):
        u = own.get(h)
        k = ('capital' if pl[u]['cap'] == h else 'home') if h in home else _kind(seed, h)
        hexes.append({'q': h[0], 'r': h[1], 'kind': k, 'god': pl[u]['patron'] if u else _god(seed, h, gods), 'owner': pl[u]['id'] if u else None,
                      'level': None if u else _level(h, cap), 'siege': h in busy,
                      'need': 2 if u and u != uid and h not in back else 1, 'lock': 'lost' if h in lost else 'reserve' if u != uid and _reserved(pl, uid, h, now) else None,
                      'can': h in near and h not in busy and h not in lost and _closed(pl, own, home, uid, h, now) is None})
    seen = {own[h] for h in see if h in own} | {u for s in sg if uid in (s['attacker'], s['defender']) for u in (s['attacker'], s['defender']) if u}
    cnt = {u: sum(x == u for x in own.values()) for u in seen | {uid}}
    out = []
    for s in sg:
        if uid not in (s['attacker'], s['defender']):
            continue
        foe = s['defender'] if s['attacker'] == uid else s['attacker']
        out.append({'id': s['id'], 'q': s['q'], 'r': s['r'], 'mine': s['attacker'] == uid, 'foe': pl[foe]['id'] if foe else None, 'phase': _phase(s, now),
                    'wins': s['wins'], 'losses': s['losses'], 'need': s['need'], 'answer_by': s['answer_by'], 'ends': s['ends']})
    far = [{'god': p['patron'], 'q': p['cap'][0], 'r': p['cap'][1], 'n': dist(p['cap'], cap)} for u, p in sorted(pl.items()) if is_god(u) and p['cap'] not in see]      # боги за краєм карти
    return {'far': far, 'me': m['id'], 'patron': m['patron'], 'orders': m['orders'], 'orders_max': ORDERS_MAX, 'lands': len(mine), 'reserve_until': m['reserve_until'],
            'tribute': m['tribute'], 'tribute_chest': TRIBUTE_CHEST, 'tribute_ready': m['tribute_day'] != day and _tribute(seed, mine, home) > 0,
            'players': {pl[u]['id']: {'patron': pl[u]['patron'], 'lands': n, 'bot': is_god(u)} for u, n in cnt.items()}, 'sieges': out, 'hexes': hexes}


def who(con, ids):
    """{номер гравця: uid} — лише для сервера."""
    ids = list(ids)
    return dict(con.execute(f"SELECT id, uid FROM r_player WHERE id IN ({','.join('?' * len(ids))})", ids).fetchall())


# ---------------------------------------------------------------- облога
def _reserved(pl, uid, h, now):
    return any(v != uid and p['reserve'] > now and dist(h, p['cap']) == 2 for v, p in pl.items())


def _closed(pl, own, home, uid, h, now):
    """Чому цю ділянку взагалі не беруть (текст) або None."""
    u = own.get(h)
    if u == uid:
        return 'Ця ділянка вже твоя'
    if not any(own.get(x) == uid for x in around(h)):
        return 'Облягати можна лише ділянку поруч зі своєю землею'
    if h == CENTER:
        return 'Кратер ще зачинено'
    if h in home:
        return 'Рідну землю гравця захопити не можна'
    if _reserved(pl, uid, h, now):
        return 'Це запас новачка: перші 7 днів його бере лише він'
    return None


def _lost(con, uid, now):
    return set(con.execute("SELECT q, r FROM r_siege WHERE attacker=? AND state='lost' AND ended>?", (uid, now - DAY)))


def besiege(con, uid, q, r, gods, day, now=None, guest=False):
    """Витратити наказ і почати облогу або викликати власника на бій. Повертає номер облоги."""
    now = time.time() if now is None else now
    _sweep(con, now)
    m, h = _need(con, uid, day, now), (q, r)
    pl, own, home = _land(con, m['realm'])
    why = _closed(pl, own, home, uid, h, now)
    if why:
        raise ValueError(why)
    foe, revenge = own.get(h), False
    if _sieges(con, 'realm=? AND q=? AND r=?', m['realm'], q, r):
        raise ValueError('Цю ділянку вже облягають')
    if h in _lost(con, uid, now):
        raise ValueError('Гарнізон відбився. Спробуй цю ділянку завтра')
    # виклик може чекати добу, тому він не заважає облягати дику землю: одна облога кожного виду
    if _sieges(con, f"attacker=? AND defender IS {'NOT ' if foe else ''}NULL", uid):
        raise ValueError('Спершу закінчи поточну облогу')
    if foe:
        if guest and not is_god(foe):
            raise ValueError("Щоб нападати на гравців, прив'яжи Telegram")
        prev, ts = con.execute('SELECT prev, ts FROM r_hex WHERE realm=? AND q=? AND r=?', (m['realm'], q, r)).fetchone()
        revenge = prev == uid and now - ts < DAY
        n = lambda u: sum(x == u for x in own.values())
        if not revenge and not is_god(foe) and n(uid) > 2 * n(foe):
            raise ValueError('Цей гравець має вдвічі менше землі, ніж ти. Обери рівного')
        lost = con.execute("SELECT COUNT(*) FROM r_siege WHERE defender=? AND (state='on' OR state='won' AND ended>?)", (foe, now - DAY)).fetchone()[0]
        if lost >= DEFENDER_MAX and not is_god(foe):
            raise ValueError('Сьогодні на цього гравця вже досить нападали')
        if con.execute('SELECT COUNT(*) FROM r_siege WHERE attacker=? AND defender=? AND started>?', (uid, foe, now - DAY)).fetchone()[0] >= PAIR_MAX and not is_god(foe):
            raise ValueError('Ти вже тричі за добу нападав на цього гравця')
    if m['orders'] < 1:
        raise ValueError('Накази скінчилися. Нові будуть завтра')
    deck = None
    if foe:                                # колода на час виклику: зміна посеред облоги нічого не дає
        d = con.execute('SELECT god, cards FROM r_deck WHERE uid=?', (foe,)).fetchone()
        deck = json.dumps({'god': d[0], 'cards': json.loads(d[1])} if d else {'god': pl[foe]['patron'], 'cards': None}, ensure_ascii=False)
    else:
        deck = json.dumps({'god': _god(_seed(con, m['realm']), h, gods), 'cards': None}, ensure_ascii=False)
    con.execute('UPDATE r_player SET orders = orders - 1 WHERE uid=?', (uid,))
    return con.execute('INSERT INTO r_siege(realm, q, r, attacker, defender, need, garrison, day, started, answer_by, ends) VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (m['realm'], q, r, uid, foe, 2 if foe and not revenge else 1, deck, day, now, now + (ANSWER if foe and not is_god(foe) else 0),       # бог завжди готовий до бою
                        now + SIEGE_TTL['land' if foe else 'wild'])).lastrowid


def open_battles(con, uid):
    """[(облога, gid)] — розпочаті й незакінчені бої гравця, і свої, і захист."""
    return con.execute("SELECT s.id, b.gid FROM r_battle b JOIN r_siege s ON s.id=b.siege WHERE b.won IS NULL AND s.state='on' AND ? IN (s.attacker, s.defender) ORDER BY s.id",
                       (uid,)).fetchall()


def _idle(con, sid):
    if con.execute('SELECT 1 FROM r_battle WHERE siege=? AND won IS NULL', (sid,)).fetchone():
        raise ValueError('Спершу закінчи розпочатий бій')


def leave(con, uid, sid):
    """Нападник знімає облогу. Наказ не повертається."""
    if not con.execute("SELECT 1 FROM r_siege WHERE id=? AND attacker=? AND state='on'", (sid, uid)).fetchone():
        raise ValueError('Облоги немає')
    _idle(con, sid)
    con.execute("UPDATE r_siege SET state='left', ended=started WHERE id=?", (sid,))


def battle(con, sid, gid, live, now=None):
    """Прив'язати партію до облоги. live — б'ються двоє людей. Повертає гарнізон: бога, колоду (або None) і рівень бота."""
    now = time.time() if now is None else now
    s = siege(con, sid, now)
    _idle(con, sid)
    if live and s['phase'] == 'wild':
        raise ValueError("Дику землю боронить комп'ютер")
    if not live and s['phase'] == 'wait' and not is_god(s['attacker']):
        raise ValueError('Ще чекаємо: власник має 24 години, щоб прийти на бій')
    con.execute('INSERT INTO r_battle(gid, siege, live, ts) VALUES (?,?,?,?)', (gid, sid, int(bool(live)), now))
    cap = con.execute('SELECT cap_q, cap_r FROM r_player WHERE uid=?', (s['attacker'],)).fetchone()
    if is_god(s['attacker']) or is_god(s['defender']):          # сильний бот — лише проти того, хто вже має чималу землю
        man = s['defender'] if is_god(s['attacker']) else s['attacker']
        big = 7 + con.execute('SELECT COUNT(*) FROM r_hex WHERE realm=? AND owner=?', (s['realm'], man)).fetchone()[0] >= TRIBUTE_FROM
        return {**json.loads(s['garrison']), 'level': 1 + big, 'kind': 'land'}
    return {**json.loads(s['garrison']), 'level': 2 if s['defender'] else _level((s['q'], s['r']), cap), 'kind': 'land' if s['defender'] else 'wild'}


def void(con, gid):
    """Бій обірвав перезапуск сервера: його наче не було, облога лишається."""
    con.execute('DELETE FROM r_battle WHERE gid=? AND won IS NULL', (gid,))


def result(con, gid, won, now=None):
    """Підсумок партії: won — переміг нападник (True/False), None — нічия. Повтор того самого gid нічого не змінює (None).
    Повертає {'siege': on|won|lost, 'id', 'q', 'r', 'attacker', 'defender', 'wins', 'losses', 'need'}."""
    now = time.time() if now is None else now
    b = con.execute("SELECT b.siege, b.live FROM r_battle b JOIN r_siege s ON s.id=b.siege WHERE b.gid=? AND b.won IS NULL AND s.state='on'", (gid,)).fetchone()
    if not b:
        return None
    s = _sieges(con, 'id=?', b[0])[0]
    out = {'siege': 'on', **{k: s[k] for k in ('id', 'q', 'r', 'attacker', 'defender', 'wins', 'losses', 'need')}}
    if won is None:
        con.execute('DELETE FROM r_battle WHERE gid=?', (gid,))
        return out
    won = bool(won)
    con.execute('UPDATE r_battle SET won=?, ts=? WHERE gid=?', (int(won), now, gid))
    wins, losses = out['wins'], out['losses'] = s['wins'] + won, s['losses'] + (not won)
    if wins >= s['need']:
        out['siege'] = 'won'
        con.execute('INSERT OR REPLACE INTO r_hex(realm, q, r, owner, ts, prev) VALUES (?,?,?,?,?,?)', (s['realm'], s['q'], s['r'], s['attacker'], now, s['defender']))
    elif losses >= LOSSES_MAX:
        out['siege'] = 'lost'
    con.execute('UPDATE r_siege SET wins=?, losses=?, state=?, ended=? WHERE id=?', (wins, losses, out['siege'], None if out['siege'] == 'on' else now, s['id']))
    if (b[1] or is_god(s['attacker'])) and not won:      # живий захист вигідний: +1 наказ власникові
        con.execute('UPDATE r_player SET orders=MAX(orders, MIN(?, orders+1)) WHERE uid=?', (ORDERS_MAX, s['defender']))
    return out


# ---------------------------------------------------------------- боги
def gods_join(con, gods, now=None):
    """Поселити в кожному краю, де є люди, усіх богів. Запасу новачка в них немає."""
    now = time.time() if now is None else now
    for (realm,) in con.execute("SELECT DISTINCT realm FROM r_player WHERE uid NOT LIKE 'god:%'").fetchall():
        for i, g in enumerate(gods):
            uid = f'god:{realm}:{g}'
            if con.execute('SELECT 1 FROM r_player WHERE uid=?', (uid,)).fetchone():
                continue
            spots = ring(GOD_RING)             # колом довкола центру: середина лишається людям і їхнім друзям
            q, r = _place(con, realm, spots[i * len(spots) // len(gods)])
            con.execute('INSERT INTO r_player(uid, realm, patron, cap_q, cap_r, orders, orders_day, reserve_until, joined) VALUES (?,?,?,?,?,0,?,0,?)', (uid, realm, g, q, r, '2000-01-01', now))
            for _ in range(GOD_START):
                _god_grab(con, uid, realm, now)


def _god_grab(con, uid, realm, now):
    """Бог бере дику ділянку, найближчу до своєї столиці. Бою немає: там комп'ютер грав би сам із собою."""
    pl, own, home = _land(con, realm)
    busy = {(s['q'], s['r']) for s in _sieges(con, 'realm=?', realm)}
    fit = sorted({x for h, u in own.items() if u == uid for x in around(h) if x not in own and x not in busy and _closed(pl, own, home, uid, x, now) is None})
    if not fit or sum(u == uid for u in own.values()) >= GOD_LANDS:
        return None
    h = min(fit, key=lambda x: (dist(x, pl[uid]['cap']), random.random()))
    con.execute('INSERT INTO r_hex(realm, q, r, owner, ts) VALUES (?,?,?,?,?)', (realm, *h, uid, now))
    return h


def gods_act(con, gods, active, day, now=None):
    """Хід богів (сервер кличе раз на пів години): кожен після перерви або кличе сусіда на бій, або бере дику ділянку.
    active — uid гравців, які недавно були в грі: інших не чіпаємо. Повертає нові облоги [(номер, гравець, бог, q, r)]."""
    now = time.time() if now is None else now
    _sweep(con, now)
    gods_join(con, gods, now)
    out = []
    for uid, realm, patron, joined in con.execute("SELECT uid, realm, patron, joined FROM r_player WHERE uid LIKE 'god:%' ORDER BY id").fetchall():
        last = con.execute('SELECT MAX(x) FROM (SELECT MAX(ts) x FROM r_hex WHERE realm=? AND owner=? UNION ALL SELECT MAX(started) FROM r_siege WHERE attacker=?)', (realm, uid, uid)).fetchone()[0]
        if now - max(last or 0, joined) < GOD_REST:
            continue
        pl, own, home = _land(con, realm)
        busy, lost = {(s['q'], s['r']) for s in _sieges(con, 'realm=?', realm)}, _lost(con, uid, now)
        prey = []
        if not _sieges(con, 'attacker=?', uid):
            for u in {own[x] for h, v in own.items() if v == uid for x in around(h) if x in own} & set(active):
                if is_god(u) or sum(v == u for v in own.values()) < GOD_PREY:
                    continue
                if con.execute("SELECT 1 FROM r_siege WHERE defender=? AND (state='on' OR started>? AND attacker LIKE 'god:%')", (u, now - DAY)).fetchone():
                    continue               # від богів — не більше одного виклику на добу й не поверх чужої облоги
                prey += [h for h, v in own.items() if v == u and h not in busy and h not in lost and _closed(pl, own, home, uid, h, now) is None]
        if prey and random.random() < .5:
            h = random.choice(sorted(prey))
            sid = con.execute('INSERT INTO r_siege(realm, q, r, attacker, defender, need, garrison, day, started, answer_by, ends) VALUES (?,?,?,?,?,2,?,?,?,?,?)',
                              (realm, *h, uid, own[h], json.dumps({'god': patron, 'cards': None}, ensure_ascii=False), day, now, now + ANSWER, now + ANSWER)).lastrowid       # не прийшов — облога згасає, земля лишається
            out.append((sid, own[h], patron, *h))
        else:
            _god_grab(con, uid, realm, now)
    return out


# ---------------------------------------------------------------- данина
def _tribute(seed, mine, home):
    """Скарбниця рахується лише на захопленій землі: під рідною її на карті не видно."""
    return 0 if len(mine) < TRIBUTE_FROM else 2 if any(_kind(seed, h) == 'treasury' for h in mine if h not in home) else 1


def tribute(con, uid, gods, day, now=None):
    """Забрати данину (раз на день). Повертає {'got', 'chests'}; скрині видає сервер."""
    m = _need(con, uid, day, time.time() if now is None else now)
    if m['tribute_day'] == day:
        raise ValueError('Сьогоднішню данину вже зібрано')
    _, own, home = _land(con, m['realm'])
    got = _tribute(_seed(con, m['realm']), {h for h, u in own.items() if u == uid}, home)
    if not got:
        raise ValueError(f'Данина йде від {TRIBUTE_FROM} ділянок')
    chests, rest = divmod(m['tribute'] + got, TRIBUTE_CHEST)
    con.execute('UPDATE r_player SET tribute=?, tribute_day=? WHERE uid=?', (rest, day, uid))
    return {'got': got, 'chests': chests}
