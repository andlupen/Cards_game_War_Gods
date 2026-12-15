# -*- coding: utf-8 -*-
"""«Похід» на сервері: вимикач, облога, бій проти гарнізону, вихід із бою, перезапуск, данина, лічильники.
Запуск: PYTHONUTF8=1 python tests/test_march_server.py <шлях до viyna_bohiv>"""
import sys, os, tempfile, asyncio, json, sqlite3, time
ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.')
sys.path.insert(0, os.path.join(ROOT, 'online'))
os.chdir(os.path.join(ROOT, 'online'))
DB = os.path.join(tempfile.mkdtemp(), 't.sqlite')
os.environ.update(VB_DB=DB, ALLOW_DEV='1', VB_MARCH='1')
import server as S
import march as M

RES = []


def check(name, ok, detail=''):
    RES.append((name, bool(ok), detail))


class WS:
    def __init__(self, lang='uk'):
        self.out = []
        self.state = type('st', (), {'lang': lang})()

    async def send_text(self, s):
        self.out.append(json.loads(s))

    async def close(self, code=1000):
        pass


def sql(q, *a):
    con = sqlite3.connect(DB)
    try:
        with con:
            return con.execute(q, a).fetchall()
    finally:
        con.close()


def room(uid):
    r = S.Room(S.new_code()); S.ROOMS[r.code] = r
    r.seats.append({'uid': uid, 'name': uid, 'deck': None})
    return r


async def cmd(r, uid, /, lang='uk', **msg):
    """Надіслати команду, повернути все, що прийшло у відповідь."""
    ws = WS(lang)
    r.socks.setdefault(uid, set()).add(ws)
    await S.dispatch(r, uid, json.dumps(msg), ws)
    await S.drain(ws)
    r.socks[uid].discard(ws); S.stop_writer(ws)
    return ws.out


def of(out, t):
    return next((m for m in reversed(out) if m['t'] == t), {})


async def march(r, uid, a, /, **kw):
    return of(await cmd(r, uid, t='march', a=a, **kw), 'march')


async def veteran(uid):
    """Гравець із 5 партіями, відкритим походом і облогою легкої ділянки."""
    S.seen(uid, uid)
    for i in range(5):
        sql('INSERT INTO games(ts, room, p0, p1, g0, g1, winner, turns, gid) VALUES (0,?,?,?,?,?,0,9,?)', 'X', uid, 'bot', 'Ферон', 'Аурелія', f'{uid}{i}')
    r = room(uid)
    s = await march(r, uid, 'begin', patron='Ферон')
    return r, s


def easy(s):
    return next(h for h in s['hexes'] if h['can'] and h['level'] == 0)


async def deck(r, uid, god='Каліксар', p='К'):
    return await cmd(r, uid, t='deck', god=god, packs=[p + '1', p + '2', p + '3'])


def end(r, human_wins):
    """Закінчити партію здачею однієї зі сторін."""
    m, bot = r.match, r.seat_of(S.BOT_UID)
    m.concede(bot if human_wins else 1 - bot)
    S.after_action(r)
    return m


async def t_access():
    S.seen('tgNew', 'n')
    r = room('tgNew')
    e = of(await cmd(r, 'tgNew', lang='en', t='march', a='begin', patron='Ферон'), 'error')
    check('новачок до 5 партій: похід закрито, пояснення перекладено', '5' in e.get('msg', '') and 'games' in e['msg'], e)
    S.MARCH = False
    e = of(await cmd(r, 'tgNew', t='march', a='state'), 'error')
    check('вимикач VB_MARCH закриває режим', e)
    S.MARCH = True
    s = await march(r, 'tgNew', 'state')
    check('стан новачка: похід не почато, видно скільки партій лишилось', s.get('state') is None and s.get('games_left') == 5, s)


async def t_fight():
    r, s = await veteran('tgA')
    s = s['state']
    check('початок походу: 91 ділянка, 7 своїх', len(s['hexes']) == 91 and s['lands'] == 7)
    h = easy(s)
    s = await march(r, 'tgA', 'siege', q=h['q'], r=h['r'])
    check('облога почалась, наказ витрачено', s['state']['siege'] and s['state']['orders'] == 1, s)
    await cmd(r, 'tgA', t='march', a='fight')
    check('бій чекає на колоду гравця', r.match is None and S.is_bot_room(r))
    out = await deck(r, 'tgA')
    m, bot = r.match, r.seat_of(S.BOT_UID)
    check('гарнізон грає богом ділянки', m and r.seats[bot]['deck']['god'] == h['god'], h['god'])
    check('рівень бота — рівень ділянки, а не досвід гравця', m.BOT_LEVEL == h['level'] == 0)
    s = await march(r, 'tgA', 'state')
    check('карта показує, де йде бій', s.get('battle') == r.code, s.get('battle'))
    m1 = end(r, False)
    s = (await march(r, 'tgA', 'state'))['state']
    check('поразка: облога триває', s['siege'] and s['siege']['losses'] == 1 and s['lands'] == 7)
    await cmd(r, 'tgA', t='rematch')
    check('реванш — новий бій тієї самої облоги', r.match is not m1 and r.seats[bot]['deck']['god'] == h['god'])
    end(r, True)
    v = of(await cmd(r, 'tgA', t='lang', lang='uk'), 'state')
    check('після перемоги стан партії показує підсумок облоги', (v.get('march') or {}).get('siege') == 'won', v.get('march'))
    s = (await march(r, 'tgA', 'state'))['state']
    check('перемога: ділянка твоя', s['lands'] == 8 and s['siege'] is None)
    S.after_action(r)
    check('повторний запис партії землі не додає', (await march(r, 'tgA', 'state'))['state']['lands'] == 8)
    e = of(await cmd(r, 'tgA', t='rematch'), 'error')
    check('реванш без облоги не починає звичайну партію', e and r.match.phase == 'over')
    await cmd(r, 'tgA', t='newdecks')
    check('«нові колоди» після облоги повертає у звичайне лобі', not S.is_bot_room(r) and r.match is None)
    await cmd(r, 'tgA', t='bot'); await deck(r, 'tgA')
    check('звичайна партія з ботом не чіпає походу', r.match and (await march(r, 'tgA', 'state')).get('battle') is None)
    end(r, False)


async def t_leave():
    r, s = await veteran('tgB')
    h = easy(s['state'])
    await march(r, 'tgB', 'siege', q=h['q'], r=h['r'])
    await cmd(r, 'tgB', t='march', a='fight'); await deck(r, 'tgB')
    r2 = room('tgB')                                             # закрив гру й зайшов у нову кімнату
    e = of(await cmd(r2, 'tgB', t='march', a='fight'), 'error')
    check('розпочатий бій не можна кинути заради нового', e and not S.is_bot_room(r2))
    s = await march(r2, 'tgB', 'state')
    check('видно кімнату, куди повернутись', s['battle'] == r.code)
    s = await march(r2, 'tgB', 'giveup')
    check('здача покинутого бою — поразка', s['state']['siege']['losses'] == 1 and s.get('battle') is None and r.match.phase == 'over', s.get('battle'))
    await cmd(r2, 'tgB', t='march', a='fight'); await deck(r2, 'tgB')
    S.ROOMS.pop(r2.code)                                         # перезапуск сервера: кімнати зникли
    r3 = room('tgB')
    s = await march(r3, 'tgB', 'state')
    check('після перезапуску бою немає, облога лишилась', s.get('battle') is None and s['state']['siege']['losses'] == 1)
    await cmd(r3, 'tgB', t='march', a='fight'); await deck(r3, 'tgB')
    end(r3, True)
    check('бій після перезапуску зараховано', (await march(r3, 'tgB', 'state'))['state']['lands'] == 8)


async def t_friend_room():
    r, s = await veteran('tgC')
    h = easy(s['state'])
    await march(r, 'tgC', 'siege', q=h['q'], r=h['r'])
    r.seats.append({'uid': 'tgFriend', 'name': 'f', 'deck': None})
    e = of(await cmd(r, 'tgC', t='march', a='fight'), 'error')
    check('у кімнаті з другом бій походу не починається', e and not S.is_bot_room(r))
    r.seats.pop()
    await march(r, 'tgC', 'leave')
    check('облогу можна зняти', (await march(r, 'tgC', 'state'))['state']['siege'] is None)


async def t_tribute():
    r, s = await veteran('tgD')
    free = [h for h in s['state']['hexes'] if not h['own'] and h['kind'] == 'treasury'] + [h for h in s['state']['hexes'] if h['kind'] == 'wild' and not h['own']]
    for h in free[:6]:
        sql('INSERT INTO march_own VALUES (?,1,?,?,0)', 'tgD', h['q'], h['r'])
    sql('UPDATE march SET tribute=1 WHERE uid=?', 'tgD')
    s = await march(r, 'tgD', 'tribute')
    n = sql('SELECT COUNT(*) FROM coll WHERE uid=?', 'tgD')[0][0]
    check('данина: +2 і скриня', s.get('got') == {'got': 2, 'chests': 1} and n == 1, (s.get('got'), n))
    e = of(await cmd(r, 'tgD', t='march', a='tribute'), 'error')
    check('данина двічі на день не видається', e and sql('SELECT COUNT(*) FROM coll WHERE uid=?', 'tgD')[0][0] == 1)
    why = [x['why'] for x in (S.profile('tgD', 'en'))['new']]
    check('причину скрині перекладено', why and not any('а' <= c <= 'я' for c in why[0].lower()), why)


async def t_two_tabs():
    r, s = await veteran('tgT')
    h = easy(s['state'])
    await march(r, 'tgT', 'siege', q=h['q'], r=h['r'])
    r2 = room('tgT')
    await cmd(r, 'tgT', t='march', a='fight'); await cmd(r2, 'tgT', t='march', a='fight')
    await deck(r, 'tgT')
    e = of(await deck(r2, 'tgT'), 'error')
    check('дві вкладки: другий бій не починається', e and r.match and r2.match is None, (e, r2.match))
    check('дві вкладки: перший бій лишився записаним', (await march(r2, 'tgT', 'state'))['battle'] == r.code)
    await march(r2, 'tgT', 'giveup')
    await cmd(r2, 'tgT', t='nobot'); await cmd(r2, 'tgT', t='mode', mode='forge'); await cmd(r2, 'tgT', t='march', a='fight')
    out = await cmd(r2, 'tgT', t='deck', mode='forge', god='Каліксар', cards=S.forge.autofill('Каліксар'))
    check('Кузня: гарнізон теж грає богом ділянки', r2.match and r2.seats[r2.seat_of(S.BOT_UID)]['deck']['god'] == h['god'], of(out, 'error'))
    end(r2, True)


async def t_bad():
    r, s = await veteran('tgE')
    for kw in ({'a': 'siege'}, {'a': 'siege', 'q': 'x', 'r': None}, {'a': 'хтозна'}, {}):
        out = await cmd(r, 'tgE', t='march', **kw)
        check(f'неправильна команда {kw} — помилка, а не збій', of(out, 'error'), out)
    check('чужий похід не видно', (await march(room('tgZ'), 'tgZ', 'state'))['state'] is None)


async def t_stats():
    x = await S.admin_stats({'dev': 'адмін'})
    a = x.get('march') or {}
    check('лічильники в адмінці: гравці, бої, облоги', a.get('players') == 6 and a.get('battles') == 6 and a.get('sieges', {}).get('won') == 3, a)


async def main():
    for t in (t_access, t_fight, t_leave, t_friend_room, t_two_tabs, t_tribute, t_bad, t_stats):
        try:
            await t()
        except Exception as e:
            check(f'{t.__name__}: без збоїв', False, f'{type(e).__name__}: {e}')
    for t in asyncio.all_tasks():
        if t is not asyncio.current_task():
            t.cancel()


asyncio.run(main())
bad = [r for r in RES if not r[1]]
for n, ok, d in RES:
    print(('OK  ' if ok else 'FAIL') + ' ' + n + ('' if ok else f'  [{str(d)[:300]}]'))
print(f'Пройдено {len(RES) - len(bad)} з {len(RES)}')
sys.exit(1 if bad else 0)
