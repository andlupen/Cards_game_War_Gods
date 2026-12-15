# -*- coding: utf-8 -*-
"""«Похід» — перший крок режиму «Війна за землі» (TERRITORY.md): власна карта гравця з дикими землями під охороною бота.

Тут лише правила й база, без мережі й екрана. Усі функції беруть відкрите з'єднання, тому їх можна викликати
всередині спільної транзакції server.tx(). Помилки правил — ValueError із текстом для гравця.
Карта рахується з зерна (seed), у базі лежать тільки захоплені ділянки.
"""
import random
import secrets
import time

RADIUS = 5                 # 91 ділянка: 7 рідних, 84 дикі (з Кратером)
ORDERS_DAY, ORDERS_MAX = 2, 4
SIEGE_TTL = 24 * 3600
LOSSES_MAX = 2             # друга поразка знімає облогу
SHRINES_FOR_CRATER = 3     # скільки святилищ відкриває Кратер
TRIBUTE_FROM = 12          # від скількох ділянок іде данина
TRIBUTE_CHEST = 3          # стільки данини = одна скриня
CENTER = (0, 0)
DIRS = ((1, 0), (0, 1), (-1, 1), (-1, 0), (0, -1), (1, -1))


def init_db(con):
    con.execute('CREATE TABLE IF NOT EXISTS march(uid TEXT PRIMARY KEY, n INTEGER NOT NULL, seed TEXT NOT NULL, patron TEXT NOT NULL, '
                "orders INTEGER NOT NULL, orders_day TEXT NOT NULL, tribute INTEGER NOT NULL DEFAULT 0, tribute_day TEXT NOT NULL DEFAULT '', "
                'won INTEGER NOT NULL DEFAULT 0, started REAL NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS march_own(uid TEXT, n INTEGER, q INTEGER, r INTEGER, ts REAL, PRIMARY KEY(uid, n, q, r))')
    con.execute('CREATE TABLE IF NOT EXISTS march_siege(id INTEGER PRIMARY KEY AUTOINCREMENT, uid TEXT NOT NULL, n INTEGER NOT NULL, q INTEGER NOT NULL, '
                'r INTEGER NOT NULL, wins INTEGER NOT NULL DEFAULT 0, losses INTEGER NOT NULL DEFAULT 0, day TEXT NOT NULL, started REAL NOT NULL, '
                "state TEXT NOT NULL DEFAULT 'on')")        # on | won | lost | left | expired
    con.execute("CREATE UNIQUE INDEX IF NOT EXISTS march_siege_one ON march_siege(uid) WHERE state='on'")
    con.execute('CREATE TABLE IF NOT EXISTS march_call(code TEXT PRIMARY KEY, siege INTEGER NOT NULL UNIQUE)')
    con.execute('CREATE TABLE IF NOT EXISTS march_aid(gid TEXT PRIMARY KEY, siege INTEGER NOT NULL, owner TEXT NOT NULL, helper TEXT NOT NULL, '
                'day TEXT NOT NULL, won INTEGER, ts REAL)')
    con.execute('CREATE TABLE IF NOT EXISTS march_battle(gid TEXT PRIMARY KEY, siege INTEGER NOT NULL, won INTEGER, ts REAL)')


# ---------------------------------------------------------------- карта
def dist(a, b=CENTER):
    x, y = a[0] - b[0], a[1] - b[1]
    return max(abs(x), abs(y), abs(x + y))


def around(h):
    return [(h[0] + a, h[1] + b) for a, b in DIRS]


def ring(k):
    """Ділянки на відстані k від центру, по колу."""
    h, out = (DIRS[4][0] * k, DIRS[4][1] * k), []
    for d in DIRS:
        for _ in range(k):
            out.append(h)
            h = (h[0] + d[0], h[1] + d[1])
    return out


def build(seed, gods):
    """{(q, r): {'kind', 'god', 'level', 'need'}}. Те саме зерно завжди дає ту саму карту."""
    rng = random.Random(seed)
    gods = list(gods)
    rng.shuffle(gods)
    cells = {CENTER: {'kind': 'crater', 'god': rng.choice(gods), 'level': 2, 'need': 2}}
    for k in range(1, RADIUS + 1):
        hs = ring(k)
        for i, h in enumerate(hs):                       # землі п'яти богів — п'ять секторів навколо центру
            cells[h] = {'kind': 'wild', 'god': gods[i * len(gods) // len(hs)], 'level': 2 if k <= 2 else 1 if k == 3 else 0, 'need': 1}
    cap = rng.choice(ring(RADIUS - 1))                   # столиця — за крок від краю, щоб усі 6 рідних ділянок були на карті
    for h in [cap] + around(cap):
        cells[h].update(kind='capital' if h == cap else 'home', need=0)
    for i in range(len(gods)):                           # святилище в секторі кожного бога, посередині шляху до центру
        free = [h for h in ring(2) + ring(3) if cells[h]['kind'] == 'wild' and cells[h]['god'] == gods[i]]
        cells[rng.choice(free)]['kind'] = 'shrine'
    free = [h for h in cells if cells[h]['kind'] == 'wild' and not any(n in cells and cells[n]['kind'] == 'home' for n in around(h))]
    for h in rng.sample(sorted(free), len(cells) // 12):
        cells[h]['kind'] = 'treasury'
    return cells


# ---------------------------------------------------------------- стан
def _days(a, b):
    import datetime as dt
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def _load(con, uid, day):
    """Рядок походу з уже нарахованими щоденними наказами; None, якщо похід не почато."""
    row = con.execute('SELECT n, seed, patron, orders, orders_day, tribute, tribute_day, won FROM march WHERE uid=?', (uid,)).fetchone()
    if not row:
        return None
    m = dict(zip(('n', 'seed', 'patron', 'orders', 'orders_day', 'tribute', 'tribute_day', 'won'), row))
    gone = _days(m['orders_day'], day)
    if gone > 0:
        m['orders'], m['orders_day'] = max(m['orders'], min(ORDERS_MAX, m['orders'] + ORDERS_DAY * gone)), day
        con.execute('UPDATE march SET orders=?, orders_day=? WHERE uid=?', (m['orders'], day, uid))
    return m


def _need(con, uid, day):
    m = _load(con, uid, day)
    if not m:
        raise ValueError('Спершу почни похід')
    return m


def _own(con, uid, n, cells):
    own = {h for h, c in cells.items() if c['kind'] in ('capital', 'home')}
    return own | {(q, r) for q, r in con.execute('SELECT q, r FROM march_own WHERE uid=? AND n=?', (uid, n))}


def _siege(con, uid, now):
    """Поточна облога; прострочену закриває."""
    row = con.execute("SELECT id, n, q, r, wins, losses, started FROM march_siege WHERE uid=? AND state='on'", (uid,)).fetchone()
    if row and now - row[6] > SIEGE_TTL:
        con.execute("UPDATE march_siege SET state='expired' WHERE id=?", (row[0],))
        return None
    return dict(zip(('id', 'n', 'q', 'r', 'wins', 'losses', 'started'), row)) if row else None


def _shrines(cells, own):
    return sum(cells[h]['kind'] == 'shrine' for h in own)


def _blocked(con, uid, m, cells, own, h, day):
    """Чому ділянку не можна облягати (текст) або None."""
    if h not in cells:
        return 'Такої ділянки немає'
    if h in own:
        return 'Ця ділянка вже твоя'
    if not any(x in own for x in around(h)):
        return 'Облягати можна лише ділянку поруч зі своєю землею'
    if cells[h]['kind'] == 'crater' and _shrines(cells, own) < SHRINES_FOR_CRATER:
        return f'Кратер відкриють {SHRINES_FOR_CRATER} святилища'
    if con.execute("SELECT 1 FROM march_siege WHERE uid=? AND n=? AND q=? AND r=? AND state='lost' AND day=?", (uid, m['n'], *h, day)).fetchone():
        return 'Гарнізон відбився. Спробуй цю ділянку завтра'
    return None


def begin(con, uid, patron, gods, day, now=None):
    """Почати перший похід або наступний після перемоги."""
    if patron not in gods:
        raise ValueError('Невідомий бог')
    m = _load(con, uid, day)
    if m and not m['won']:
        raise ValueError('Похід уже триває')
    n = m['n'] + 1 if m else 1
    seed = f'{random.SystemRandom().getrandbits(64):016x}'
    now = time.time() if now is None else now
    if m:
        con.execute('UPDATE march SET n=?, seed=?, patron=?, won=0, started=? WHERE uid=?', (n, seed, patron, now, uid))
    else:
        con.execute('INSERT INTO march(uid, n, seed, patron, orders, orders_day, started) VALUES (?,?,?,?,?,?,?)',
                    (uid, n, seed, patron, ORDERS_DAY, day, now))


def state(con, uid, gods, day, now=None):
    """Усе, що потрібно екранові карти; None, якщо похід не почато."""
    m = _load(con, uid, day)
    if not m:
        return None
    now = time.time() if now is None else now
    cells = build(m['seed'], gods)
    own, s = _own(con, uid, m['n'], cells), _siege(con, uid, now)
    hexes = [{'q': h[0], 'r': h[1], 'kind': c['kind'], 'god': c['god'], 'level': c['level'], 'need': c['need'], 'own': h in own,
              'can': not m['won'] and _blocked(con, uid, m, cells, own, h, day) is None} for h, c in sorted(cells.items())]
    return {'n': m['n'], 'patron': m['patron'], 'won': bool(m['won']), 'orders': m['orders'], 'orders_max': ORDERS_MAX, 'lands': len(own),
            'shrines': _shrines(cells, own), 'shrines_need': SHRINES_FOR_CRATER, 'tribute': m['tribute'], 'tribute_chest': TRIBUTE_CHEST,
            'tribute_ready': m['tribute_day'] != day and _tribute(cells, own) > 0, 'hexes': hexes,
            'siege': s and {'q': s['q'], 'r': s['r'], 'wins': s['wins'], 'losses': s['losses'], 'need': cells[(s['q'], s['r'])]['need'],
                            'ends': s['started'] + SIEGE_TTL},
            'aid_used': bool(con.execute('SELECT 1 FROM march_aid WHERE owner=? AND day=?', (uid, day)).fetchone())}


# ---------------------------------------------------------------- облога
def besiege(con, uid, q, r, gods, day, now=None):
    """Витратити наказ і почати облогу."""
    now = time.time() if now is None else now
    m = _need(con, uid, day)
    if m['won']:
        raise ValueError('Похід завершено. Почни новий')
    if _siege(con, uid, now):
        raise ValueError('Спершу закінчи поточну облогу')
    cells = build(m['seed'], gods)
    why = _blocked(con, uid, m, cells, _own(con, uid, m['n'], cells), (q, r), day)
    if why:
        raise ValueError(why)
    if m['orders'] < 1:
        raise ValueError('Накази скінчилися. Нові будуть завтра')
    con.execute('UPDATE march SET orders = orders - 1 WHERE uid=?', (uid,))
    con.execute('INSERT INTO march_siege(uid, n, q, r, day, started) VALUES (?,?,?,?,?,?)', (uid, m['n'], q, r, day, now))


def leave(con, uid):
    """Зняти облогу самому. Наказ не повертається."""
    if not con.execute("UPDATE march_siege SET state='left' WHERE uid=? AND state='on'", (uid,)).rowcount:
        raise ValueError('Облоги немає')


def foe(con, uid, gods, day, now=None):
    """Хто стоїть у гарнізоні поточної облоги: бог, рівень бота, вид ділянки."""
    m, s = _need(con, uid, day), _siege(con, uid, time.time() if now is None else now)
    if not s:
        raise ValueError('Облоги немає')
    c = build(m['seed'], gods)[(s['q'], s['r'])]
    return {'god': c['god'], 'level': c['level'], 'kind': c['kind']}


def open_battle(con, uid):
    """gid розпочатого й незакінченого бою поточної облоги або None."""
    row = con.execute("SELECT b.gid FROM march_battle b JOIN march_siege s ON s.id=b.siege WHERE s.uid=? AND s.state='on' AND b.won IS NULL", (uid,)).fetchone()
    return row[0] if row else None


def stats(con):
    """Лічильники для адмінки: скільки гравців почали, чим закінчуються облоги, скільки боїв зіграно."""
    one = lambda q: con.execute(q).fetchone()[0] or 0
    return {'players': one('SELECT COUNT(*) FROM march'), 'battles': one('SELECT COUNT(*) FROM march_battle WHERE won IS NOT NULL'),
            'battles_won': one('SELECT COUNT(*) FROM march_battle WHERE won=1'),
            'sieges': dict(con.execute('SELECT state, COUNT(*) FROM march_siege GROUP BY state').fetchall()),
            'aid': one('SELECT COUNT(*) FROM march_aid WHERE won IS NOT NULL'), 'aid_won': one('SELECT COUNT(*) FROM march_aid WHERE won=1'),
            'finished': one('SELECT SUM(n - 1 + won) FROM march')}


def battle(con, uid, gid, gods, day, now=None, void=False):
    """Прив'язати нову партію до облоги. Повертає бога й рівень бота для гарнізону.
    Розпочатий бій не можна кинути заради нового, інакше поразки обходили б виходом. void=True — лише коли кімната
    зникла через перезапуск сервера: тоді старий бій скасовується. Покинуту живу кімнату сервер закриває як поразку: result(..., False)."""
    now = time.time() if now is None else now
    f, s = foe(con, uid, gods, day, now), _siege(con, uid, now)
    if void:
        con.execute('DELETE FROM march_battle WHERE siege=? AND won IS NULL', (s['id'],))
    elif con.execute('SELECT 1 FROM march_battle WHERE siege=? AND won IS NULL', (s['id'],)).fetchone():
        raise ValueError('Спершу закінчи розпочатий бій')
    con.execute('INSERT INTO march_battle(gid, siege, ts) VALUES (?,?,?)', (gid, s['id'], now))
    return f


def result(con, gid, won, gods, now=None):
    """Записати підсумок партії gid: won True/False, None — нічия. Повтор того самого gid нічого не змінює.
    Повертає None (партія не з походу чи вже врахована) або {'siege': стан, 'q', 'r', 'campaign': чи завершено похід, 'wins', 'losses', 'need'}."""
    now = time.time() if now is None else now
    b = con.execute("SELECT s.id, s.uid, s.n, s.q, s.r, s.wins, s.losses FROM march_battle b JOIN march_siege s ON s.id=b.siege "
                    "WHERE b.gid=? AND b.won IS NULL AND s.state='on'", (gid,)).fetchone()
    if not b:
        return None
    sid, uid, n, q, r, wins, losses = b
    need = build(con.execute('SELECT seed FROM march WHERE uid=?', (uid,)).fetchone()[0], gods)[(q, r)]['need']
    out = {'siege': 'on', 'q': q, 'r': r, 'campaign': False, 'wins': wins, 'losses': losses, 'need': need}
    if won is None:                                        # нічия: бій переграємо
        con.execute('DELETE FROM march_battle WHERE gid=?', (gid,))
        return out
    con.execute('UPDATE march_battle SET won=?, ts=? WHERE gid=?', (int(bool(won)), now, gid))
    return _score(con, (sid, uid, n, q, r, wins + bool(won), losses + (not won)), gods, now)


def _score(con, siege, gods, now):
    """Зберегти новий рахунок облоги й, якщо час, закінчити її."""
    sid, uid, n, q, r, wins, losses = siege
    seed = con.execute('SELECT seed FROM march WHERE uid=?', (uid,)).fetchone()[0]
    cell = build(seed, gods)[(q, r)]
    out = {'siege': 'on', 'q': q, 'r': r, 'campaign': False, 'wins': wins, 'losses': losses, 'need': cell['need']}
    if wins >= cell['need']:
        out['siege'] = 'won'
        con.execute('INSERT OR IGNORE INTO march_own(uid, n, q, r, ts) VALUES (?,?,?,?,?)', (uid, n, q, r, now))
        if cell['kind'] == 'crater':
            out['campaign'] = True
            con.execute('UPDATE march SET won=1 WHERE uid=?', (uid,))
    elif losses >= LOSSES_MAX:
        out['siege'] = 'lost'
    con.execute('UPDATE march_siege SET wins=?, losses=?, state=? WHERE id=?', (wins, losses, out['siege'], sid))
    return out


# ---------------------------------------------------------------- підмога друга
# Друг за посиланням б'ється з гарнізоном своєю колодою. Виграв — перемога йде в облогу власника; програв — облога не страждає.
# Один друг допомагає раз на день, і одному гравцеві допомагають раз на день.
def call(con, uid, now=None):
    """Код заклику для поточної облоги (один на облогу)."""
    s = _siege(con, uid, time.time() if now is None else now)
    if not s:
        raise ValueError('Облоги немає')
    con.execute('INSERT OR IGNORE INTO march_call(code, siege) VALUES (?,?)', (secrets.token_urlsafe(9), s['id']))
    return con.execute('SELECT code FROM march_call WHERE siege=?', (s['id'],)).fetchone()[0]


def aid_info(con, code, helper, gods, day, now=None):
    """Чи може helper прийти на заклик: повертає власника, ділянку й гарнізон або пояснює, чому ні."""
    now = time.time() if now is None else now
    row = con.execute("SELECT s.id, s.uid, s.q, s.r FROM march_call c JOIN march_siege s ON s.id=c.siege WHERE c.code=? AND s.state='on' AND s.started>=?",
                      (str(code or ''), now - SIEGE_TTL)).fetchone()
    if not row:
        raise ValueError('Цей заклик уже не діє')
    sid, owner, q, r = row
    if owner == helper:
        raise ValueError('Підмогу має надати друг')
    if con.execute('SELECT 1 FROM march_aid WHERE helper=? AND won IS NULL', (helper,)).fetchone():
        raise ValueError('Спершу закінчи розпочатий бій')
    if con.execute('SELECT 1 FROM march_aid WHERE helper=? AND day=?', (helper, day)).fetchone():
        raise ValueError('Сьогодні ти вже допомагав другові')
    if con.execute('SELECT 1 FROM march_aid WHERE owner=? AND day=?', (owner, day)).fetchone():
        raise ValueError('Сьогодні цьому гравцеві вже допомогли')
    c = build(con.execute('SELECT seed FROM march WHERE uid=?', (owner,)).fetchone()[0], gods)[(q, r)]
    return {'siege': sid, 'owner': owner, 'q': q, 'r': r, 'god': c['god'], 'level': c['level'], 'kind': c['kind']}


def aid_start(con, gid, code, helper, gods, day, now=None):
    now = time.time() if now is None else now
    f = aid_info(con, code, helper, gods, day, now)
    con.execute('INSERT INTO march_aid(gid, siege, owner, helper, day, ts) VALUES (?,?,?,?,?,?)', (gid, f['siege'], f['owner'], helper, day, now))
    return f


def aid_open(con, helper):
    row = con.execute('SELECT gid FROM march_aid WHERE helper=? AND won IS NULL', (helper,)).fetchone()
    return row[0] if row else None


def aid_void(con, gid):
    """Бій підмоги обірвав перезапуск сервера: його наче не було."""
    con.execute('DELETE FROM march_aid WHERE gid=? AND won IS NULL', (gid,))


def aid_result(con, gid, won, gods, now=None):
    """Підсумок підмоги. Повертає None (не підмога чи вже враховано) або {'siege', 'q', 'r', 'campaign', 'owner', 'aid': True}.
    siege: won — друг узяв ділянку; on — облога триває; over — її закінчили без нього."""
    now = time.time() if now is None else now
    b = con.execute('SELECT s.id, s.uid, s.n, s.q, s.r, s.wins, s.losses, s.state FROM march_aid a JOIN march_siege s ON s.id=a.siege '
                    'WHERE a.gid=? AND a.won IS NULL', (gid,)).fetchone()
    if not b:
        return None
    sid, uid, n, q, r, wins, losses, state_ = b
    out = {'siege': 'on' if state_ == 'on' else 'over', 'q': q, 'r': r, 'campaign': False}
    if won is None:
        aid_void(con, gid)
    else:
        con.execute('UPDATE march_aid SET won=?, ts=? WHERE gid=?', (int(bool(won)), now, gid))
        if won and state_ == 'on':
            out = _score(con, (sid, uid, n, q, r, wins + 1, losses), gods, now)
    return {**out, 'owner': uid, 'aid': True}


# ---------------------------------------------------------------- данина
def _tribute(cells, own):
    if len(own) < TRIBUTE_FROM:
        return 0
    return 2 if any(cells[h]['kind'] == 'treasury' for h in own) else 1


def tribute(con, uid, gods, day):
    """Забрати данину (раз на день). Повертає {'got', 'chests'}; скрині видає сервер."""
    m = _need(con, uid, day)
    if m['tribute_day'] == day:
        raise ValueError('Сьогоднішню данину вже зібрано')
    cells = build(m['seed'], gods)
    got = _tribute(cells, _own(con, uid, m['n'], cells))
    if not got:
        raise ValueError(f'Данина йде від {TRIBUTE_FROM} ділянок')
    chests, rest = divmod(m['tribute'] + got, TRIBUTE_CHEST)
    con.execute('UPDATE march SET tribute=?, tribute_day=? WHERE uid=?', (rest, day, uid))
    return {'got': got, 'chests': chests}
