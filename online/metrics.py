# -*- coding: utf-8 -*-
"""Метрики для адмінки: нові гравці за день, повернення через 1/7/30 днів, звідки прийшли. Лише база, без мережі.

Правила:
- день — за Києвом; перший день гравця — раніший із двох: перший записаний вхід або перша партія;
- повернувся через N днів = був у грі саме того дня, а не «того дня або пізніше»;
- у знаменнику лише гравці, для яких цей день уже повністю минув;
- дні входів пишуться з дня metrics_meta.start (сам він неповний). Для раніших днів є лише партії: такі числа
  рахуються окремо (games) і не змішуються із входами;
- гості (gw…) і Telegram (tg…) окремо; тестові dev_… і бот не враховуються.
Джерело (players.src): c:МІТКА кампанія · room кімната · friend друг · w:домен сайт · '' без мітки · NULL прийшов до початку запису."""
import datetime as dt
import re
import time

import quests

AFTER = (1, 7, 30)
DAYS = 120               # скільки останніх днів показувати в таблиці
TOP = 15                 # скільки джерел показувати окремо: мітку може вигадати будь-хто
TAG = re.compile(r's-([a-z0-9_-]{1,24})')
SITE = re.compile(r'(?:[a-z0-9-]{1,63}\.)+[a-z][a-z0-9-]{1,62}')


def day_of(ts=None):
    return quests.kyiv(time.time() if ts is None else ts).strftime('%Y-%m-%d')


def plus(day, n):
    return (dt.date.fromisoformat(day) + dt.timedelta(days=n)).isoformat()


def init_db(con):
    if 'src' not in {r[1] for r in con.execute('PRAGMA table_info(players)')}:
        con.execute('ALTER TABLE players ADD COLUMN src TEXT')
    con.execute('CREATE TABLE IF NOT EXISTS activity(uid TEXT, day TEXT, PRIMARY KEY(uid, day)) WITHOUT ROWID')
    con.execute('CREATE TABLE IF NOT EXISTS metrics_meta(k TEXT PRIMARY KEY, v TEXT)')
    con.execute("INSERT OR IGNORE INTO metrics_meta VALUES ('start', ?)", (day_of(),))


def source(frm='', via='', friend=False, host=''):
    """Звідки прийшов новий гравець. frm і via надсилає клієнт, тому приймаємо лише відомий формат."""
    frm = frm.lower() if isinstance(frm, str) else ''
    m = TAG.fullmatch(frm)
    if m:
        return 'c:' + m.group(1)
    if via == 'room':
        return 'room'
    if friend or via == 'friend':
        return 'friend'
    site = frm.removeprefix('www.')
    own = host.lower().split(':')[0].split('.')[-2:]
    if len(site) <= 60 and SITE.fullmatch(site) and site.split('.')[-2:] != own:
        return 'w:' + site
    return ''


def note_day(con, uid, day):
    con.execute('INSERT OR IGNORE INTO activity VALUES (?,?)', (uid, day))


def report(con, now=None):
    """Зведені числа без імен та ідентифікаторів."""
    today = day_of(now)
    start = con.execute("SELECT v FROM metrics_meta WHERE k='start'").fetchone()[0]
    real = lambda u: isinstance(u, str) and u[:2] in ('gw', 'tg')
    first, src, played = {}, {}, set()               # played: (uid, день) із партій
    for u, ts, s in con.execute('SELECT uid, first_seen, src FROM players'):
        if real(u) and ts:
            first[u], src[u] = day_of(ts), 'old' if s is None else s
    for ts, *pair in con.execute('SELECT ts, p0, p1 FROM games'):
        d = day_of(ts)
        for u in filter(real, pair):
            played.add((u, d))
            first[u] = min(first.get(u, d), d)
    seen = set(con.execute('SELECT uid, day FROM activity').fetchall())
    active = {u for u, _ in played}

    by_day = {}
    for u, d in first.items():
        by_day.setdefault(d, []).append(u)
    total, days = {k: {'n': 0, 'of': 0, 'gn': 0, 'gof': 0} for k in AFTER}, []
    d = today
    while first and d >= min(by_day):
        us, ret = by_day.get(d, []), {}
        for k in AFTER if us else ():
            target = plus(d, k)
            if target >= today:
                ret[k] = None
                continue
            games = target <= start
            n = sum((u, target) in (played if games else seen) for u in us)
            ret[k] = {'n': n, 'of': len(us), 'games': games}
            total[k]['gn' if games else 'n'] += n
            total[k]['gof' if games else 'of'] += len(us)
        days.append({'day': d, 'gw': sum(u[:2] == 'gw' for u in us), 'tg': sum(u[:2] == 'tg' for u in us), 'ret': ret})
        d = plus(d, -1)

    S = {}
    for u, d in first.items():
        r = S.setdefault(src.get(u, 'old'), {'gw': 0, 'tg': 0, 'played': 0, 'n': 0, 'of': 0})
        r[u[:2]] += 1
        r['played'] += u in active
        if start < plus(d, 1) < today:
            r['of'] += 1
            r['n'] += (u, plus(d, 1)) in seen
    named = sorted((k for k in S if k not in ('', 'old')), key=lambda k: (-S[k]['gw'] - S[k]['tg'], k))
    out = [{'src': k, **S[k]} for k in named[:TOP]]
    if named[TOP:]:
        out.append({'src': 'other', **{f: sum(S[k][f] for k in named[TOP:]) for f in ('gw', 'tg', 'played', 'n', 'of')}})
    out += [{'src': k, **S[k]} for k in ('', 'old') if k in S]
    return {'start': start, 'days': days[:DAYS], 'sum': total, 'sources': out,
            'total': {'gw': sum(u[:2] == 'gw' for u in first), 'tg': sum(u[:2] == 'tg' for u in first)}}
