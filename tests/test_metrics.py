# -*- coding: utf-8 -*-
"""Метрики адмінки: нові гравці за день, повернення через 1/7/30 днів, звідки прийшли; мітки посилань у боті.
Запуск: PYTHONUTF8=1 python tests/test_metrics.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, asyncio, json, sqlite3, datetime as dt
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
DB = os.path.join(tempfile.mkdtemp(), 't.sqlite')
os.environ.update(VB_DB=DB, ALLOW_DEV='1', VB_GUESTS='1', VB_GUEST_KEY='k', BOT_TOKEN='')

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


def ts(day, h=12, m=0):
    """Момент за UTC."""
    return dt.datetime.fromisoformat(day).replace(hour=h, minute=m, tzinfo=dt.timezone.utc).timestamp()


def sql(q, *a, db=DB):
    con = sqlite3.connect(db)
    try:
        with con:
            return con.execute(q, a).fetchall()
    finally:
        con.close()


# ---- база старої версії з даними: міграція не має нічого зіпсувати
sql('CREATE TABLE players(uid TEXT PRIMARY KEY, name TEXT, first_seen REAL, last_seen REAL, visits INTEGER NOT NULL DEFAULT 0)')
sql('CREATE TABLE games(ts REAL, room TEXT, p0 TEXT, p1 TEXT, g0 TEXT, g1 TEXT, winner INTEGER, turns INTEGER, gid TEXT)')
sql('INSERT INTO players VALUES (?,?,?,?,?)', 'tg1', 'Старий', ts('2026-12-04'), ts('2026-12-05'), 7)
sql('INSERT INTO games VALUES (?,?,?,?,?,?,?,?,?)', ts('2026-12-03'), 'X', 'tg1', 'bot', 'Ферон', 'Аурелія', 0, 9, 'a')

import server as S
import metrics as M
from fastapi.testclient import TestClient


def t_migrate():
    with S.db():
        pass
    S._SCHEMA_OK = False
    with S.db():                                                  # другий запуск сервера
        pass
    check('міграція: старі дані цілі', sql('SELECT name, visits, src FROM players') == [('Старий', 7, None)], sql('SELECT * FROM players'))
    check('початок запису днів — один, другий запуск його не рухає', sql('SELECT v FROM metrics_meta') == [(M.day_of(),)])
    sql("UPDATE metrics_meta SET v='2026-12-01'")
    S._SCHEMA_OK = False
    with S.db():
        pass
    check('початок запису не перезаписується', sql('SELECT v FROM metrics_meta') == [('2026-12-01',)])


def t_day():
    check('день рахується за Києвом (зима +2)', M.day_of(ts('2026-12-14', 21, 59)) == '2026-12-14' and M.day_of(ts('2026-12-14', 22)) == '2026-12-15')
    check('день рахується за Києвом (літо +3)', M.day_of(ts('2026-07-14', 20, 59)) == '2026-07-14' and M.day_of(ts('2026-07-14', 21)) == '2026-07-15')
    check('день метрик = день завдань', M.day_of() == S.quests.today())


def t_source():
    f = lambda **k: M.source(host='play.bannersofgods.com', **k)
    check('мітка кампанії', f(frm='s-TikTok') == 'c:tiktok', f(frm='s-TikTok'))
    check('кампанія важливіша за кімнату й друга', f(frm='s-x', via='room', friend=True) == 'c:x')
    check('кімната', f(via='room', friend=True) == 'room' and f(via='room', frm='google.com') == 'room')
    check('друг', f(friend=True, frm='google.com') == 'friend' and f(via='friend') == 'friend')
    check('сайт: лише домен, без www', f(frm='www.Reddit.com') == 'w:reddit.com', f(frm='www.Reddit.com'))
    for bad in ('s-', 's-' + 'a' * 25, 's-<b>', "s-a'b", 's-тік', 'https://a.com/x?y=1', 'a.com/x', 'localhost', '127.0.0.1', 'a' * 70 + '.com', 'play.bannersofgods.com', 'bannersofgods.com', 's-a\n', 'a.com\n', None, 5):
        check(f'хибна мітка {str(bad)[:30]!r} → невідомо', f(frm=bad) == '', f(frm=bad))
    check('невідомий via не діє', f(via='хтозна') == '')


def ws(c, **q):
    """Один вхід у гру; повертає hello."""
    from urllib.parse import urlencode
    with c.websocket_connect('/ws?' + urlencode(q)) as w:
        return w.receive_json()


def src(uid):
    return sql('SELECT src FROM players WHERE uid=?', uid)[0][0]


def t_ws():
    c = TestClient(S.app)
    g = [S.guest_token() for _ in range(6)]
    u = [S.verify_guest(t, 'x')[0] for t in g]
    ws(c, guest=g[0], name='A', **{'from': 's-tiktok'})
    check('гість: мітка записана при першому вході', src(u[0]) == 'c:tiktok', src(u[0]))
    ws(c, guest=g[0], name='A', **{'from': 's-x'})
    check('другий вхід мітку не змінює', src(u[0]) == 'c:tiktok', src(u[0]))
    ws(c, guest=g[1], name='B')
    check('без мітки — порожньо (а не NULL старих гравців)', src(u[1]) == '', src(u[1]))
    ws(c, guest=g[2], name='C', room='ZZZZZ', via='room')
    check('кімната за посиланням, навіть якщо її вже немає', src(u[2]) == 'room', src(u[2]))
    ws(c, guest=g[3], name='D', ref='r1')
    check('друг: код знайомого гравця', src(u[3]) == 'friend', src(u[3]))
    ws(c, guest=g[4], name='E', ref='rzzzz')
    check('друг: вигаданий код не рахується', src(u[4]) == '', src(u[4]))
    ws(c, guest=g[5], name='F', **{'from': 'reddit.com'})
    check('сайт-джерело', src(u[5]) == 'w:reddit.com')
    sql("UPDATE players SET src=NULL WHERE uid='tg1'")
    S.seen('tg1', 'Старий', 'c:x')
    check('старий гравець мітки не отримує', src('tg1') is None)
    ws(c, dev='Реф', ref='r1')
    check('нагорода за запрошення працює як раніше', sql("SELECT ref_uid FROM referrals WHERE uid='dev_Реф'") == [('tg1',)])
    sql('DELETE FROM activity')
    S._today = ('', set())
    ws(c, guest=g[1], name='B', bg='1')
    check('перепідключення схованої вкладки — не повернення', sql('SELECT * FROM activity') == [])
    with c.websocket_connect(f'/ws?guest={g[1]}&name=B&bg=1') as w:
        w.send_json({'t': 'ping'}); w.send_json({'t': 'history'})
        while w.receive_json()['t'] != 'history':
            pass
        w.send_json({'t': 'ping'})
        while w.receive_json()['t'] != 'pong':
            pass
    check('перша дія за день — це повернення', sql('SELECT * FROM activity') == [(u[1], M.day_of())], sql('SELECT * FROM activity'))
    ws(c, guest=g[1], name='B')
    check('день гравця записується один раз', len(sql('SELECT * FROM activity')) == 1)


def fill(start, players, days, games=()):
    for t in ('players', 'activity', 'games'):
        sql(f'DELETE FROM {t}')
    sql('UPDATE metrics_meta SET v=?', start)
    for uid, first, s in players:
        sql('INSERT INTO players(uid, name, first_seen, last_seen, visits, src) VALUES (?,?,?,?,1,?)', uid, 'Ім’я', ts(first), ts(first), s)
    for uid, day in days:
        sql('INSERT INTO activity VALUES (?,?)', uid, day)
    for i, (day, a, b) in enumerate(games):
        sql('INSERT INTO games(ts, room, p0, p1, g0, g1, winner, turns, gid) VALUES (?,?,?,?,?,?,0,9,?)', ts(day), 'X', a, b, 'Ферон', 'Аурелія', str(i))


def rep(today):
    with S.db() as con:
        return M.report(con, ts(today))


def t_report():
    fill('2026-12-10',
         [('tg1', '2026-12-04', None), ('tg2', '2026-12-09', None), ('gwA', '2026-12-11', 'c:tiktok'), ('gwB', '2026-12-11', 'c:tiktok'),
          ('tg3', '2026-12-11', 'friend'), ('gwC', '2026-12-18', ''), ('gwD', '2026-12-19', 'c:tiktok'), ('dev_X', '2026-12-11', 'c:x'), ('bot', '2026-12-11', None)],
         [('gwA', '2026-12-11'), ('gwA', '2026-12-12'), ('gwA', '2026-12-18'), ('gwB', '2026-12-13'), ('tg3', '2026-12-12'), ('dev_X', '2026-12-12'), ('gwD', '2026-12-19')],
         [('2026-12-03', 'tg1', 'bot'), ('2026-12-04', 'bot', 'tg1'), ('2026-12-10', 'tg2', 'tg1'), ('2026-12-11', 'gwA', 'dev_X')])
    r = rep('2026-12-19')
    D = {d['day']: d for d in r['days']}
    check('дні підряд, новіші вгорі, від першого гравця до сьогодні', [d['day'] for d in r['days']][:2] == ['2026-12-19', '2026-12-18'] and r['days'][-1]['day'] == '2026-12-03' and len(r['days']) == 17, [d['day'] for d in r['days']])
    check('нові за день: гості й Telegram окремо, без dev і бота', (D['2026-12-11']['gw'], D['2026-12-11']['tg']) == (2, 1), D['2026-12-11'])
    check('день без нових — нулі', (D['2026-12-15']['gw'], D['2026-12-15']['tg']) == (0, 0) and D['2026-12-15']['ret'] == {})
    check('перша партія раніше за перший запис входу — рахуємо від партії', D['2026-12-03']['tg'] == 1 and D['2026-12-04']['tg'] == 0)
    a = D['2026-12-11']['ret']
    check('1 день: 2 з 3', a[1] == {'n': 2, 'of': 3, 'games': False}, a)
    check('7 днів: рівно цей день, 1 з 3', a[7] == {'n': 1, 'of': 3, 'games': False}, a)
    check('30 днів ще не минуло', a[30] is None, a)
    check('день повернення ще триває — не рахуємо', D['2026-12-18']['ret'][1] is None, D['2026-12-18'])
    check('до початку запису — лише за партіями, з поміткою', D['2026-12-03']['ret'][1] == {'n': 1, 'of': 1, 'games': True} and D['2026-12-03']['ret'][7] == {'n': 1, 'of': 1, 'games': True}, D['2026-12-03'])
    check('перший неповний день запису теж лише за партіями', D['2026-12-09']['ret'][1] == {'n': 1, 'of': 1, 'games': True}, D['2026-12-09'])
    s = r['sum']
    check('підсумок: входи й партії окремо', s[1] == {'n': 2, 'of': 3, 'gn': 2, 'gof': 2} and s[7] == {'n': 1, 'of': 4, 'gn': 1, 'gof': 1}, s)
    check('підсумок 30 днів: даних немає', s[30] == {'n': 0, 'of': 0, 'gn': 0, 'gof': 0}, s[30])
    check('усього', r['total'] == {'gw': 4, 'tg': 3} and r['start'] == '2026-12-10', r['total'])
    Q = {x['src']: x for x in r['sources']}
    check('джерела: гравці, зіграли, повернулись', Q['c:tiktok'] == {'src': 'c:tiktok', 'gw': 3, 'tg': 0, 'played': 1, 'n': 1, 'of': 2}, Q.get('c:tiktok'))
    check('джерела: старі без запису окремо від нових без мітки', Q['old']['tg'] == 2 and Q['']['gw'] == 1 and 'c:x' not in Q, Q)
    check('без імен та ідентифікаторів', not any(x in json.dumps(r, ensure_ascii=False) for x in ('Ім’я', 'gwA', 'tg1', 'dev_')))
    r = rep('2027-01-11')
    check('30 днів: гравці з’являються в знаменнику, коли день минув', {d['day']: d for d in r['days']}['2026-12-11']['ret'][30] == {'n': 0, 'of': 3, 'games': False})
    fill('2026-12-10', [], [])
    r = rep('2026-12-19')
    check('порожня база не ламає звіт', r['days'] == [] and r['sources'] == [] and r['total'] == {'gw': 0, 'tg': 0}, r)


def t_many_sources():
    fill('2026-12-10', [(f'gw{i}', '2026-12-11', f'c:z{i}') for i in range(40)], [])
    r = rep('2026-12-19')
    check('вигадані мітки не роздувають таблицю', len(r['sources']) == M.TOP + 1 and r['sources'][-1]['src'] == 'other' and sum(x['gw'] for x in r['sources']) == 40, len(r['sources']))


def t_admin():
    d = asyncio.run(S.admin_stats({'dev': 'адмін'}))
    check('адмінка віддає метрики, старі поля на місці', 'days' in d['metrics'] and {'players', 'gods', 'days', 'feedback', 'total', 'march'} <= set(d))
    json.dumps(d)


def t_bot():
    os.environ['BOT_TOKEN'] = 'x'
    import bot as B
    P = B.parse_start
    check('бот: старі посилання без змін', P('ABCDE') == ('ABCDE', '') and P('ABCDE_r1z') == ('ABCDE', 'r1z') and P('r1z') == ('', 'r1z') and P('') == ('', ''))
    check('бот: мітка — не кімната', P('s-tiktok') == ('', '') and B.parse_src('s-TikTok') == 'tiktok', P('s-tiktok'))
    check('бот: чуже — не мітка', not any(B.parse_src(x) for x in ('ABCDE', 'r1z', 'a-abcdefghijkl', 's-', 's-a b', 's-a&room=1', 's-' + 'a' * 25, '')))
    calls = []
    updates = [{'result': [{'update_id': 1, 'message': {'text': '/start s-tiktok', 'chat': {'id': 5, 'type': 'private'}, 'from': {'language_code': 'uk'}}},
                           {'update_id': 2, 'message': {'text': '/start ABCDE_r1z', 'chat': {'id': 6, 'type': 'private'}, 'from': {'language_code': 'uk'}}}]}]

    def call(method, **k):
        calls.append((method, k))
        if method == 'getUpdates':
            if not updates:
                raise KeyboardInterrupt
            return updates.pop()
        return {}
    B.call, B.FIXED_URL = call, 'https://g.test'
    try:
        B.main()
    except KeyboardInterrupt:
        pass
    urls = [k['reply_markup']['inline_keyboard'][0][0]['web_app']['url'] for m, k in calls if m == 'sendMessage']
    check('бот: кнопка веде в гру з міткою; кімната як раніше', urls == ['https://g.test/?src=tiktok', 'https://g.test/?room=ABCDE&ref=r1z'], urls)
    menu = [k['menu_button']['web_app']['url'] for m, k in calls if m == 'setChatMenuButton' and k.get('chat_id')]
    check('бот: кнопка меню цього чату теж із міткою', menu == ['https://g.test/?src=tiktok'], menu)


for t in (t_migrate, t_day, t_source, t_ws, t_report, t_many_sources, t_admin, t_bot):
    try:
        t()
    except Exception as e:
        check(f'{t.__name__}: без збоїв', False, f'{type(e).__name__}: {e}')
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{str(d)[:300]}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
